import re
import math

from msprobe.core.common.const import Const
from msprobe.visualization.graph.graph import Graph, BaseNode
from msprobe.visualization.graph.node_op import NodeOp
from msprobe.core.common.log import logger
from msprobe.visualization.utils import GraphConst
from msprobe.core.common.exceptions import MsprobeException


class GraphMerger:
    """主合并入口，负责路由到不同的并行策略处理器"""

    def __init__(self, build_graph_results, parallel_param, is_bench=False):
        self.strategy = self._select_strategy(
            build_graph_results,
            parallel_param,
            is_bench
        )

    @staticmethod
    def _select_strategy(results, param, is_bench):
        """选择并行策略处理器"""
        if param.tp == param.pp == param.rank_size == 1:
            return NoParallelMerger(results, param, is_bench)
        elif param.tp == param.rank_size:
            return TPMerger(results, param, is_bench)
        elif param.pp == param.rank_size:
            return PPMerger(results, param, is_bench)
        elif param.pp == 1:
            return TPDPMerger(results, param, is_bench)
        elif param.tp == 1:
            return PPDPMerger(results, param, is_bench)
        elif param.tp * param.pp == param.rank_size:
            return TPPPMerger(results, param, is_bench)
        else:
            return FullMerger(results, param, is_bench)

    def merge_graph(self):
        return self.strategy.merge_graphs()


