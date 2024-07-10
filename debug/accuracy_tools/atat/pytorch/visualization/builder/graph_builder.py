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

from .graph_parser import GraphParser
from ..utils import load_json_file, save_json_file


class GraphBuilder:
    @staticmethod
    def build(construct_path, data_path, model_name):
        construct_dict = load_json_file(construct_path)
        data_dict = load_json_file(data_path).get('data', {})
        graph = GraphParser().parse(construct_dict, data_dict, model_name)
        return graph
    
    @staticmethod
    def export_to_json(filename, graph):
        result = GraphBuilder._get_graph_dict(graph)
        save_json_file(filename, result)
    
    # todo 吧两个export归一
    @staticmethod
    def export_graphs_to_json(filename, graph_n, graph_b, tool_tip):
        result = {}
        result['NPU'] = GraphBuilder._get_graph_dict(graph_n)
        result['Bench'] = GraphBuilder._get_graph_dict(graph_b)
        result['Tooltip'] = tool_tip
        save_json_file(filename, result)
    
    @staticmethod
    def _get_graph_dict(graph):
        result = {}
        result['root'] = graph.root.id if graph.root else 'None'
        result['node'] = {}
        # todo 可以把这个遍历删除
        GraphBuilder._export_dfs(graph.root, result['node'])
        return result
    
    @staticmethod
    def _export_dfs(node, result):
        info = node.get_yaml_dict()
        result[node.id] = info
        for subnode in node.subnodes:
            GraphBuilder._export_dfs(subnode, result)
