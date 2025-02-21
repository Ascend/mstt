import json
import os
import re
from typing import Any, Dict
from collections import OrderedDict

from msprobe.core.common.const import Const
from msprobe.pytorch.nan_analyse.utils import load_json
from msprobe.pytorch.nan_analyse.api_info import APIInfo, AnomalyDetector


def _create_api_info(api_name: str, _data: Dict, call_index: int = 0, cur_rank: int = 0) -> APIInfo:
    """从原始数据创建APIInfo实例"""
    return APIInfo(
        api_name=api_name,
        input_args=_data.get(Const.INPUT_ARGS, []),
        input_kwargs=_data.get(Const.INPUT_KWARGS, {}),
        output_data=_data.get(Const.OUTPUT, []),
        call_index=call_index,
        cur_rank=cur_rank
    )


def extract_essential_operators(dump_data: Any, cur_rank: int, common_overflow_num=5):
    """
        减少内存占用，仅筛选出溢出、通信算子等，用于下一步构图
    """
    # 从数据中提取通信算子和nan等溢出问题算子，使用顺序dict保存结果
    # TODO：order dict性能与list+dict性能比较，是否对这里进行改造
    extract_opts = OrderedDict()
    detector = AnomalyDetector()  # 单例，无额外内存占用
    cnt = 0
    index = 0
    for api_name, value in dump_data.get('data', {}).items():
        api_info = _create_api_info(api_name, value, call_index=index, cur_rank=cur_rank)
        index += 1

        is_overflow, is_comm_op = detector.has_overflow(api_info), api_info.is_communication_op
        if cnt < common_overflow_num and is_overflow:
            extract_opts[api_name] = api_info
            cnt += 1
            continue
        # if is_comm_op:
        #     extract_opts[api_name] = api_info

    return extract_opts


def process_on_all_ranks(base_path: str):
    all_rank_ops_data = {}

    # 获取所有rank目录
    for rank_dir in os.listdir(base_path):
        rank_path = os.path.join(base_path, rank_dir)
        if not os.path.isdir(rank_path) or not rank_dir.startswith('rank'):
            print(f"{rank_dir} is not a valid rank directory.")
            continue

        dump_file = os.path.join(rank_path, 'dump.json')
        if not os.path.exists(dump_file):
            print(f"{dump_file} does not exist for {rank_dir}")
            continue

        rank_id = get_rank_id(rank_dir)
        dump_data = load_json(dump_file)
        op_list = extract_essential_operators(dump_data, rank_id)

        if op_list:
            all_rank_ops_data[rank_id] = op_list
        else:
            print(f"No essential operators found for {rank_id}")

    return all_rank_ops_data


def get_rank_id(rank_dir: str) -> int:
    match = re.search(r'rank(\d+)', rank_dir)

    if not match:
        raise ValueError(f"Invalid rank directory: {rank_dir}")
    return int(match.group(1))


if __name__ == '__main__':
    file_path = 'test_data/all_reduce_data'

    data = process_on_all_ranks(file_path)
    print(data)