class BaseGraphMerger:
    """合并器基类，包含公共方法和工具函数"""

    def __init__(self, build_graph_results, parallel_param, is_bench):
        self.unmerged_module = [Const.CLIP_GRAD, Const.OPTIMIZER]
        self.dtype_list = Const.TORCH_INT_DTYPE + Const.TORCH_FLOAT_DTYPE
        self.build_graph_results = build_graph_results
        self.parallel_param = parallel_param
        self.is_bench = is_bench
        self.log_prefix = '[Bench]' if self.is_bench else '[NPU]'
        self._add_all_nodes_rank()

    @staticmethod
    def sort_merged_api_collection(graph):
        def extract_rank(node):
            match = re.search(r'_Rank(\d+)', node.id)
            if match:
                return int(match.group(1))
            return None

        for sub_node in graph.root.subnodes:
            if sub_node.op == NodeOp.api_collection and sub_node.id.startswith(
                    GraphConst.APIS_BETWEEN_MODULES_ALL_RANKS):
                sub_node.subnodes = sorted(sub_node.subnodes, key=extract_rank)

    @staticmethod
    def _update_node_data_key(old_id, new_id, data_dict):
        new_dict = {}
        for key, value in data_dict.items():
            new_key = key.replace(old_id, new_id)
            if 'full_op_name' in value:
                value['full_op_name'] = value.get('full_op_name').replace(old_id, new_id)
            new_dict[new_key] = value
        return new_dict

    @staticmethod
    def _compare_value_same(main_value, other_value, has_uncertainty=False):
        if not isinstance(main_value, (int, float)) or not isinstance(other_value, (int, float)):
            return True
        # 没开启确定性计算，各rank的mean和norm有细微差异，如果相对误差在阈值内则认为是相同的
        if has_uncertainty:
            diff = abs(main_value - other_value)
            if math.isnan(diff):
                return math.isnan(main_value) and math.isnan(other_value)
            elif math.isinf(diff):
                return math.isinf(main_value) and math.isinf(other_value)
            else:
                uncertainty_threshold = 1e-6
                if main_value == 0:
                    return diff < uncertainty_threshold
                else:
                    return diff / main_value < uncertainty_threshold
        else:
            return main_value == other_value

    def merge_graphs(self):
        raise NotImplementedError("This method should be implemented by subclasses.")

    def merge_graph_api_collection(self, results: list):
        """
        graph合并时，将各rank的游离api集合合并为一个总的游离api集合

        example:

            rank0: Apis_Between_Modules.0                   rank1: Apis_Between_Modules.0
                   Module.module.Float16Module.forward.0           Module.module.Float16Module.forward.0
                   Apis_Between_Modules.1                          Apis_Between_Modules.1

            merged: Apis_Between_Modules_All_Ranks.0
                      |_ Apis_Between_Modules_Rank0.0
                      |_ Apis_Between_Modules_Rank1.0
                    Module.module.Float16Module.forward.0
                    Apis_Between_Modules_All_Ranks.1
                      |_ Apis_Between_Modules_Rank0.1
                      |_ Apis_Between_Modules_Rank1.1
        """
        main_graph_result = results[0]
        main_root_sub_nodes = main_graph_result.graph.root.subnodes
        new_main_root_sub_nodes = []
        for main_node in main_root_sub_nodes:
            # 如果游离api集合已合并为一个总的游离api集合，总的游离api集合之间还要再合并
            if main_node.id.startswith(GraphConst.APIS_BETWEEN_MODULES_ALL_RANKS):
                new_main_root_sub_nodes.append(main_node)
                for other_graph_result in results[1:]:
                    other_node = other_graph_result.graph.get_node(main_node.id)
                    if other_node:
                        for sub_node in other_node.subnodes:
                            sub_node.upnode = main_node
                            main_graph_result.graph.node_map[sub_node.id] = sub_node
                            for sub_sub_node in sub_node.subnodes:
                                main_graph_result.graph.node_map[sub_sub_node.id] = sub_sub_node
                        main_node.subnodes.extend(other_node.subnodes)
            # 游离api集合合并为一个总的游离api集合
            elif main_node.id.startswith(GraphConst.APIS_BETWEEN_MODULES):
                all_collection_node_id = main_graph_result.graph.add_node(NodeOp.api_collection,
                                                                          GraphConst.APIS_BETWEEN_MODULES_ALL_RANKS,
                                                                          id_accumulation=True)
                all_collection_node = main_graph_result.graph.get_node(all_collection_node_id)
                new_main_root_sub_nodes.append(all_collection_node)

                # Apis_Between_Modules.0 --> Apis_Between_Modules_Rank0.0
                origin_main_node_id = main_node.id
                main_node.id = GraphConst.APIS_BETWEEN_MODULES + f'_Rank{main_graph_result.rank}.' + main_node.id[-1]
                all_collection_node.subnodes = [main_node]
                main_node.upnode = all_collection_node
                main_graph_result.graph.node_map[main_node.id] = main_node
                del main_graph_result.graph.node_map[origin_main_node_id]

                for other_graph_result in results[1:]:
                    other_node = other_graph_result.graph.get_node(origin_main_node_id)
                    if other_node:
                        # Apis_Between_Modules.0 --> Apis_Between_Modules_Rank1.0
                        other_node.id = GraphConst.APIS_BETWEEN_MODULES + f'_Rank{other_graph_result.rank}.' + \
                                        other_node.id[-1]
                        main_graph_result.graph.node_map[other_node.id] = other_node
                        for sub_node in other_node.subnodes:
                            # api节点，在api名称上添加rank信息
                            old_id = sub_node.id
                            parts = sub_node.id.split(Const.SEP)
                            parts[1] += f'_rank{other_graph_result.rank}'
                            sub_node.id = Const.SEP.join(parts)
                            sub_node.input_data = self._update_node_data_key(old_id, sub_node.id,
                                                                             sub_node.input_data)
                            sub_node.output_data = self._update_node_data_key(old_id, sub_node.id,
                                                                              sub_node.output_data)
                            main_graph_result.graph.node_map[sub_node.id] = sub_node

                        all_collection_node.subnodes.append(other_node)
                        other_node.upnode = all_collection_node
            else:
                new_main_root_sub_nodes.append(main_node)
        main_graph_result.graph.root.subnodes = new_main_root_sub_nodes

    def split_graph_results_by_groups(self, groups):
        """
        基于pp或tp域，划分待合并的graph
        """
        build_graph_results_groups = []
        rank_results_mapping = {}
        for result in self.build_graph_results:
            rank_results_mapping[result.rank] = result
        for ranks in groups:
            results = []
            for rank in ranks:
                results.append(rank_results_mapping.get(rank))
            build_graph_results_groups.append(results)
        return build_graph_results_groups

    def compare_node_param_data(self, main_node, other_nodes):
        """
        当前节点与若干其他节点比较输入输出参数的数据是否一致，如果发现有不一致的参数，将参数暂存于列表中

        :param main_node: 当前节点
        :param other_nodes: 其他节点列表

        :return: 输入不一致的参数dict，输出不一致的参数dict，两个dict都为空列表代表两个节点的输入输出完全一致
        """
        if not other_nodes:
            return {}, {}
        data_types = {'input_data': {}, 'output_data': {}}
        for data_type, data_dict in data_types.items():
            main_data_dict = getattr(main_node, data_type)
            for key, main_param in main_data_dict.items():
                same_flag = True
                if main_param.get(Const.DTYPE) not in self.dtype_list:
                    continue
                tp_need_merge_params = [main_param]
                for other_node in other_nodes:
                    param_key = key.replace(main_node.id, other_node.id) if main_node.id != other_node.id else key
                    other_param = getattr(other_node, data_type).get(param_key, {})
                    if other_param.get(Const.DTYPE) not in self.dtype_list:
                        break
                    tp_need_merge_params.append(other_param)
                    if not self.compare_param_same(main_param, other_param, has_uncertainty=True):
                        same_flag = False
                if not same_flag:
                    # {input.0: [{"Max": 0, "Min": 0, ...}, {"Max": 0.1, "Min": 0, ...}, ...]}
                    data_dict[key.replace(main_node.id + Const.SEP, '')] = tp_need_merge_params
        return data_types.get('input_data'), data_types.get('output_data')

    def compare_param_same(self, main_param, other_param, has_uncertainty=False):
        if not self._compare_value_same(main_param.get(Const.MAX), other_param.get(Const.MAX)):
            return False
        if not self._compare_value_same(main_param.get(Const.MIN), other_param.get(Const.MIN)):
            return False
        if not self._compare_value_same(main_param.get(Const.MEAN), other_param.get(Const.MEAN), has_uncertainty):
            return False
        if not self._compare_value_same(main_param.get(Const.NORM), other_param.get(Const.NORM), has_uncertainty):
            return False
        return True

    def _add_all_nodes_rank(self):
        for result in self.build_graph_results:
            for node in result.graph.node_map.values():
                node.rank = result.rank


