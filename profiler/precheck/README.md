# Profiler Precheck 用户指南

欢迎使用 Profiler Precheck 工具！本指南将详细介绍该工具的功能、使用方法以及内部实现原理，帮助您快速上手并充分利用其性能分析能力。

## 1. 概述

Profiler Precheck 是一个用于分布式训练任务的性能分析工具。它可以自动采集集群中各节点的硬件与软件环境信息，并基于历史数据和专家知识，对当前训练任务的配置与资源使用情况进行分析，给出优化建议与预警，帮助用户发现并解决潜在的性能瓶颈，提升训练效率。

## 2. 整体架构

Profiler Precheck 采用主从架构，由一个主节点（master节点）和多个从节点（slave节点）组成。

- 主节点（master节点）：负责接收用户的任务请求，将 Precheck 相关代码分发到各从节点，协调各节点的分析过程，并汇总分析结果生成最终报告。需要注意的是，主节点通常是集群训练中rank=0的设备（device）所在的主机（host）节点，也会参与训练。在这里，"host"指的是运行计算任务的物理或虚拟机，"device"通常指具体执行计算的硬件设备（NPU），而"节点"则是指参与计算的单个主机或设备。
- 从节点（slave节点）：负责在本节点上执行用户的训练脚本，同时运行 Profiler 采集各项性能指标，并将结果回传给主节点。

整个预检过程可分为四个阶段：

1. 准备阶段：用户在master节点上提交预检请求，master节点将 Precheck 代码分发到各slave节点。
2. 采集阶段：各个节点（包括master节点）启动训练脚本，同时运行 Profiler 采集性能数据。
3. 汇总阶段：master节点汇总各slave节点上报的性能数据。
4. 分析阶段：主节点对汇总后的性能数据进行分析，生成分析报告。

## 3. 使用方法

### 3.1 环境准备

在启动 Profiler Precheck 进行性能分析之前，请确保您的系统环境已经满足以下要求：

- **分布式训练集群搭建：** 
  - 确认已建立分布式训练集群，所有节点间网络连接正常
  - 各节点间需配置SSH免密登录
  - 确保所有节点的系统时间同步

- **软件环境要求：** 
  - Python 3.8或更高版本（目前仅支持conda下的python环境,且解释器路径需保持一致）
  - torch_npu及其相关依赖包
    ```bash
    # install torch_npu ...
    
    cd <repo_root>/profiler
    pip install -r requirements.txt
    ```
  - tmux（用于程序启动管理）
  - 所有节点应使用相同版本的Python、torch、torch_npu环境

- **代码部署：**
  - 主节点需下载 whl 安装包（`msprof_analyze-xx.xx.xx-py3-none-any.whl `），或者通过以下命令从源码构建whl安装包
    ```bash
    cd <repo_root>/profiler
    python3 setup.py bdist_wheel
    ```
  - 在所有节点上进行安装，将whl包复制到各个集群节点，运行 `pip install  msprof_analyze-xx.xx.xx-py3-none-any.whl` 安装预检工具

- **目录权限：**
  - 确保所有节点上的输出目录具有读写权限
  - SSH密钥文件权限应设置为600
  - profiler.precheck安装目录对当前用户可访问

### 3.2 启动预检

您可通过以下三种方式启动预检：

#### 方式一：命令行启动（在主节点上）

```bash
msprof-analyze precheck start_all \
    --host_ips <节点IP列表> \
    --master_addr <主节点IP> \
    --master_port <主节点端口> \
    --nnodes <节点数量> \
    --nproc_per_node <每节点进程数> \
    --task_name <任务名称> \
    --output_dir <输出目录> \
    --node_prof_save_dir <各节点性能数据目录> \
    --master_prof_gather_dir <主节点汇总性能数据目录> \
    --profiling_cmd <训练脚本命令>
```

参数说明：
- `host_ips`：集群中所有节点的IP地址列表，使用逗号分隔（如："192.168.0.1,192.168.0.2"）
- `master_addr`：主节点IP地址，必须是host_ips中的第一个地址
- `master_port`：主节点通信端口号（1-65535）
- `nnodes`：集群节点总数，必须与host_ips中的IP数量一致
- `nproc_per_node`：每节点上的训练进程数
- `task_name`：预检任务名称（仅允许字母、数字、下划线和连字符）
- `output_dir`：输出根目录，实际结果将保存在`output_dir/task_name`下
- `node_prof_save_dir`：节点性能数据保存目录
- `master_prof_gather_dir`：主节点数据汇总目录
- `profiling_cmd`：训练命令，可选值：
  - `[resnet]`：运行ResNet基准测试
  - 自定义命令：执行用户指定的训练脚本

