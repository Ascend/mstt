import torch
import json
import os
import shutil
import pandas as pd
import unittest
import torch.multiprocessing as mp
from torch.utils.data import DistributedSampler, DataLoader, Dataset
from torch.nn.parallel import DistributedDataParallel as DDP
import torch.distributed as dist
try:
    import torch_npu
    BACKEND = 'hccl'
    DEVICE = 'npu'
except:
    BACKEND = 'nccl'
    DEVICE = 'cuda'

from kj600.module_hook import TrainerMon


def ddp_setup(rank, world_size):
    os.environ["MASTER_ADDR"] = "127.0.0.1"
    os.environ["MASTER_PORT"] = "6006"
    dist.init_process_group(backend=BACKEND, rank=rank, world_size=world_size)


class ToyOptimizer:
    def __init__(self, opt, grad_clip=1., mp_group=None):
        self.opt = opt
        self.grad_clip = grad_clip
        self.mp_group = mp_group

    def step(self):
        total_norm = 0.
        for param_group in self.opt.param_groups:
            for parameter in param_group['params']:
                total_norm += parameter.grad.norm()**2

        if self.mp_group:
            dist.all_reduce(total_norm, group = self.mp_group)

        total_norm = total_norm ** 0.5
        coef = self.grad_clip / total_norm
        if coef < 1.:
            for param_group in self.opt.param_groups:
                for parameter in param_group['params']:
                    parameter.grad *= coef
        self.opt.step()
        return total_norm
    
    def zero_grad(self):
        self.opt.zero_grad()

class Model(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.layers = torch.nn.Sequential(
            torch.nn.Linear(2, 2, bias=False),
            torch.nn.Linear(2, 2, bias=False)
            )
        self.relu = torch.nn.ReLU()

    def forward(self, x):
        return self.relu(self.layers(x))

class ToyDataset(Dataset):
    def __init__(self):
        self.data = torch.randn(32, 2, requires_grad=True)
        self.labels = torch.randint(low=0, high=2, size=(32,))
    def __len__(self):
        return len(self.labels)
    def __getitem__(self, idx):
        return idx, self.data[idx], self.labels[idx]

def get_config():
    with open(os.path.join(os.path.dirname(__file__),"config_grad_monitor.json"), 'r') as file:
        config_test = json.load(file)
    return config_test

def clean_output():
    folder_path = os.environ.get("KJ600_OUTPUT_DIR")
    if os.path.exists(folder_path):
        shutil.rmtree(folder_path)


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
            print(f'rank {rank} in model parallel group {list(ranks)}')

    for j in range(num_dp_group):
        ranks = range(j, model_parallel*data_parallel, model_parallel)
        if rank in ranks:
            dp_group = dist.new_group(ranks)
            print(f'rank {rank} in data parallel group {list(ranks)}')

    return dp_group, mp_group


def train(rank, world_size, res):
    ddp_setup(rank, world_size)
    device = f'{DEVICE}:{rank}'
    grad_clip = 0.5
    mbs = 2
    gbs = 16
    model_parallel = 1
    data_parallel = world_size // model_parallel
    grad_acc = gbs/mbs//data_parallel

    dp_group, mp_group = init_parallel(model_parallel, data_parallel)

    model = Model().to(device=device)
    pt_opt = torch.optim.AdamW(model.parameters(), lr=0.0001)
    optimizer = ToyOptimizer(pt_opt, grad_clip, mp_group)

    hooker = TrainerMon(os.path.join(os.path.dirname(__file__),"config_grad_monitor.json"), params_have_main_grad=False)  # or opt_ty=Megatron_DistributedOptimizer
    hooker.monitor_gnorm_with_ad(model=model, grad_acc_steps=grad_acc, optimizer=optimizer)
    file_path = hooker.summary_writer.log_dir

    train_ds = ToyDataset()
    sampler = DistributedSampler(train_ds, num_replicas=data_parallel, rank=dist.get_group_rank(dp_group, rank))
    train_loader = DataLoader(train_ds, batch_size=mbs, sampler=sampler)
    
    unreduced = {}
    reduced = {}
    
    micro_step = 0
    step = 0
    total_norms = []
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

            total_norm = optimizer.step()
            total_norms.append(total_norm.item())

            print(f"step {step} | rank {rank} | total_norm {total_norm.item()} | loss {loss.item()}")
            
            optimizer.zero_grad()

            step += 1

    res[rank] = [file_path, step, total_norms, dist.get_process_group_ranks(mp_group), dist.get_process_group_ranks(dp_group)]

def assert_info(a, b):
    assert round(a,5)==round(b,5), f'{a}, {b}'

def get_csv_files(meta):
    res = {}
    for rank, m in meta.items():
        logdir = m[0]
        step = m[1]
        res[rank] = [[pd.read_csv(os.path.join(logdir, f'grad_reduced_{i}.csv')) for i in range(step)], \
    [pd.read_csv(os.path.join(logdir, f'grad_unreduced_{i}.csv')) for i in range(step)]]

    return res

class TestKj600(unittest.TestCase):
    def __init__(self, method_name: str) -> None:
        super(TestKj600, self).__init__(method_name)
        self.config_test = get_config()
        self.res = None

    @classmethod
    def setUpClass(self):
        os.environ["KJ600_OUTPUT_DIR"] = "./test_kj600_output"
        self.world_size = 4
        torch.manual_seed(1234)
        with mp.Manager() as manager:
            meta = manager.dict()
            mp.spawn(train, args=(self.world_size,meta,), nprocs=self.world_size)
            self.meta = meta.copy()

    def setUp(self):
        self.config_test = get_config()
        self.steps = self.meta[0][1]
        self.res = get_csv_files(self.meta)

    def test_mean(self):
        for rank in range(self.world_size):
            dp_group = self.meta[rank][4]
            for step in range(self.steps):
                mean = 0.
                for dp_stage in dp_group:
                    mean += self.res[dp_stage][1][step].loc[0,'mean']
                reduced_mean = self.res[rank][0][step].loc[0,'mean']
                print(f'checking mean of step {step}, rank {rank}', mean, reduced_mean)
                assert_info(mean, reduced_mean)
        
    def test_gnorm(self):
        for rank in range(self.world_size):
            mp_group = self.meta[rank][3]
            for step in range(self.steps):
                total_norm = 0.
                for mp_stage in mp_group:
                    total_norm += self.res[mp_stage][0][step].loc[0,'norm']**2
                print(f'checking total norm of step {step}, rank {rank}', total_norm**0.5, self.meta[rank][2][step])
                assert_info(total_norm, self.meta[rank][2][step]**2)

    @classmethod
    def tearDownClass(cls) -> None:
        clean_output()

if __name__ == "__main__":
    unittest.main()

    
