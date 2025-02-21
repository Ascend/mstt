from msprobe.pytorch.nan_analyse.analyze_dump_graph import GraphBuilder, GraphTraversal
from msprobe.pytorch.nan_analyse.pre_process_dump_data import process_on_all_ranks


class HeapDumpAnalyzer:
    def __init__(self, dump_file_path):
        """初始化分析器
        Args:
            dump_file_path (str): 堆转储文件的路径
        """
        self.dump_file_path = dump_file_path
        self.processed_data = None
        self.analysis_results = None
        self.graph = None
        self.visited_levels = None

    def pre_process(self):
        """预处理dump文件
        Returns:
            处理后的数据结构
        """
        self.processed_data = process_on_all_ranks(self.dump_file_path)
        self.graph = GraphBuilder.build_graph(self.processed_data)

    def analyze_graph(self):
        """分析预处理后的数据
        Returns:
            分析结果
        """
        assert self.processed_data is not None
        assert self.graph is not None
        self.visited_levels = GraphTraversal.bfs_by_level(self.graph)

    def post_process(self):
        """获取分析结果"""
        self.analysis_results = GraphTraversal.sort_levels(self.visited_levels)
        return self.analysis_results

    def apply(self):
        """执行完整的分析流程"""
        self.pre_process()

        self.analyze_graph()

        self.post_process()
        return self.analysis_results


if __name__ == "__main__":
    analyzer = HeapDumpAnalyzer("test_data/send_recv")
    results = analyzer.apply()
    GraphTraversal.print_levels_info(results)
