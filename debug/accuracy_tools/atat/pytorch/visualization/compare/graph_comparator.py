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

import os
import json
import pandas as pd
from ..utils import Suggestions, GraphConst, load_json_file, write_csv_data
from ..graph.node_op import NodeOp
from .comparator import Comparator
from ...compare.acc_compare import read_op, merge_tensor, get_accuracy
from ....core.utils import Const
from ...compare.acc_compare import task_dumppath_get, _do_multi_process


class GraphComparator:
    def __init__(self, graphs, data_paths, stack_path, output_path):
        self.graph_n = graphs[0]
        self.graph_b = graphs[1]
        self._parse_param(data_paths, stack_path, output_path)
    
    def _parse_param(self, data_paths, stack_path, output_path):
        self.dump_path_param = {
            'npu_json_path': data_paths[0],
            'bench_json_path': data_paths[1],
            'stack_json_path': stack_path,
            'is_print_compare_log': True
        }
        self.output_path = output_path
        summary_compare, md5_compare = task_dumppath_get(self.dump_path_param)
        self.comparator = Comparator(summary_compare, md5_compare)
        self.data_n_dict = load_json_file(data_paths[0]).get('data', {})
        self.data_b_dict = load_json_file(data_paths[1]).get('data', {})
        self.stack_json_data = load_json_file(stack_path)
    
    def compare(self):
        self._compare_nodes(self.graph_n.root)
        self._postcompare()
    
    def _postcompare(self):
        if not self.comparator.is_real_data_compare():
            return
        csv_path = os.path.join(self.output_path, GraphConst.CSV_FILE)
        write_csv_data(csv_path, self.comparator.is_md5_compare(), self.comparator.is_summary_compare(), True, self.comparator.csv_data)
        _do_multi_process(self.dump_path_param, csv_path)
        # 从csv文件读取精度指标，添加到node节点中
        df = pd.read_csv(csv_path)
        compare_data_dict = {row[0]: row.tolist() for _, row in df.iterrows()}
        for node in self.comparator.compare_nodes:
            precision_status, precision_index, _ = self.comparator.parse_result(node, [compare_data_dict])
            # todo 常量改成变量
            node.data['precision_status'] = precision_status
            node.data['precision_index'] = precision_index
            if not precision_status:
                self.comparator.add_error_key(node.output_data)
                self.add_suggestions(node)
        if os.path.isfile(csv_path):
            os.remove(csv_path)
    
    @staticmethod
    def add_suggestions(node):
        """
        精度疑似有问题时，提供一些建议
        """
        if node.op == NodeOp.module:
            node.suggestions['text'] = Suggestions.Module
            node.suggestions[Suggestions.PTDBG] = Suggestions.PTDBG_URL
        elif node.op == NodeOp.function_api:
            node.suggestions['text'] = Suggestions.API
            node.suggestions[Suggestions.API_ACCURACY_CHECKER] = Suggestions.API_ACCURACY_CHECKER_URL
    
    def _compare_nodes(self, node_n):
        """
        递归遍历NPU树中的节点，如果在Bench中找到具有相同名称的节点，检查他们的祖先和参数信息，检查一致则及逆行精度数据对比
        这里采用先序遍历，好处在于当这个节点被比较时，他的先序已经被匹配，这可以为后续的模糊匹配提供重要信息
        Args:
            node_n: NPU节点
        """
        # todo 这个函数也需要改改，把is_matched删掉，
        is_matched, node_b, ancestors = GraphComparator._match_node(node_n, self.graph_b)
        if is_matched:
            ancestors.append(node_b.type)
            node_n.matched_node_link = ancestors
            node_b.matched_node_link = ancestors
            # 真实数据比对只会得到基本信息，并没有精度指标，需要调用多进程对比接口
            compare_result_list = self.compare_node(node_n, node_b)
            if compare_result_list:
                self.comparator.add_csv_data(compare_result_list)
                self.add_compare_result_to_node(node_n, compare_result_list)
        for subnode in node_n.subnodes:
            self._compare_nodes(subnode)
    

    @staticmethod
    def _match_node(node_n, graph_b):
        """
        给定节点n，在另一个graph中匹配它对应的节点。前置条件是它的父节点匹配已经完成
        目前采用完全匹配的方式，后续可能在这里加入一定的模糊匹配逻辑
        返回匹配结果，匹配到的系欸但，以及祖先列表
        """
        if node_n.id not in graph_b.node_map:
            return False, None, None
        node_b = graph_b.node_map[node_n.id]
        if node_n.data_info != node_b.data_info:
            return False, None, None
        ancestors_n = node_n.get_ancestors()
        ancestors_b = node_b.get_ancestors()
        if ancestors_n != ancestors_b:
            return False, None, None
        return True, node_b, ancestors_n

    def compare_node(self, node_n, node_b):
        """
        调用acc_compare.py中的get_accuracy获得精度对比指标
        真实数据对比模式无法获得精度对比指标，需要调用多进程比对接口
        Args:
            node_n: NPU节点
            node_b: Bench节点
        Returns: 包含参数信息和对比指标（真实数据对比模式除外）的list
        """
        result = []
        # todo 写一个atat adpator
        merge_n = self.parse_node(node_n, self.data_n_dict)
        merge_b = self.parse_node(node_b, self.data_b_dict)
        get_accuracy(result, merge_n, merge_b, self.comparator.is_summary_compare(), self.comparator.is_md5_compare())
        return result

    def parse_node(self, node, data_dict):
        """
        转换节点，使其能够作为acc_compare.py中的get_accuracy的入参
        """
        op_parsed_list = read_op(data_dict.get(node.type, {}), node.type)
        if node.type in self.stack_json_data:
            op_parsed_list.append(
                {'full_op_name': node.type, 'full_info': self.stack_json_data[node.type]})
        else:
            op_parsed_list.append({'full_op_name': node.type, 'full_info': None})
        return merge_tensor(op_parsed_list, self.comparator.is_summary_compare(), self.comparator.is_md5_compare())
    
    def add_compare_result_to_node(self, node, compare_result_list):
        """
        将比对结果添加到节点的输入输出数据中
        Args:
            node: 节点
            compare_result_list: 包含参数信息和对比指标（真实数据对比模式除外）的list
        """
        # 真实数据比对，先暂存节点，在多进程对比得到精度指标后，再将指标添加到节点中
        if self.comparator.prepare_real_data(node):
            return
        compare_in_dict = {}
        compare_out_dict = {}
        # input和output对比数据分开
        for item in compare_result_list:
            if 'output' in item[0]:
                compare_out_dict[item[0]] = item
            else:
                compare_in_dict[item[0]] = item
        precision_status, precision_index, other_dict = self.comparator.parse_result(node, [compare_in_dict, compare_out_dict])
        node.data['precision_status'] = precision_status
        node.data['precision_index'] = precision_index
        node.data.update(other_dict)
        if not precision_status:
            self.comparator.add_error_key(node.output_data)
            self.add_suggestions(node)
