# precheck

#### 介绍
precheck2.0是一个一键性能预检工具，能够一键启动集群的预检过程（profiling采集、结果汇聚、分析报告生成），能快速分析集群计算与通信性能是否达到标杆值。
运行完成后能够在命令行窗口与文件夹中生成对应的预检报告。

#### 软件架构
- collect——collector 主要数据汇聚模块，负责把多机采集的profiling数据汇聚到master节点
- taskmanager——taskmanager 数据分析模块，能根据采集数据自动生成预检报告，
- runner——\_\_main\_\_ 节点启动入口，负责启动调度各个节点的数据采集、数据汇聚、数据分析过程
- runner——profiler 主要数据采集模块，负责启动集群主机的动态（静态）采集过程，并把结果保存到磁盘
- \_\_main\_\_ 预检工具的命令行入口，负责接受用户输入，拉起集群各个节点的预检过程

#### 安装教程
1. 确保本机已经安装了昇腾NPU卡驱动包与对应的CANN包。
2. 克隆代码仓库（请替换`<repository-url>`为实际的仓库URL）:`git clone <repository-url>`
3. 新建conda环境，选择python版本为python=3.8:`conda create -n ms_pre_check python=3.8; conda activate ms_pre_check`
4. 进入本仓主文件夹中（`cd mstt`），运行:`pip install -v --editable .`
5. 确认本机已安装`torch-npu>=2.4.0`

#### 使用说明
##### 单机调用示例
```shell
conda activate ms_pre_check
python -m profiler.precheck --task_name "one_node_example" --output_dir "./output" \
    --master_addr "127.0.0.1" --master_port 29500 --nnodes 1 --nproc_per_node 2
```

##### 命令行调用格式
```shell
python -m profiler.precheck <--arg_name> <value>
```

##### 参数说明
- `--hostfile`: 训练时需要的集群各个节点的信息（ip, port, user, ssh_key）文件路径（暂未支持）。
- `--python_path`: 使用的 Python 解释器路径，默认为当前的 Python 解释器路径（`sys.executable`）。
- `--master_addr`: 主节点的IP地址，默认为 `127.0.0.1`。
- `--master_port`: 主节点的端口号，默认为 `29500`。
- `--nnodes`: 总节点数，默认为 `1`。
- `--nproc_per_node`: 每个节点上的进程数，默认为 `2`。
- `--node_rank`: 当前节点的编号，默认为0。
- `--node_prof_save_dir`: 节点性能保存目录，默认为空路径。
- `--master_prof_gather_dir`: 主节点性能收集目录，默认为空路径。
- `--output_dir`: 输出目录，默认为 `./output`。
- `--task_name`: 当前任务的名称，用来组织输出目录，默认为 `default`。
若不为空，则输出目录为 `./output/{task_name}`
- `--static`: 是否使用静态profiling采集（默认为 `False`）。