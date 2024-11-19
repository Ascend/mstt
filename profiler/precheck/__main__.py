import subprocess
import sys
import threading
from copy import deepcopy
import os, argparse

from contextlib import contextmanager
from datetime import datetime

total_nodes = 2
nodes_ip1 = [
    "127.0.0.1",
    # "192.168.0.10",
    "192.168.0.11"
]
nodes_ip2 = [
    "7.210.189.120",
    "7.210.189.129"
]

nodes_ip = nodes_ip2

nnodes = len(nodes_ip)
master_addr = nodes_ip[0]
master_port = 29500
nproc_per_node = 2


def get_args():
    parser = argparse.ArgumentParser()

    parser.add_argument('--hostfile', default=None, type=str,
                        help='Path to a hostfile that lists nodes for distributed training.(not supported now)')

    parser.add_argument('--python_path', default=sys.executable, type=str,
                        help='Path to the Python interpreter to use for launching the distributed precheck.')

    parser.add_argument('--master_addr', default=master_addr, type=str,
                        help='IP address of the master node (first node in the cluster).')

    parser.add_argument('--master_port', default=master_port, type=int,
                        help='Port on the master node for communication. Default is 29500.')

    parser.add_argument('--nnodes', default=nnodes, type=int,
                        help='Total number of nodes in the distributed setup.')

    parser.add_argument('--nproc_per_node', default=nproc_per_node, type=int,
                        help='Number of processes to run per node '
                             '(usually corresponds to the number of NPUs per node).')

    parser.add_argument('--node_rank', default=0, type=int,
                        help='Rank of the current node (unique ID for each node in the cluster).')

    parser.add_argument('--node_prof_save_dir', default='', type=str,
                        help='Directory for saving node profiling data.')

    parser.add_argument('--master_prof_gather_dir', default='', type=str,
                        help='Directory for saving gathered profiling data in master node.')

    parser.add_argument('--output_dir', default='./output', type=str,
                        help='Directory to save profiling dump data, logs, and advisor reports.')

    parser.add_argument('--task_name', default='default', type=str,
                        help='Name of the task or experiment, used to organize output directories.')

    parser.add_argument('--static', action='store_true',
                        help='If set, run profiling in static mode.')

    args = parser.parse_args()

    assert os.path.exists(args.output_dir), 'path {} does not exist'.format(args.output_dir)

    return args


def get_command_TPL():
    cwd = os.getcwd()
    EXECUTOR = f'cd {cwd} && {{python_path}} -m profiler.precheck.runner'
    ARGS = ('--nnodes={nnodes}', '--nproc_per_node={nproc_per_node}',
            '--node_rank={node_rank}', '--master_addr={master_addr}',
            '--master_port={master_port}',
            '--nproc_per_node={nproc_per_node}',
            '--node_prof_save_dir={node_prof_save_dir}',
            '--master_prof_gather_dir={master_prof_gather_dir}',
            '--task_name={task_name}',
            )
    TPL = EXECUTOR + " " + " ".join(ARGS)
    return TPL


@contextmanager
def open_log_file(log_file_path):
    with open(log_file_path, 'a') as log_file:
        yield log_file


def get_node_full_cmd(node_ip, cmd):
    full_cmd = ['ssh', node_ip, cmd]
    return full_cmd


def get_node_full_cmd1(node_ip, cmd):
    cwd = os.path.dirname(os.path.abspath(__file__))
    ssh_file = os.path.join(cwd, 'runner/tests/ssh.py')

    full_cmd = [sys.executable, ssh_file, node_ip, cmd]
    return full_cmd


def run_cmd_real_time(config, node_ip):
    TPL = get_command_TPL()
    cmd = TPL.format(**config)
    if config.get('static', False) is True:
        cmd += ' --static'

    full_cmd = get_node_full_cmd(node_ip, cmd)
    print('full_cmd', full_cmd)

    log_file_path = os.path.join(
        config['output_dir'],
        f"logs/node_{node_ip.replace('.', '_')}.log"
    )
    with open_log_file(log_file_path) as log_file:
        process = subprocess.Popen(full_cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

        for line in iter(process.stdout.readline, ''):
            log_file.write(line)
            log_file.flush()
            print(line)

        process.stdout.close()
        process.wait()  # 等待进程结束


def run_cmd(config, node_ip):
    TPL = get_command_TPL()
    cmd = TPL.format(**config)
    if config.get('static', False) is True:
        cmd += ' --static'

    full_cmd = get_node_full_cmd(node_ip, cmd)
    print('full_cmd', full_cmd)

    log_file_path = os.path.join(
        config['output_dir'],
        f"logs/node_{node_ip.replace('.', '_')}.log"
    )
    with open_log_file(log_file_path) as log_file:
        process = subprocess.run(full_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False)

        if config['node_rank'] == 0 or 1:
            print("[node={}]".format(config['node_rank']))
            print(process.stdout)
            print(process.stderr)
        log_file.write(process.stdout)
        log_file.write(process.stderr)


def multiprocess_run(configs, nodes_ip):
    threads = []
    for node_config, node_ip in zip(configs, nodes_ip):
        thread = threading.Thread(target=run_cmd_real_time, args=(node_config, node_ip))
        thread.start()
        threads.append(thread)
    for thread in threads:
        thread.join()


def sync():
    cwd = os.path.dirname(os.path.abspath(__file__))

    sync_script = os.path.join(cwd, './runner/tools/sync.py')
    # subprocess.run([sys.executable, sync_script])
    cmd = "{} {}".format(sys.executable, sync_script)
    print(cmd)
    os.system(cmd)


def main():
    args = get_args()
    sync()

    if args.task_name and os.path.exists(os.path.join(args.output_dir, args.task_name)):
        new_task_name = args.task_name + datetime.now().strftime("_%Y%m%d-%H%M%S")
        print('find existing task {} in {}, auto change task name to {}'.format(
            args.task_name, args.output_dir, new_task_name
        ))
        args.task_name = new_task_name

    config = dict(
        nnodes=args.nnodes,
        nproc_per_node=args.nproc_per_node,
        master_addr=args.master_addr,
        master_port=args.master_port,

        node_prof_save_dir=args.node_prof_save_dir,
        master_prof_gather_dir=args.master_prof_gather_dir,

        static=args.static,
        task_name=args.task_name,
        python_path=args.python_path,
        output_dir=args.output_dir,
    )

    configs = []
    for node_id in range(total_nodes):
        node_config = deepcopy(config)
        node_config['node_rank'] = node_id
        configs.append(node_config)

    # run
    multiprocess_run(configs, nodes_ip)


if __name__ == "__main__":
    main()