class PPMerger(BaseGraphMerger):
    layers_pattern = re.compile(r"(layers\.|layer\.)\d+(\.)")
    mark_pattern = re.compile(r"%(\d+)%(\d+)$")
    mark = '%'

    @staticmethod
    def _trace_p2p_mapping(p2p_mapping: dict):
        """
        将字典分组为独立的链，每个链都从未访问过的键开始，按照字典中的映射关系进行追踪
        p2p_mapping内容为p2p通信的send映射，追踪映射关系建立pp域

        example: p2p_mapping={0: 2, 1: 3, 2: 4, 3: 5, 4: 6, 5: 7, 6: 4, 7: 5}, return=[[0, 2, 4, 6], [1, 3, 5, 7]]
        """
        visited = set()
        result = []

        def collect_keys(start_key):
            """
            追踪从某一个键开始的所有“连续”键，直到无法再找到下一个键为止
            """
            current_key = start_key
            chain = []
            while current_key in p2p_mapping and current_key not in visited:
                chain.append(current_key)
                visited.add(current_key)
                current_key = p2p_mapping[current_key]
            return chain

        # 主逻辑，遍历所有键
        for key in p2p_mapping:
            if key not in visited:
                chain_result = collect_keys(key)
                if chain_result:
                    result.append(chain_result)

        return result

    def merge_graphs(self):
        _ = self.get_groups()
        self.merge_graph_api_collection(self.build_graph_results)
        return self.merge_pp_graphs(self.build_graph_results)

    def merge_pp_graphs(self, results):
        if not results or len(results) < 2:
            return results
        graphs = [x.graph for x in results]
        main_graph_result = results[0]
        for main_node in main_graph_result.graph.root.subnodes:
            if main_node.op == NodeOp.module and main_node.id not in self.unmerged_module:
                self._merge_nodes(main_graph_result.graph, main_node, graphs[1:])
                self._sort_nodes(main_graph_result.graph, main_node)
        return [main_graph_result]

    def get_groups(self):
        """
        在各rank寻找p2p通信节点，建立各rank之间p2p的映射关系
        """
        p2p_mapping = {}
        for result in self.build_graph_results:
            rank = result.rank
            pp_rank = None
            for node in result.graph.node_map.values():
                if not node.id.startswith(Const.DISTRIBUTED + Const.SEP):
                    continue
                if '.batch_isend_irecv.' in node.id:
                    for p2p_info in node.batch_p2p_info:
                        target_rank = p2p_info.get(GraphConst.PEER)
                        if target_rank is not None and target_rank != rank and p2p_info.get(GraphConst.OP) == 'isend':
                            pp_rank = target_rank
                            break
                elif '.send.' in node.id or '.isend.' in node.id:
                    # example: Distributed.isend.0.forward --> Distributed.isend.0.forward.input.dst
                    dst_kwarg = f'{node.id}{Const.SEP}{Const.INPUT}{Const.SEP}{GraphConst.DST}'
                    dst = node.input_data.get(dst_kwarg, {}).get('value')
                    if dst is not None:
                        pp_rank = dst
                        break
                if pp_rank is not None:
                    break
            if pp_rank is None:
                logger.warning(f'{self.log_prefix} Unable to get pp groups because '
                               f'the batch_isend_irecv, send, or isend were not found.')
            else:
                p2p_mapping[rank] = pp_rank
        pp_groups = self._trace_p2p_mapping(p2p_mapping)
        if not pp_groups:
            pp_groups.append([])
        logger.info(f'{self.log_prefix} All pp groups is {pp_groups}.')
        current_pp = len(pp_groups[0])
        if current_pp == 0:
            current_pp = 1
        if current_pp != self.parallel_param.pp:
            logger.error(f'{self.log_prefix} Get pp groups error, current "pp" value is {current_pp}, '
                         f'but the parallel param "pp" you configured is {self.parallel_param.pp}.')
            raise MsprobeException(MsprobeException.INVALID_PARAM_ERROR)
        return pp_groups

    def _merge_nodes(self, main_graph, main_node, other_graphs):
        """
        其他rank graph中被pp切分的节点，需要合并到main graph
        :main_graph 当前graph
        :main_node 当前节点
        :other_graphs 其他rank graph

        example:
        rank1~rank7的layers被pp切分，需要合并到rank0，并且需要改变序号

        main_graph                              other_graphs
        rank0:                   rank1:             ...          rank7:
            embedding                rotary_pos_emb                  rotary_pos_emb
            rotary_pos_emb           encoder                         encoder
            encoder                   |_ layers.0                     |_ layers.0
             |_ layers.0              |_ layers.1                     |_ layers.1
             |_ layers.1                    |                         |_ final_norm
                                            |                              |
        merged_graph                        |                              |
        rank0:                              |                              |
            embedding                       |                              |
            rotary_pos_emb                  |                              |
            encoder                         |                              |
             |_ layers.0                    |                              |
             |_ layers.1                    |                              |
             |_ layers.2  <-----------------|                              |
             |_ layers.3                                                   |
             ...                                                           |
             |_ layers.14                                                  |
             |_ layers.15 <------------------------------------------------|
             |_ final_norm
        """
        other_nodes = []
        for other_graph in other_graphs:
            other_node = other_graph.get_node(main_node.id)
            # 表明此节点只有main graph有
            # Module.module.module.language_model.embedding.Embedding.forward.0
            if not other_node:
                other_nodes.clear()
                return
            other_nodes.append(other_node)
        if other_nodes:
            param_in, param_out = self.compare_node_param_data(main_node, other_nodes)
            # 各个rank都有的forward模块，且输入一致，输出不一致，判定为模块内部包含被pp切分的模块，此模块的输出要使用最后一个rank的输出
            # Module.module.module.language_model.TransformerLanguageModel.forward.0
            if not param_in and param_out and Const.SEP + Const.FORWARD + Const.SEP in main_node.id:
                main_node.output_data = other_nodes[-1].output_data
            # 各个rank都有的backward模块，且输出一致，输入不一致，判定为模块内部包含被pp切分的模块，此模块的输入要使用最后一个rank的输入
            # Module.module.module.language_model.TransformerLanguageModel.backward.0
            elif param_in and not param_out and Const.SEP + Const.BACKWARD + Const.SEP in main_node.id:
                main_node.input_data = other_nodes[-1].input_data
            # 各个rank都有的模块，且输入输出都不一致，且节点id符合正则，判定为被pp切分的模块，需要合并结构
            # Module.module.module.language_model.encoder.layers.0.ParallelTransformerLayer.forward.0
            elif param_in and param_out and self.layers_pattern.search(main_node.id):
                main_up_node = main_node.upnode
                for other_node in other_nodes:
                    # pp切分中被切分的层在各rank的名称是一样的，这里给其他rank的同名层增加位置和rank标记
                    self._mark_node_id_position_rank(other_node, other_node.rank)
                    self._add_node_to_main_graph(main_graph, other_node)
                    # 其他rank被pp切分的模块节点添加到当前rank的graph
                    other_node.upnode = main_up_node
                    main_up_node.subnodes.append(other_node)
                # 已找到被pp切分的模块节点，不再递归其内部
                return
            self._merge_other_unique_nodes(main_graph, main_node, other_nodes)

        for sub_node in main_node.subnodes:
            if sub_node.op == NodeOp.module:
                self._merge_nodes(main_graph, sub_node, other_graphs)

    def _merge_other_unique_nodes(self, main_graph, main_node, other_nodes):
        """
        其他rank graph中other_node的子节点列表如果包含独有的节点，需要合并到main graph
        :main_graph 当前graph
        :main_node 当前节点
        :other_nodes 其他rank graph中与main_node id相同的节点列表

        example:
        rank7的encoder节点的子节点列表中，final_norm节点对于其他rank来说是独有的节点，需要合并到rank0

        main_graph
        rank0:                   rank1:             ...          rank7:
            encoder(main_node)       encoder(other_node)             encoder(other_node)
             |_ layers.0              |_ layers.0                     |_ layers.0
             |_ layers.1              |_ layers.1                     |_ layers.1
                        <------------------------------------------   |_ final_norm
        """
        lists = [main_node.subnodes]
        for other_node in other_nodes:
            lists.append(other_node.subnodes)
        dicts = [{node.id: node for node in lst} for lst in lists]
        unique_node_ids = {}
        # 计算每个集合的独有元素
        for i, current_dict in enumerate(dicts):
            other_ids = set()
            for j, other_dict in enumerate(dicts):
                if i != j:
                    # 更新并集，添加当前遍历到的集合的元素
                    other_ids.update(other_dict.keys())
            result = set(current_dict.keys()) - other_ids
            if i != 0 and result:
                # 计算当前集合与其他集合并集的差集，即独有元素，保持原始顺序
                unique_node_ids[i] = [node_id for node_id in current_dict if node_id in result]
        unique_nodes = []
        if unique_node_ids:
            for i, items in unique_node_ids.items():
                for item in items:
                    unique_nodes.append(dicts[i].get(item))
        if unique_nodes:
            for unique_node in unique_nodes:
                self._mark_node_id_position_rank(unique_node, unique_node.rank)
                self._add_node_to_main_graph(main_graph, unique_node)
                main_node.subnodes.append(unique_node)
                unique_node.upnode = main_node

    def _sort_nodes(self, main_graph, node):
        if self.mark_pattern.search(node.id):
            is_forward = (Const.SEP + Const.FORWARD + Const.SEP in node.id or
                          Const.SEP + Const.FORWARD + self.mark in node.id)
            new_sub_nodes1, new_sub_nodes2 = [], []
            for item in node.upnode.subnodes:
                if self.mark_pattern.search(item.id):
                    new_sub_nodes2.append(item)
                else:
                    new_sub_nodes1.append(item)
            # forward先按rank升序排列，再按position升序排列; backward先按rank降序排列，再按position升序排列
            order = True if is_forward else False
            new_sub_nodes2.sort(key=lambda n: self._get_node_sort_rule(n, rank_ascending=order))
            new_sub_nodes = new_sub_nodes1 + new_sub_nodes2 if is_forward else new_sub_nodes2 + new_sub_nodes1
            index = -1
            if is_forward:
                for item in new_sub_nodes:
                    if self.layers_pattern.search(item.id):
                        index += 1
                    if self.mark_pattern.search(item.id):
                        item.pp_index = index
            else:
                for i in reversed(range(len(new_sub_nodes))):
                    item = new_sub_nodes[i]
                    if self.layers_pattern.search(item.id):
                        index += 1
                    if self.mark_pattern.search(item.id):
                        item.pp_index = index

            for item in new_sub_nodes2:
                self._update_node_id(main_graph, item)

            node.upnode.subnodes = new_sub_nodes
        for sub_node in node.subnodes:
            self._sort_nodes(main_graph, sub_node)

    def _add_node_to_main_graph(self, main_graph: Graph, node: BaseNode):
        if node.id in main_graph.node_map:
            logger.warning(f'{node.id} is exist!')
        else:
            main_graph.node_map[node.id] = node
        for sub_node in node.subnodes:
            self._add_node_to_main_graph(main_graph, sub_node)

    def _get_node_sort_rule(self, node, rank_ascending=True):
        match = self.mark_pattern.search(node.id)
        if match:
            # position代表当前节点在父节点中的位置序号
            position, rank = int(match.group(1)), int(match.group(2))
            if rank_ascending:
                return rank, position
            else:
                return -rank, position
        return (float('inf'), float('inf')) if rank_ascending else (-float('inf'), -float('inf'))

    def _mark_node_id_position_rank(self, node: BaseNode, rank):
        position = 0
        for index, item in enumerate(node.upnode.subnodes):
            if item.id == node.id:
                position = index
                break
        # 各rank重复节点添加所处层级位置排序信息position和rank号，用%分隔
        node.id = node.id + f'{self.mark}{position}' + f'{self.mark}{rank}'
        for sub_node in node.subnodes:
            self._mark_node_id_position_rank(sub_node, rank)

    def _update_node_id(self, graph, node: BaseNode, pp_index=""):
        # 修改节点id之前删除node_map的信息，修改完再添加回去
        if node.id not in graph.node_map:
            logger.warning(f'Update node id {node.id} fail!')
            return
        del graph.node_map[node.id]
        old_id = self.mark_pattern.sub("", node.id)

        if node.op == NodeOp.module:
            # 被pp切分的模块节点，基于位置和rank信息修改模块名称计数信息，例如layers.0改为layers.5
            if self.layers_pattern.search(node.id) and self.mark_pattern.search(node.id):
                if hasattr(node, 'pp_index'):
                    pp_index = str(node.pp_index)
                node.id = self.layers_pattern.sub(r"\g<1>" + pp_index + r"\g<2>", node.id)
        else:
            # api节点，在api名称上添加rank信息
            parts = node.id.split(Const.SEP)
            parts[1] += f'_rank{node.id[-1]}'
            node.id = Const.SEP.join(parts)

        # 把之前添加的位置和rank信息删掉
        node.id = self.mark_pattern.sub("", node.id)
        # node id更新了，那么data的key中包含node id也要更新
        node.input_data = self._update_node_data_key(old_id, node.id, node.input_data)
        node.output_data = self._update_node_data_key(old_id, node.id, node.output_data)

        graph.node_map[node.id] = node
        for sub_node in node.subnodes:
            self._update_node_id(graph, sub_node, pp_index)