示例（示例脚本可参考[run_precheck.sh](./examples/scripts/run_precheck.sh), [run_llama2_precheck.sh](./examples/scripts/run_llama2_precheck.sh)）：
```bash
msprof-analyze precheck start_all \
    --host_ips "192.168.0.1,192.168.0.2" \
    --master_addr 192.168.0.1 \
    --master_port 12345 \
    --nnodes 2 \
    --nproc_per_node 8 \
    --output_dir /path/to/output \
    --task_name demo_train_resnet \
    --node_prof_save_dir /path/to/prof_data \
    --master_prof_gather_dir /path/to/gathered_prof_data \
    --profiling_cmd "[resnet]"
```

上述host_ips也可以替换成host_config_file参数来指定详细的节点ssh配置：
```bash
msprof-analyze precheck start_all \
    --host_config_file <配置文件路径> \
    ... # 其他参数与方式一相同
```

配置文件格式（CSV）：
```csv
host_ip,ssh_key_file,user,port
192.168.0.1,/your/ssh/key/file1,username,22
192.168.0.2,/your/ssh/key/file2,username,22
```

注意事项：
1. 确保所有节点使用相同的master_addr和master_port
2. 要求所有节点的python路径和主节点保持一致，所有节点的运行目录将保持一致（所有节点必须存在该目录）
3. 自定义训练脚本中必须使用 torch_npu profiler 并将结果保存到 {node_prof_save_dir} 目录


#### 方式二：手动启动各节点

除了上述自动化启动方式外，您还可以手动在每个节点上启动预检进程：

```bash
msprof-analyze precheck start_node \
    --master_addr <主节点IP> \
    --master_port <主节点端口> \
    --nnodes <节点总数> \
    --nproc_per_node <每节点进程数> \
    --node_rank <当前节点序号> \
    --task_name <任务名称> \
    --output_dir <输出目录> \
    --node_prof_save_dir <节点性能数据目录> \
    --master_prof_gather_dir <主节点汇总目录> \
    --profiling_cmd <训练脚本命令>
```

与start_all相比，start_node命令需要额外指定：
- `node_rank`：当前节点的序号（0 到 nnodes-1）
  - 主节点的node_rank必须为0
  - 从节点的node_rank必须唯一且递增

示例 - 在两个节点上分别执行：

节点1 (主节点):
```bash
msprof-analyze precheck start_node \
    --master_addr 192.168.0.1 \
    --master_port 12345 \
    --nnodes 2 \
    --nproc_per_node 8 \
    --node_rank 0 \
    --output_dir /path/to/output \
    --task_name train_resnet50 \
    --node_prof_save_dir /path/to/prof_data \
    --master_prof_gather_dir /path/to/gathered_prof_data \
    --profiling_cmd "[resenet]"
```

节点2:
```bash
msprof-analyze precheck start_node \
    --master_addr 192.168.0.1 \
    --master_port 12345 \
    --nnodes 2 \
    --nproc_per_node 8 \
    --node_rank 1 \
    --output_dir /path/to/output \
    --task_name train_resnet50 \
    --node_prof_save_dir /path/to/prof_data \
    --master_prof_gather_dir /path/to/gathered_prof_data \
    --profiling_cmd "[resenet]"
```
注意事项：
1. 确保所有节点使用相同的master_addr和master_port
2. 要求所有节点的python路径和主节点保持一致，所有节点的运行目录将保持一致（所有节点必须存在该目录）
3. 所有节点的参数配置必须一致（除了node_rank）
4. 自定义训练脚本中必须使用 torch_npu profiler 并将结果保存到 {node_prof_save_dir} 目录


