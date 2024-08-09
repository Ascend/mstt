import torch
import json
import os
import pandas as pd
import torch.multiprocessing as mp
from torch.utils.data import DistributedSampler, DataLoader, Dataset
from torch.nn.parallel import DistributedDataParallel as DDP
import torch.distributed as dist
import torch_npu

from kj600.module_hook import TrainerMon
from kj600.unittest.cc_utils import ddp_setup, BACKEND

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
        return idx, self.data[idx], self.labels[idx]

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

def init_parallel(model_parallel, data_parallel):
    rank = dist.get_rank()
    world_size = dist.get_world_size()

    mp_group = None
    dp_group = None

    num_mp_group = world_size // model_parallel
    num_dp_group = world_size // data_parallel

    for i in range(num_mp_group):
        start = i * model_parallel
        end = (i+1) * model_parallel

        ranks = range(start, end)
        if rank in ranks:
            mp_group = dist.new_group(ranks)
            # mp_group = list(ranks)

        for j in range(num_dp_group):
            ranks = range(j, model_parallel*data_parallel, model_parallel)
            if rank in ranks:
                dp_group = dist.new_group(ranks)
                # dp_group = list(ranks)

    return dp_group, mp_group


def train(rank, world_size):
    ddp_setup(rank, world_size)
    
    device = f'npu:{rank}'
    mbs = 2
    gbs = 16
    model_parallel = 1
    data_parallel = world_size // model_parallel
    grad_acc = gbs/mbs//data_parallel

    dp_group, mp_group = init_parallel(model_parallel, data_parallel)
    # print(rank, dp_group, mp_group)

    model = Model().to(device=device)
    hooker = TrainerMon(os.path.join(os.path.dirname(__file__),"config_grad_monitor.json"), False)  # or opt_ty=Megatron_DistributedOptimizer
    hooker.monitor_gnorm_with_ad(model=model, grad_acc_steps=grad_acc)

    train_ds = ToyDataset()
    sampler = DistributedSampler(train_ds, num_replicas=data_parallel, rank=dist.get_group_rank(dp_group, rank))
    train_loader = DataLoader(train_ds, batch_size=mbs, sampler=sampler)
    
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.0001)
    unreduced = {}
    reduced = {}
    
    micro_step = 0
    step = 0
    optimizer.zero_grad()
    for (idx, inputs, targets) in train_loader:
        micro_step += 1
        
        inputs = inputs.to(device)
        targets = targets.to(device)
        # print(step, micro_step, idx, rank)
        # inputs and param torch.float32 -> torch.float16
        # inputs = inputs.half()
        
        # outputs torch.float32
        outputs = model(inputs)
        loss = torch.nn.functional.cross_entropy(outputs, targets)

        loss.backward()

        if micro_step == grad_acc:
            micro_step = 0
            get_grad(model, unreduced)
            
            grad_buffer = torch.hstack([p.grad.flatten() for p in model.parameters()])
            dist.all_reduce(grad_buffer, group=dp_group)

            start = 0
            for p in model.parameters():
                numel = p.numel()
                p.grad = grad_buffer.narrow(0,start,numel).reshape(p.shape)
                start += numel

            get_grad(model, reduced)
            
            total_norm = 0.
            for parameter in model.parameters():
                total_norm += parameter.grad.norm()**2

            # dist.all_reduce(total_norm, group = mp_group)

            total_norm = total_norm ** 0.5

            print(f"step {step} | rank {rank} | total_norm {total_norm.item()} | loss {loss.item()}")

            optimizer.step()
            optimizer.zero_grad()

            step += 1

    reduced_monitor, unreduced_monitor = get_csv_files(hooker.summary_writer.log_dir, step)
    check_grad(reduced, unreduced, reduced_monitor, unreduced_monitor, step)
    
def assert_info(a, b):
    assert round(a,5)==round(b,5), f'{a}, {b}'

def get_csv_files(logdir, step):
    return [pd.read_csv(os.path.join(logdir, f'grad_reduced_{i}.csv')) for i in range(step)], \
    [pd.read_csv(os.path.join(logdir, f'grad_unreduced_{i}.csv')) for i in range(step)]

def check_grad(reduced, unreduced, reduced_monitor, unreduced_monitor, step):
    for i in range(step):
        try:
            assert_info(unreduced_monitor[i].loc[0,'norm'], unreduced['fc.weight'][i].item())
            assert_info(reduced_monitor[i].loc[0,'norm'], reduced['fc.weight'][i].item())
        except AssertionError as e:
            print(f'mismatch in rank {dist.get_rank()} step {i}: (monitored | from training) {e}')
    
def check_total_norm(total_norm):
    pass
    

if __name__ == "__main__":
    world_size=4
    torch.manual_seed(1234)
    mp.spawn(train, args=(world_size,), nprocs=world_size)

    
