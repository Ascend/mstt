import sys
import os
import re
import argparse
import pandas as pd
from glob import glob
from collections import defaultdict


def parse_logfile(logfile):
    grad_norm = []
    step = []
    with open(logfile) as f:
        for line in f.readlines():
            if 'consumed samples' in line:
                grad_norm.append(float(re.findall('(?<=grad norm\: )[\d\.]*', line)[0]))
                # step = int(re.findall('(?<=iteration)[ \d]*', line)[0])
    return grad_norm


def parse_monitor_output(output_dir):
    reduced = {}
    unreduced = {}
    for dir in glob(output_dir+'*'):
        rank = int(re.findall('(?<=rank)[\d]*', dir)[0])
        unreduced[rank] = []
        reduced[rank] = []
        for file in os.listdir(dir):
            df = pd.read_csv(os.path.join(dir, file))
            if '_unreduced_' in file:
                unreduced[rank].append(df)
                pass
            elif '_reduced_' in file:
                reduced[rank].append(df)
            elif 'acc' in file:
                # unreduced[rank].append(df)
                pass
            else:
                print(f'unexpected file {file} in {dir}')
    return reduced, unreduced
           

def assert_equal(a, b):
    assert abs(a/b-1)<0.01, f'{a}, {b}'


def valid_total_norm(total_norm, reduced):
    steps = len(total_norm)
    world_size = len(reduced)
    print('world size: ', world_size)
    for step in range(steps):
        calculated_norm = 0.
        dp_size = 0
        for rank in range(world_size):
            if len(reduced[rank]) == 0:
                if step == 0:
                    print(f'rank {rank} is duplicated in dp group')
                continue
            for index, row in reduced[rank][step].iterrows():
                calculated_norm += row['norm']**2
            dp_size += 1
        print(f'checking total norm of step {step}')
        assert_equal(calculated_norm**0.5, total_norm[step])
    

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--monitor_output', '-m', type=str, required=True, help='path prefix to the output of monitor e.g. kj600_output/Aug12_07-16')
    parser.add_argument('--logfile', '-l', type=str, required=True, help='path to the training log file')
    
    args = parser.parse_args()
    total_norm = parse_logfile(args.logfile)
    reduced, unreduced = parse_monitor_output(args.monitor_output)

    valid_total_norm(total_norm, reduced)