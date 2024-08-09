import unittest
import shutil
import torch
import json
import os
import pandas as pd
import torch.multiprocessing as mp
from torch.utils.data import DistributedSampler, DataLoader, Dataset
from torch.nn.parallel import DistributedDataParallel as DDP
import torch.distributed as dist

from kj600.module_hook import TrainerMon
from kj600.unittest.cc_utils import ddp_setup, BACKEND
from tensorboard.backend.event_processing.event_accumulator import EventAccumulator

class Model(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.fc = torch.nn.Linear(2, 2, bias=False)
        self.relu = torch.nn.ReLU()

    def forward(self, x):
        return self.relu(self.fc(x))

class ToyDataset(Dataset):
    def __init__(self):
        self.data = torch.randn(32, 2, requires_grad=True)
        self.labels = torch.randint(low=0, high=2, size=(32,))
    def __len__(self):
        return len(self.labels)
    def __getitem__(self, idx):
        return self.data[idx], self.labels[idx]

def get_config():
    os.environ["KJ600_OUTPUT_DIR"] = "./test_kj600_output"
    with open(os.path.join(os.path.dirname(__file__),"config_basic_functions.json"), 'r') as file:
        config_test = json.load(file)
    return config_test

def get_grad(model, res):
    for name, parameter in model.named_parameters():
        if name not in res:
            res[name] = []
        res[name].append(parameter.grad.norm())

def train(rank, world_size):
    ddp_setup(rank, world_size)
    
    tp_groups = [[0,1],[2,3]]
    dp_groups = [[0,2],[1,3]]

    for pg in tp_groups:
        if rank in pg:
            tp_group = dist.new_group(pg, backend=BACKEND)
    for pg in dp_groups:
        if rank in pg:
            dp_group = dist.new_group(pg, backend=BACKEND)

    device = f'cuda:{rank}'
    mbs = 2
    gbs = 16
    dp = world_size
    grad_acc = gbs/mbs/dp

    model = Model().to(device=device)
    hooker = TrainerMon(os.path.join(os.path.dirname(__file__),"config_grad_monitor.json"), False)  # or opt_ty=Megatron_DistributedOptimizer
    hooker.monitor_gnorm_with_ad(model=model, grad_acc_steps=grad_acc)

    train_ds = ToyDataset()
    sampler = DistributedSampler(train_ds, num_replicas=world_size, rank=rank)
    train_loader = DataLoader(train_ds, batch_size=mbs, sampler=sampler)
    
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.0001)
    unreduced = {}
    reduced = {}
    
    # for param in model.parameters():
    #     param.data = param.data.half()
    micro_step = 0
    optimizer.zero_grad()
    for (inputs, targets) in train_loader:
        micro_step += 1
        
        inputs = inputs.to(device)
        targets = targets.to(device)
        # inputs and param torch.float32 -> torch.float16
        # inputs = inputs.half()
        
        # outputs torch.float32
        outputs = model(inputs)
        # loss torch.float16 -> torch.float32
        loss = torch.nn.functional.cross_entropy(outputs, targets)

        loss.backward()

        if micro_step == grad_acc:
            micro_step = 0
            get_grad(model, unreduced)
            
            works = []
            for parameter in model.parameters():
                works.append(dist.all_reduce(parameter.grad, group=dp_group,async_op=True))
                
            for work in works:
                work.wait()

            total_norm = 0.
            for parameter in model.parameters():
                total_norm += parameter.grad.norm()**2
            
            # work = dist.all_reduce(total_norm, group = tp_group, async_op=True)
            # work.wait()

            total_norm = total_norm ** 0.5

            get_grad(model, reduced)
            optimizer.step()
            optimizer.zero_grad()


    print(f"rank {rank} | total_norm {total_norm.item()}")
    # print(unreduced)
    print(reduced)

def get_csv_file(rank):
    pass

def check_grad(reduced, unreduced):
    pass
    
def check_total_norm(total_norm):
    pass
    

if __name__ == "__main__":
    world_size=4
    torch.manual_seed(1234)
    mp.spawn(train, args=(world_size,), nprocs=world_size)

    