class TPMerger(BaseGraphMerger):
    rank_pattern = re.compile(r"_rank(\d+)\.")

    @staticmethod
    def _merge_params(tp_need_merge_param: dict):
        """
        合并tp切分的各rank参数统计值
        tp_need_merge_param: {input.0: [{"Max": 0, "Min": 0, ...}, {"Max": 0.1, "Min": 0, ...}, ...]}

        return: 计算详情
        example:
        This data is the merged data after tensor parallelism(TP), and the data is merged from rank [0, 1, 2, 3]
        The Max value merging method for input.0 is: max(0.31, 0.33, 0.36, 0.32) = 0.36
        The Min value merging method for input.0 is: min(-0.33, -0.31, -0.31, -0.37) = -0.37
        The Mean value merging method for input.0 is: (-0.01 + 0.002 + 0.0007 + -0.1) / 4 = -0.026825
        The Norm value merging method for input.0 is: (3.6 ** 2 + 3.18 ** 2 + 3.65 ** 2 + 3.6 ** 2) ** 0.5 = 7.025
        """
        merge_info = []
        for key, param_list in tp_need_merge_param.items():
            norm_type = 2.0
            if len(param_list) < 2:
                return merge_info
            main_param = param_list[0]
            max_value = main_param.get(Const.MAX)
            min_value = main_param.get(Const.MIN)
            mean_value = main_param.get(Const.MEAN)
            origin_norm_value = main_param.get(Const.NORM)
            norm_value = pow(origin_norm_value, norm_type)
            max_info = f'The Max value merging method for {key} is: max({max_value}'
            min_info = f'The Min value merging method for {key} is: min({min_value}'
            mean_info = f'The Mean value merging method for {key} is: ({mean_value}'
            norm_info = f'The Norm value merging method for {key} is: ({origin_norm_value} ** 2'
            for other_param in param_list[1:]:
                origin_max_value = other_param.get(Const.MAX)
                origin_min_value = other_param.get(Const.MIN)
                origin_mean_value = other_param.get(Const.MEAN)
                origin_norm_value = other_param.get(Const.NORM)
                max_value = max(max_value, origin_max_value)
                min_value = min(min_value, origin_min_value)
                mean_value += origin_mean_value
                norm_value += pow(origin_norm_value, norm_type)
                max_info += f', {origin_max_value}'
                min_info += f', {origin_min_value}'
                mean_info += f' + {origin_mean_value}'
                norm_info += f' + {origin_norm_value} ** 2'
            main_param[Const.MAX] = max_value
            main_param[Const.MIN] = min_value
            main_param[Const.MEAN] = mean_value / len(param_list)
            main_param[Const.NORM] = pow(norm_value, 1 / norm_type)
            max_info += f') = {max_value}'
            min_info += f') = {min_value}'
            mean_info += f') / {len(param_list)} = {main_param[Const.MEAN]}'
            norm_info += f') ** 0.5 = {main_param[Const.NORM]}'
            merge_info.extend([max_info, min_info, mean_info, norm_info])
        return merge_info

    @staticmethod
    def _get_need_merge_node(main_node, other_graphs, tp_merge_mapping):
        """
        获取需要TP合并的节点列表

        如果是TP+PP的混合并行，此时数据已经被PP合并过，一些node_id被标记上rank信息，此时需要基于rank映射才能获取到需要TP合并的节点列表，例如：
        main_node = Torch.matmul_rank4.32.forward  other_node = Torch.matmul_rank5.32.forward
        需要建立4->5的映射，才能基于Torch.matmul_rank4.32.forward找到Torch.matmul_rank5.32.forward

        tp_merge_mapping:基于tp域建立的rank映射
        例如rank=8，PP = [[0, 4], [1, 5], [2, 6], [3, 7]]; TP=[[0, 1, 2, 3], [4, 5, 6, 7]]
        PP合并后剩余[[0], [1], [2], [3]]（4合并到0，5合并到1...）
        此时rank0里有rank4的节点，rank1里有rank5的节点...
        按照TP域[4, 5, 6, 7]，rank4~rank7进行TP合并，得到映射tp_merge_mapping{4: [5, 6, 7]}

        例如rank=8，PP = [[0, 2, 4, 6], [1, 3, 5, 7]]; TP=[[0, 1], [2, 3], [4, 5], [6, 7]]
        PP合并后剩余[[0], [1]]（2 4 6合并到0，3 5 7合并到1）
        此时rank0里有rank2 rank4 rank6的节点，rank1里有rank3 rank5 rank7的节点
        按照TP域[2, 3], [4, 5], [6, 7]，rank2和rank3/rank4和rank5/rank6和rank7进行TP合并
        得到映射tp_merge_mapping{2: [3], 4: [5], 6: [7]}

        """
        other_nodes = []
        match = TPMerger.rank_pattern.search(main_node.id)
        # 节点名称被标记rank信息，且提供了映射
        if match and tp_merge_mapping:
            rank = int(match.group(1))
            tp_mapping_ranks = tp_merge_mapping.get(rank)
            if not tp_mapping_ranks:
                return other_nodes
            if len(tp_mapping_ranks) != len(other_graphs):
                return other_nodes
            for i, graph in enumerate(other_graphs):
                # 基于映射得到目标rank，替换node_id当前rank信息后去目标graph取node
                tp_mapping_id = TPMerger.rank_pattern.sub(f"_rank{tp_mapping_ranks[i]}.", main_node.id)
                other_node = graph.node_map.get(tp_mapping_id)
                if not other_node or main_node.get_ancestors() != other_node.get_ancestors():
                    other_nodes.clear()
                    break
                other_nodes.append(other_node)
        else:
            for graph in other_graphs:
                other_node = graph.node_map.get(main_node.id)
                if not other_node or main_node.get_ancestors() != other_node.get_ancestors():
                    other_nodes.clear()
                    break
                other_nodes.append(other_node)

        return other_nodes

    def merge_graphs(self):
        _ = self.get_groups()
        self.merge_graph_api_collection(self.build_graph_results)
        return self.merge_tp_graphs(self.build_graph_results)

    def merge_tp_graphs(self, results, tp_merge_mapping=None):
        if not results or len(results) < 2:
            return results
        graphs = [x.graph for x in results]
        main_graph_result = results[0]
        for main_node in main_graph_result.graph.node_map.values():
            if (not main_node.upnode or main_node.upnode.op != NodeOp.module or
                    main_node.upnode.id in self.unmerged_module or main_node.id.startswith(Const.DISTRIBUTED)
                    or main_node.parallel_merge_info != []):
                continue
            self._handle_tp_matmul_reduce(main_node, graphs[1:], tp_merge_mapping)
            other_nodes = self._get_need_merge_node(main_node, graphs[1:], tp_merge_mapping)
            tp_need_merge_param_in, tp_need_merge_param_out = self.compare_node_param_data(main_node, other_nodes)
            if tp_need_merge_param_in or tp_need_merge_param_out:
                # 获取节点合并前的原始rank
                ranks = [main_node.rank]
                for other_node in other_nodes:
                    ranks.append(other_node.rank)

                main_node.parallel_merge_info.append(f'This data is the merged data after tensor parallelism(TP), '
                                                     f'and the data is merged from rank {ranks}.')
                merge_info_in = self._merge_params(tp_need_merge_param_in)
                merge_info_out = self._merge_params(tp_need_merge_param_out)
                main_node.parallel_merge_info.extend(merge_info_in + merge_info_out)
        return [main_graph_result]

    def get_groups(self):
        tp_groups = []
        for result in self.build_graph_results:
            for node in result.graph.node_map.values():
                if 'reduce_scatter' in node.id or 'all_reduce' in node.id:
                    group_ranks = node.input_data.get(f'{node.id}.input.group', {}).get('group_ranks')
                    if group_ranks and group_ranks not in tp_groups:
                        tp_groups.append(group_ranks)
                    break
        if not tp_groups:
            tp_groups.append([])
        logger.info(f'{self.log_prefix} All tp groups is {tp_groups}.')
        current_tp = len(tp_groups[0])
        if current_tp == 0:
            current_tp = 1
        if current_tp != self.parallel_param.tp:
            logger.error(f'{self.log_prefix} Get tp groups error, current "tp" value is {current_tp}, '
                         f'but the parallel param "tp" you configured is {self.parallel_param.tp}.')
            raise MsprobeException(MsprobeException.INVALID_PARAM_ERROR)
        return tp_groups

    def _handle_tp_matmul_reduce(self, node, other_graphs, tp_merge_mapping):
        """
        前向RowParallel和反向ColumnParallel层的matmul输出需要替换成matmul计算完成后all_reduce/reduce_scatter的输出
        """
        if node.op != NodeOp.module:
            return
        splits = node.id.split(Const.SEP)
        if len(splits) < 4:
            return
        if ((splits[-2] == Const.FORWARD and 'RowParallelLinear' in splits[-3]) or
                (splits[-2] == Const.BACKWARD and 'ColumnParallelLinear' in splits[-3])):
            matmul_list = []
            reduce_list = []
            for sub_node in node.subnodes:
                if 'matmul' in sub_node.id:
                    matmul_list.append(sub_node)
                if ('_reduce_scatter_base' in sub_node.id or 'reduce_scatter_tensor' in sub_node.id or
                        'all_reduce' in sub_node.id):
                    reduce_list.append(sub_node)
            if not matmul_list or not reduce_list:
                return
            for matmul_node in matmul_list:
                if not matmul_node.output_data:
                    continue
                # matmul的output0，将传递给all_reduce/reduce_scatter，作为all_reduce的input0，或作为reduce_scatter的input1
                matmul_node_output_param = list(matmul_node.output_data.values())[0]
                for reduce_node in reduce_list:
                    if not reduce_node.output_data:
                        continue
                    if 'all_reduce' in reduce_node.id:
                        if not reduce_node.input_data:
                            continue
                        reduce_node_input_param = list(reduce_node.input_data.values())[0]
                    else:
                        if len(reduce_node.input_data) < 2:
                            continue
                        reduce_node_input_param = list(reduce_node.input_data.values())[1]
                    if self.compare_param_same(matmul_node_output_param, reduce_node_input_param):
                        # matmul的input统计值与其他rank的数据进行合并
                        other_nodes = self._get_need_merge_node(matmul_node, other_graphs, tp_merge_mapping)
                        tp_need_merge_param_in, _ = self.compare_node_param_data(matmul_node, other_nodes)
                        if tp_need_merge_param_in:
                            ranks = [matmul_node.rank]
                            for other_node in other_nodes:
                                ranks.append(other_node.rank)
                            matmul_node.parallel_merge_info.append(
                                f'This data is the merged data after tensor parallelism(TP), '
                                f'and the data is merged from rank {ranks}.')
                            merge_info_in = self._merge_params(tp_need_merge_param_in)
                            matmul_node.parallel_merge_info.extend(merge_info_in)
                        # matmul的output0替换为all_reduce/reduce_scatter的output0
                        reduce_node_output_param = list(reduce_node.output_data.values())[0]
                        matmul_node_output_param[Const.MAX] = reduce_node_output_param.get(Const.MAX)
                        matmul_node_output_param[Const.MIN] = reduce_node_output_param.get(Const.MIN)
                        matmul_node_output_param[Const.MEAN] = reduce_node_output_param.get(Const.MEAN)
                        matmul_node_output_param[Const.NORM] = reduce_node_output_param.get(Const.NORM)
                        full_op_name = reduce_node_output_param.get('full_op_name')
                        param_name = full_op_name if full_op_name else reduce_node.id
                        matmul_node.parallel_merge_info.append(f'The output of this data is merged from {param_name}')
                        reduce_list.remove(reduce_node)
                        break


