import os
import logging
import pandas as pd
from typing import Dict, List
from pathlib import Path
from graph_analyzer.graph import GraphNode


def bind_code_info_for_data(input_dir: str, nodes: Dict[str, GraphNode]) -> Dict[str, str]:
    # 待重构后优化性能
    match_dict = {}
    for node in nodes.values():
        # 屏蔽子图节点
        if node.is_subgraph:
            continue
        # 获取规范化后的scope name
        scope_name = node.scope.replace("/", "_")
        code_info = '\n'.join(node.code_info)
        match_dict[scope_name] = code_info
    npy_files = find_npy_files(input_dir)

    bind_result = {}
    if not npy_files:
        statistic_files = find_statistic_files(input_dir)
        bind_for_statistic(statistic_files, match_dict)
        return bind_result

    for npy_file in npy_files:
        directory, file_name = os.path.split(npy_file)  # 拆分路径
        name_without_ext = os.path.splitext(file_name)[0]  # 提取文件名（去掉扩展名）
        if name_without_ext.isdigit():
            # 3. 读取find.csv文件
            csv_file_path = os.path.join(directory, 'mapping.csv')
            df = pd.read_csv(csv_file_path)
    
            # 4. 查找是否有与xxx.npy匹配的条目
            matching_row = df[df[0] == file_name]  # 假设A列存储文件名
            if not matching_row.empty:
                corresponding_name = matching_row[1].values[0]
                print(f"The corresponding name in column B is: {corresponding_name}")
            else:
                corresponding_name = None
                print(f"No entry found for {file_name} in find.csv.")
            name_without_ext = os.path.splitext(corresponding_name)[0]
        npy_path = os.path.realpath(npy_file)
        node_scope = name_without_ext.split(".")[1]
        bind_code = match_dict.get(node_scope, None)
        bind_result[npy_path] = bind_code
    return bind_result


def find_npy_files(directory):
    npy_files = list(Path(directory).rglob('*.npy'))
    return npy_files


def write_to_csv(param: Dict, output_dir: str):
    # 打开CSV文件以写入模式
    os.makedirs(output_dir, exist_ok=True)
    file_name = os.path.join(output_dir, "mapping.csv")
    df = pd.DataFrame(list(param.items()), columns=['File Path', 'Code Stacks'])
    df.to_csv(file_name, index=False)

def find_statistic_files(directory):
    statistic_files = list(Path(directory).rglob('statistic.csv'))
    return statistic_files


def bind_for_statistic(statistic_files: List[str], match_dict: Dict):
    for statistic_file in statistic_files:
        df = pd.read_csv(statistic_file)
        df['Code Info'] = df['Op Name'].map(match_dict)
        logging.info(f"Processing {statistic_file} completed, code stack saved in {statistic_file}")
        df.to_csv(statistic_file, index=False)