#### 方式三 通过docker容器启动（镜像暂未对外发布）
```bash
# 1. download precheck example images and data
# 1.1. docker image file (train_llama_v1.0.tar) with installed package for ModelLink llama2 precheck
# 1.2 ModelLink llama2 code and data (ModelLink.tar, ModelLinkData.tar).

#   or you can build your own images for running precheck on your model

# load image to docker
docker load -i train_llama_v1.0.tar
# untar ModelLink.tar, ModelLinkData.tart
untar -xvf ModelLink.tar
untar -xvf ModelLinkData.tar

# create docker container
docker run --name train_llama_v1.0 -it -d --net=host --shm-size=500g \
  -w /home \
  --privileged=True \
  --device=/dev/davinci_manager \
  --device=/dev/hisi_hdc \
  --device=/dev/devmm_svm \
  --entrypoint=bash \
  -v /usr/local/Ascend/driver:/usr/local/Ascend/driver \
  -v /usr/local/dcimi:/usr/local/dcmi \
  -v /usr/local/bin/npu-smi:/usr/local/bin/npu-smi \
  -v /usr/local/sbin:/usr/local/sbin \
  -v /path/of/ModelLink:/root/ModelLink \
  -v /path/of/ModelLinkData:/root/ModelLinkData \
  train_llama:v1.0

# run precheck 
docker exec -it train_llama_v1.0 bash -ic "cd /root/ModelLink && MASTER_ADDR=127.0.0.1 MASTER_PORT=29500 NNODES=1 NODE_RANK=0 NPUS_PER_NODE=2 run_node_precheck.sh"
```

### 3.3 查看结果

分析完成后，在`master_prof_gather_dir`目录下可找到：

- `prof_unzipped/`：原始性能数据
  - 包含各节点采集的详细性能指标
  - 按节点和时间戳组织的数据结构
- `mstt_advisor_xxx.html`：分析报告
  - 性能指标可视化展示
  - 性能瓶颈分析
  - 优化建议

## 4. 实现原理

下面我们将详细介绍 Profiler Precheck 各个模块的实现原理。

### 4.1 启动流程

当用户在主节点上运行 `profiler.precheck` 模块时，会执行以下启动流程：

1. **命令行解析与参数校验**
   - 通过 `precheck_cli.py` 解析用户输入的命令行参数
   - `PrecheckArgsManager` 对参数进行全面的合法性校验，包括:
     - IP地址格式检查
     - 端口号范围验证
     - 文件路径权限检查
     - 节点数量与host_ips一致性检查
     - 命令注入防护等

2. **节点启动**
   - 主节点通过SSH在各节点上启动tmux会话
   - 在tmux中执行`msprof-analyze precheck start_node ...`
   - 每个节点上的runner进程负责:
     - 训练任务管理
     - 性能数据采集
     - 数据传输等

3. **数据采集与汇总**
   - 各节点完成性能数据采集后，将结果保存到本地的`node_prof_save_dir`
   - CollectorRunner负责将数据压缩打包并传输到主节点
   - 主节点的AdvisorRunner解压并整理所有节点的数据

4. **分析与报告生成**
   - 主节点对汇总的性能数据进行分析
   - 生成可视化报告和优化建议

### 4.2 核心模块说明

#### 4.2.1 参数管理(Args Manager)

参数管理模块(`args_manager.py`)包含两个主要类:

- **PrecheckArgsManager**: 负责主节点参数管理
  - 验证host_ips或host_config_file的合法性
  - 确保节点数量与IP列表匹配
  - 处理SSH配置等

- **PrecheckRunnerArgsManager**: 负责各节点的参数管理
  - 验证node_rank的合法性
  - 管理性能数据采集相关的路径配置
  - 处理训练命令等

#### 4.2.2 数据采集与传输(Runners)

Runner模块包含两个核心组件:

- **CollectorRunner**: 负责数据采集和传输
  - 将节点上的性能数据打包压缩
  - 通过集合通信网络传输到主节点
  - 处理传输过程中的异常

- **AdvisorRunner**: 负责数据分析
  - 解压并整理各节点的性能数据
  - 调用分析器生成报告, 针对集群快慢链路等问题提供优化建议

## 5. 总结

Profiler Precheck 提供了一套完整的分布式训练性能分析解决方案，能够自动化地采集训练过程中的各项性能指标，并基于专家知识库给出优化建议，大大降低了分析性能瓶颈的门槛，为最终优化训练效率提供了重要支撑。

通过本指南，相信您已经对 Profiler Precheck 的功能、用法和实现原理有了深入的了解。如果在实际使用中遇到任何问题，欢迎随时联系我们，我们将竭诚为您提供支持和帮助！