class NoParallelMerger(BaseGraphMerger):
    """无并行情况处理器"""

    def merge_graphs(self):
        self.merge_graph_api_collection(self.build_graph_results)
        return self.build_graph_results


class TPDPMerger(BaseGraphMerger):
    """TP+DP混合处理器"""

    def merge_graphs(self):
        tp_merger = TPMerger(self.build_graph_results, self.parallel_param, self.is_bench)
        results_groups = self.split_graph_results_by_groups(tp_merger.get_groups())
        results = []
        for result_groups in results_groups:
            self.merge_graph_api_collection(result_groups)
            results.extend(tp_merger.merge_tp_graphs(result_groups))
        return results


class PPDPMerger(BaseGraphMerger):
    """PP+DP混合处理器"""

    def merge_graphs(self):
        pp_merger = PPMerger(self.build_graph_results, self.parallel_param, self.is_bench)
        results_groups = self.split_graph_results_by_groups(pp_merger.get_groups())
        results = []
        for result_groups in results_groups:
            self.merge_graph_api_collection(result_groups)
            results.extend(pp_merger.merge_pp_graphs(result_groups))
        return results


class TPPPMerger(BaseGraphMerger):
    """TP+PP混合处理器"""

    def merge_graphs(self):
        tp_merger = TPMerger(self.build_graph_results, self.parallel_param, self.is_bench)
        pp_merger = PPMerger(self.build_graph_results, self.parallel_param, self.is_bench)
        pp_groups = pp_merger.get_groups()
        tp_groups = tp_merger.get_groups()
        # 进入TP+PP混合处理器，PP和TP必然大于1
        tp_merge_mapping = {}
        for tp_group in tp_groups[1:]:
            tp_merge_mapping[tp_group[0]] = tp_group[1:]
        self.merge_graph_api_collection(self.build_graph_results)
        # 先合并pp，需要知道pp域，在各自pp域中合并
        results_groups_pp = self.split_graph_results_by_groups(pp_groups)
        pp_results = []
        for results in results_groups_pp:
            pp_results.extend(pp_merger.merge_pp_graphs(results))
        # pp合并完成后，直接进行tp合并，最终得到一个graph
        tp_result = tp_merger.merge_tp_graphs(pp_results, tp_merge_mapping)
        self.sort_merged_api_collection(tp_result[0].graph)
        return tp_result


