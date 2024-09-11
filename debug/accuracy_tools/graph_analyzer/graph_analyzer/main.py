import os
import re
import sys
import argparse
from typing import List
from graph_analyzer.graph_parser import Parser
from graph_analyzer.bind import bind_code_info_for_data, write_to_csv



def main():
    parser = argparse.ArgumentParser(description="IR Parser")
    parser.add_argument('--ir', type=str, required=True, help="Path to the graph file")
    parser.add_argument('--data', type=str, required=False, default=None, help="Path to data dir")
    parser.add_argument('--node-list', type=List, required=False, default=None, help="Error node list")
    parser.add_argument('--output', type=str, required=False, default="./", help="Path to output dir")
    args = parser.parse_args()

    ir_file_path = args.ir
    with open(ir_file_path, 'r') as f:
        input_text = f.read()

    parser = Parser()
    parser.parse(input_text)

    nodes = parser.get_nodes()
    if args.data:
        bind_result = bind_code_info_for_data(args.data, nodes)
        write_to_csv(bind_result, args.output)
    func_graph_output = []
    node_output = []

    func_graph_output.append("Graph Info:")
    for node_name, info in nodes.items():
        if info.is_subgraph:
            node_list = [ii.name for ii in info.nodes.values()]
            func_graph_output.append(f"Subgraph: {info.name}\nAttributes: {info.attrs}\nSubNodes: {node_list}")
        else:
            code_info = '\n'.join(info.code_info)
            node_output.append(f"Variable: {info.name}\nOperator: {info.operator_name}\nInputs: {info.predecessors}\nScope: {info.scope}\nCode Info: {code_info}\n")

    total_nodes, total_cnodes = parser.count_nodes()
    func_graph_output.append(f"\nNode counting information:")
    func_graph_output.append(f"Total number of nodes: {total_nodes}")
    func_graph_output.append(f"Total number of cnodes: {total_cnodes}")

    output = "\n".join(func_graph_output + node_output)
    print(output)
    
    # while(True):
    #     cmd = input("please write your command: ")
    #     if cmd == "stop":
    #         break

if __name__ == "__main__":
    main()
