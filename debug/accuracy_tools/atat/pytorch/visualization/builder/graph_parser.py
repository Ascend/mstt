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

from ...compare.acc_compare import read_op
from ..graph.graph import Graph
from ..graph.base_node import BaseNode
from ..graph.node_op import NodeOp


class GraphParser:
    def __init__(self):
        pass
    
    def parse(self, construct_dict, data_dict, model_name):
        self.graph = Graph()
        self.data_dict = data_dict
        self.graph.root = BaseNode(NodeOp.module, model_name)
        self.graph.node_map[model_name] = self.graph.root
        self._init_nodes(construct_dict)
        self.data_dict.clear()
        return self.graph
    
    def _init_nodes(self, construct_dict):
        for subnode, upnode in construct_dict.items():
            if upnode:
                up_node = self._get_or_create_node(NodeOp.get_node_op(upnode), upnode)
            else:
                up_node = self.graph.root
            self._get_or_create_node(NodeOp.get_node_op(subnode), subnode, up_node)

    # todo 这个函数也得改改
    def _get_or_create_node(self, op, name, up_node=None):
        if name not in self.graph.node_map:
            # add data
            base_node = BaseNode(op, name, up_node)
            node_data = self.data_dict.get(name, {})
            input_args, input_kwargs, output = GraphParser._get_data_inputs_outputs(node_data)
            # 添加输入输出数据
            GraphParser._add_node_data(node_data, base_node)

            # 添加输入输出数据信息组成的标识，用来匹配npu和标杆的节点
            # 这个东西必须改了,todo
            data_info = GraphParser._get_node_data_info(input_args, input_kwargs, output)
            base_node.data_info = data_info
            self.graph.node_map[name] = base_node
        elif up_node:
            # 如果节点已经存在，但是我们刚刚获取了他的上级节点
            # todo 这里要加个函数
            self.graph.node_map[name].upnode = up_node
            up_node.add_subnode(self.graph.node_map[name])
        return self.graph.node_map[name]
    
    @staticmethod
    def _get_data_inputs_outputs(data_dict: dict):
        input_args = data_dict.get('input_args', [])
        input_kwargs = data_dict.get('input_kwargs', {})
        output = data_dict.get('output', [])

        input_args = input_args if isinstance(input_args, list) else []
        input_kwargs = input_kwargs if isinstance(input_kwargs, dict) else {}
        output = output if isinstance(output, list) else []
        return input_args, input_kwargs, output
    
    # todo 要加入basenode
    @staticmethod
    def _add_node_data(node_data, node):
        input_data = {}
        output_data = {}
        op_parsed_list = read_op(node_data, node.type)
        for item in op_parsed_list:
            full_op_name = item.get('full_op_name', '')
            if 'output' in full_op_name:
                output_data[full_op_name] = item
            else:
                input_data[full_op_name] = item
        node.input_data = input_data
        node.output_data = output_data
    
    @staticmethod
    def _get_data_info(item):
        if isinstance(item, dict):
            return str(item.get('type', 'na')) + '_' + str(item.get('dtype', 'na')) + '_' + str(item.get('shape', 'na'))
        elif isinstance(item, (list, tuple)):
            return str([GraphParser._get_data_info(sub_item) for sub_item in item])
        return ''
    
    @staticmethod
    def _process_node_data_info(items):
        info_str = ''
        for item in items:
            info_str += GraphParser._get_data_info(item)
        return info_str
    
    @staticmethod
    def _get_node_data_info(input_args, input_kwargs, output):
        return GraphParser._process_node_data_info(input_args) + GraphParser._process_node_data_info(input_kwargs) + GraphParser._process_node_data_info(output)
