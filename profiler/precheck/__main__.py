import os
import re
import sys
import threading
import subprocess
import argparse
from datetime import datetime
from copy import deepcopy
import logging
from typing import Union

from profiler.precheck.common.utils import cn_now
from profiler.precheck.manager.args_manager import PrecheckArgsManager, get_precheck_args
from profiler.precheck.tools.ssh_utils import run_remote_command
from profiler.prof_common.constant import Constant
from profiler.prof_common.path_manager import PathManager


def setup_logger(log_file):
    # First remove any existing handlers to avoid duplicates
    logger = logging.getLogger("profiler.precheck")
    if logger.hasHandlers():
        logger.handlers.clear()

    logger.setLevel(logging.DEBUG)
    logger.propagate = False

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG)
    console_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # File handler
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    return logger


def get_command_tpl():
    cwd = os.getcwd()
    EXECUTOR = f'cd {cwd} && {{python_path}} -m profiler.precheck.runner'
    ARGS = ('--nnodes={nnodes}', '--nproc_per_node={nproc_per_node}',
            '--node_rank={node_rank}', '--master_addr={master_addr}',
            '--master_port={master_port}',
            '--nproc_per_node={nproc_per_node}',
            '--node_prof_save_dir={node_prof_save_dir}',
            '--master_prof_gather_dir={master_prof_gather_dir}',
            '--task_name={task_name}',
            '--profiling_cmd="{profiling_cmd}"',
            '--output_dir={output_dir}',
            )
    TPL = EXECUTOR + " " + " ".join(ARGS)
    return TPL


def main():
    args = get_precheck_args()

    PathManager.create_file_safety(args.task_output_dir)

    timestamp = cn_now().strftime('%Y%m%d_%H%M%S')
    log_filename = f'precheck_{timestamp}.log'
    log_file_path = os.path.join(args.task_output_dir, log_filename)
    PathManager.check_path_writeable(log_file_path)

    logger = setup_logger(log_file_path)
    logger.info("Starting precheck with arguments: %s", args)
    logger.info("Precheck log file will be saved at %s", log_file_path)

    config = dict(
        nnodes=args.nnodes,
        node_rank=-1,
        nproc_per_node=args.nproc_per_node,
        master_addr=args.master_addr,
        master_port=args.master_port,
        node_prof_save_dir=args.node_prof_save_dir,
        master_prof_gather_dir=args.master_prof_gather_dir,
        static=args.static,
        task_name=args.task_name,
        python_path=args.python_path,
        output_dir=args.output_dir,
        profiling_cmd=args.profiling_cmd,
    )

    hosts_info = []
    for host in args.host_ips:
        node_id = args.host_ips.index(host)
        node_config = deepcopy(config)
        node_config['node_rank'] = node_id

        TPL = get_command_tpl()
        cmd = TPL.format(**node_config)
        if node_config.get('static', False) is True:
            cmd += ' --static'

        host_info = {
            "host": host,
            "username": os.getenv('USER'),
            "key_filename": "~/.ssh/id_rsa",
            "command": cmd,
            "port": 22
        }
        hosts_info.append(host_info)
        logger.info("Prepared command for host %s: %s, log file will be saved at %s:%s",
                    host, cmd, host, log_file_path)

    logger.info("Starting remote command execution on %d hosts", len(hosts_info))
    run_remote_command(hosts_info)
    logger.info("Precheck main processes have been started on all hosts")


if __name__ == "__main__":
    main()
