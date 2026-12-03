# -------------------------------------------------------------------------
#  This file is part of the MindStudio project.
# Copyright (c) 2025 Huawei Technologies Co.,Ltd.
#
# MindStudio is licensed under Mulan PSL v2.
# You can use this software according to the terms and conditions of the Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
#
#          http://license.coscl.org.cn/MulanPSL2
#
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS, WITHOUT WARRANTIES OF ANY KIND,
# EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
# MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.
# -------------------------------------------------------------------------

import argparse
import os
from argparse import Namespace
from datetime import datetime, timezone, timedelta
from typing import Union

from tinker.utils.logger import logger
from tinker.utils.utils import project_root


def print_args(args):
    """Print arguments."""
    logger.info('------------------------ arguments ------------------------')
    str_list = []
    for arg in vars(args):
        dots = '.' * (48 - len(arg))
        str_list.append('  {} {} {}'.format(arg, dots, getattr(args, arg)))
    for arg in sorted(str_list, key=lambda x: x.lower()):
        logger.info(arg)
    logger.info('-------------------- end of arguments ---------------------')


def preprocess_args(args: argparse.Namespace):
    args.num_npus = args.num_npus_per_node * args.num_nodes

    # 当前固定值
    args.memory_main_params = 2
    args.memory_optimizer = 4

    formatted_time = datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%d-%H-%M-%S')
    mission_id = (
        f"{args.model_name}-{args.model_size}-gbs{args.global_batch_size}-{args.memory_limit}-{args.num_nodes}"
        f"nodes{args.num_npus_per_node}npus-{formatted_time}")

    if args.pretrain_script_path_search is not None:
        args.pretrain_script_path = args.pretrain_script_path_search

    if args.mode != 'simulate':
        # 结果就落盘在 output_dir
        args.log_path = os.path.join(args.output_dir, mission_id)
        args.config_save_path = os.path.join(args.log_path, 'configs')
        args.log_file = os.path.join(args.log_path, f'{mission_id}.log')

        # 使用 exist_ok=True 参数，这样如果目录已经存在，不会抛出 FileExistsError 异常
        os.makedirs(args.config_save_path, exist_ok=True)

    return args
