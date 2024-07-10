# Copyright (c) 2024, Huawei Technologies Co., Ltd.
# All rights reserved.
#
# Licensed under the Apache License, Version 2.0  (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import re
from ...compare.acc_compare import read_op, merge_tensor, get_accuracy, task_dumppath_get, _do_multi_process
from ..utils import GraphConst
from ....core.utils import print_info_log


def get_compare_mode(dump_path_param):
    """
    获得比较模式，包括summary、MD5和真实数据三种模式
    Args:
        dump_path_param: 调用acc_compare接口所以来的参数结构
    Returns: 0 summary mode, 1 md5 mode, 2 true data mode
    """
    summary_compare, md5_compare = task_dumppath_get(dump_path_param)
    if summary_compare: 
        compare_mode = GraphConst.SUMMARY_COMPARE
    elif md5_compare:
        compare_mode = GraphConst.MD5_COMPARE
    else:
        compare_mode = GraphConst.REAL_DATA_COMPARE
    return compare_mode

def run_real_data(dump_path_param, csv_path):
    """
    多进程运行生成真实数据
    Args:
        dump_path_param: 调用acc_compare接口所以来的参数结构
        csv_path: 生成文件路径
    """
    _do_multi_process(dump_path_param, csv_path)

def parse_raw_data(data_dict: dict):
    """
    进行dump的原始数据解析，提取三个关键字段以进一步处理
    """
    input_args = data_dict.get('input_args', [])
    input_kwargs = data_dict.get('input_kwargs', {})
    output = data_dict.get('output', [])

    input_args = input_args if isinstance(input_args, list) else []
    input_kwargs = input_kwargs if isinstance(input_kwargs, dict) else {}
    output = output if isinstance(output, list) else []

    return input_args, input_kwargs, output

def get_input_output(node_data, node_id):
    """
    将dump的原始数据进行拆解，分解为output和input两个数据
    Args:
        node_data: 属于单个节点的dump数据
        node_id: 节点名字
    """
    input_data = {}
    output_data = {}
    op_parsed_list = read_op(node_data, node_id)
    for item in op_parsed_list:
        full_op_name = item.get('full_op_name', '')
        if 'output' in full_op_name:
            output_data[full_op_name] = item
        else:
            input_data[full_op_name] = item
    return input_data, output_data

def get_node_tag(inputs):
    """
    基于inputs生成节点专属tag，一次判断节点是否相同
    """
    result = ""
    for single_input in inputs:
        info = ''
        for item in single_input:
            info += _get_single_tag(item) 
        result += info
    return result

def format_node_data(data_dict):
    """
    批量进行节点数据的输出
    """
    del_list = ['requires_grad', 'data_name', 'full_op_name']
    for _, value in data_dict.items():
        if not isinstance(value, dict):
            continue
        for item in del_list:
            if item in value:
                del value[item]
        _format_data(value)
    return data_dict

def compare_node(node_ids, data_dicts, stack_json_data, is_summary_compare, is_md5_compare):
    """
    调用acc_compare.py中的get_accuracy获得精度对比指标
    真实数据对比模式无法获得精度对比指标，需要调用多进程比对接口
    Returns: 包含参数信息和对比指标（真实数据对比模式除外）的list
    """
    merge_n = _parse_node(node_ids[0], data_dicts[0], stack_json_data, is_summary_compare, is_md5_compare)
    merge_b = _parse_node(node_ids[1], data_dicts[1], stack_json_data, is_summary_compare, is_md5_compare)
    result = []
    get_accuracy(result, merge_n, merge_b, is_summary_compare, is_md5_compare)
    return result

def _get_single_tag(item):
    if isinstance(item, dict):
        return str(item.get('type', GraphConst.TAG_NA)) + '_' + str(item.get('dtype', GraphConst.TAG_NA)) + '_' + str(item.get('shape', GraphConst.TAG_NA))
    elif isinstance(item, (list, tuple)):
        return str([_get_single_tag(sub_item) for sub_item in item])
    return ''

def _parse_node(node_id, data_dict, stack_json_data, is_summary_compare, is_md5_compare):
    """
    转换节点，使其能够作为acc_compare.py中的get_accuracy的入参
    """
    op_parsed_list = read_op(data_dict.get(node_id, {}), node_id)
    if node_id in stack_json_data:
        op_parsed_list.append(
            {'full_op_name': node_id, 'full_info': stack_json_data[node_id]})
    else:
        op_parsed_list.append({'full_op_name': node_id, 'full_info': None})
    return merge_tensor(op_parsed_list, is_summary_compare, is_md5_compare)

def _format_decimal_string(s):
    """
    使用正则表达式匹配包含数字、小数点和可选的百分号的字符串
    """
    pattern = re.compile(r'\d{1,20}\.\d{1,20}%?')
    matches = pattern.findall(s)
    for match in matches:
        is_percent = match.endswith('%')
        number_str = match.rstrip('%')
        decimal_part = number_str.split('.')[1]
        # 如果小数位数大于6，进行处理
        if len(decimal_part) > GraphConst.ROUND_TH:
            number_float = float(number_str)
            if is_percent:
                number_float /= 100
            formatted_number = f"{number_float:.{GraphConst.ROUND_TH}f}"
            # 如果原来是百分数，加回百分号
            if is_percent:
                formatted_number += '%'
            # 替换原字符串中的数值部分
            s = s.replace(match, formatted_number)
    return s

def _format_data(data_dict):
    """
    格式化数据，小数保留6位，处理一些异常值
    """
    for key, value in data_dict.items():
        if isinstance(value, str):
            # 将单引号删掉，None换成null避免前端解析错误
            value = value.replace("'", "").replace('None', 'null')
            value = _format_decimal_string(value)
        if value is None or value == ' ':
            value = 'null'
        if isinstance(value, float):
            value = round(value, GraphConst.ROUND_TH)
        if not isinstance(value, (list, tuple, dict, str)):
            value = str(value)
        data_dict[key] = value