class FullMerger(BaseGraphMerger):
    """TP+PP+DP混合处理器"""

    def merge_graphs(self):
        """
        example:
            rank=8 pp=2 tp=2 dp=2
            pp groups: [0 4][1 5][2 6][3 7]
            tp groups:[0 1][2 3][4 5][6 7]

            pp合并后得到[0] [1] [2] [3]: 根据pp groups，4合并到0，5合并到1，6合并到2，7合并到3
            tp合并后得到[0] [2]: 根据tp groups，1合并到0，3合并到2
            最终得到2个graph
        """
        tp_merger = TPMerger(self.build_graph_results, self.parallel_param, self.is_bench)
        pp_merger = PPMerger(self.build_graph_results, self.parallel_param, self.is_bench)
        pp_groups = pp_merger.get_groups()
        tp_groups = tp_merger.get_groups()
        tp_merge_mapping = {}
        for tp_group in tp_groups[1:]:
            tp_merge_mapping[tp_group[0]] = tp_group[1:]
        # 先合并pp，需要知道pp域，在各自pp域中合并
        results_groups_pp = self.split_graph_results_by_groups(pp_groups)
        pp_results = {}
        for pp_result in results_groups_pp:
            self.merge_graph_api_collection(pp_result)
            pp_result = pp_merger.merge_pp_graphs(pp_result)[0]
            pp_results[pp_result.rank] = pp_result
        # pp合并完成后，基于tp域划分pp合并结果
        lists_to_be_tp_merged = []
        for tp_group in tp_groups:
            list_to_be_tp_merged = []
            for rank in tp_group:
                pp_result = pp_results.get(rank)
                if pp_result:
                    list_to_be_tp_merged.append(pp_result)
            if list_to_be_tp_merged:
                lists_to_be_tp_merged.append(list_to_be_tp_merged)
        tp_results = []
        for list_to_be_tp_merged in lists_to_be_tp_merged:
            self.merge_graph_api_collection(list_to_be_tp_merged)
            tp_merged_result = tp_merger.merge_tp_graphs(list_to_be_tp_merged, tp_merge_mapping)
            self.sort_merged_api_collection(tp_merged_result[0].graph)
            tp_results.extend(tp_merged_result)
        return tp_results
