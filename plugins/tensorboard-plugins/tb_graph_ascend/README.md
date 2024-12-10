# tb-graph-ascend

### 介绍

模型分级可视化代码
此工具是基于Tensorboard的模型分级可视化比对插件，可查看模型结构以及模型中节点的精度比对功能

### python 依赖说明

* 相关依赖：
  python >= 3.7 ，tensorboard >= 2.11.2，numpy <= 1.26.3

* 安装方式
  1. pip安装（推荐） \
    * 现本插件已经上传到pypi社区，用户可在python环境下直接通过以下pip指令进行安装：\
    `pip install tb-graph-ascend`
    * 也可在pypi社区上下载离线whl包，传输到无法访问公网的环境上离线安装使用。访问[下载链接](https://pypi.org/project/tb-graph-ascend/#files)选择whl包进行下载，之后便可使用指令安装（此处{version}为whl包实际版本）\
    `pip install tb-graph_ascend_{version}-py3-none-any.whl`

  2. 从源代码安装
     * 从仓库下载源码:

       `git clone https://gitee.com/ascend/mstt.git`

     * 切换到poc分支，进入目录 `/plugins/tensorboard_plugins/tb_graph_ascend` 下.
、、、、、、、、、、、
     * 编译前端代码
       - `python setup.py build_fe` \
     **注意**: build_fe步骤需要安装yarn和Node.js环境
     * 执行安装命令可直接安装:
       - `pip install .`
     * 或： 构建whl包安装
       - `python setup.py build_fe sdist bdist_wheel`

       在 `/tb_plugins/profiling/tb_plugin/dist` 目录下取出whl包，使用以下指令安装（此处{version}为whl包实际版本）
、、、、、、、、、、、、、、、、、

       `pip install tb-graph_ascend_{version}-py3-none-any.whl`

### 解析数据说明

* 准备profiling数据

  需要在读取的目录下放置指定格式的profiling数据。格式为包含3个层级的目录结构：runs层级为最外层目录（我们将一个完整的Profiling数据视为一个runs进行可视化处理），其子目录为worker_span层级（命名格式为{worker}_{span}_ascend_pt，<font color='red'>注：此处span为数字，代表时间戳</font>），下一层级为规定命名的ASCEND_PROFILER_OUTPUT目录，此目录中包含此插件加载展示的数据文件，如trace_view.json、kernel_details.csv、operator_details.csv等。
  目录结构如下：
*  E.g. there are 2 runs: run1, run2 \
            `run1` \
                `--[worker1]_[span1]_ascend_pt` \
                    `----ASCEND_PROFILER_OUTPUT` \
                        `------trace_view.json` \
                        `------kernel_details.csv` \
                `--[worker2]_[span1]_ascend_pt` \
                    `----ASCEND_PROFILER_OUTPUT` \
                        `------trace_view.json` \
                        `------operator_details.csv` \
            `run2` \
                `--[worker1]_[span1]_ascend_pt` \
                    `----ASCEND_PROFILER_OUTPUT` \
                        `------memory_record.csv` \
                        `------operator_memory.csv`

### 启动方式
  
1. 启动TensorBoard

    **可直连的服务器：** 

    `tensorboard --logdir out_path --bind_all --port[可选，端口号]`\
    如果网络浏览器与启动TensorBoard的机器不在同一台机器上，则需要在尾部加上`--bind_all`命令，如：\
    `tensorboard --logdir out_path --bind_all`

    启动后会打印日志 \
    例如：`TensorBoard 2.18.0 at http://ubuntu:6008/ (Press CTRL+C to quit)` \
    http://ubuntu 是机器地址，6008是端口号 

    注意，ubuntu需要替换为真是的服务器地址，例如真实的服务器地址为10.123.456.78 \
    因此，需要在浏览器窗口输入http://10.123.456.78:6008

    **不可直连的服务器：** 

    如果链接打不开(服务器无法直连需要挂vpn才能连接的场景)，可以尝试使用vscode连接服务器，\
    在vscode终端输入: `tensorboard --logdir out_path` \
    按住 CTRL 点击链接即可 

2. 在浏览器上打开tensorboard

    在浏览器中打开URL： `http://localhost:6006`。\
    如果tensorboard启动命令使用`--bind_all` , 主机名不是`localhost`，而是绑定的主机ip，可以在cmd之后打印的日志中查找。

### tb_graph_ascend
#### 页面展示说明

  ① 设置栏
  ② 图例
  ③ 图结构
  ④ 节点信息
  ⑤ 缩略图
![输入图片说明](../../../%E9%A1%B5%E9%9D%A2%E5%B1%95%E7%A4%BA.png.png)
#### 操作方式：

  1. 节点双击打开，单击选中。
  2. 选中的节点边框呈现蓝色，如果其对应节点也在图中，则对应节点为浅蓝色
  3. 键盘WS根据鼠标位置放大缩小，AD左右移动，
  4. 鼠标滚轮上下移动，鼠标可拖动页面
  5. 对比图情况鼠标右键可选中节点并自动展开至对应侧的节点并选中

#### 左侧功能栏
##### 设置

  | 字段 | 含义 |
  |------|------|
  | Fit to screen | 根据浏览器窗口的大小和比例，自动缩放图表，完整显示整个模型结构   |
  | Download PNG  | 以PNG的形式下载当前展开的模型结构                |
  | Run           | 切换储存构图文件的文件夹路径                    |
  | Tag           | 按名称切换构图文件                         |
  | MicroStep     | 切换构图文件的MicroStep （解释什么是，若没有则不会出现） |
  | Step          | 切换构图文件的Step（解释什么是，若没有则不会出现）       |

##### 目录

  1. 目录中的节点名称、层级信息、颜色、是否可以展开与图中的对应节点一致。

  2. 若存在箭头则代表节点可展开，若不存咋则代表其不存在子节点。

  3. 单击目录中的节点时，若可以展开，则图中相应的节点会展开并被选中，若不能则仅选中。

  4. 单击目录中已展开的节点时，目录和图中的结构都会收缩，若图中结构已经收缩，则仅选中。

  5. 如果该节点已经展开，则仅会选中该节点，而不会重复展开。

##### 搜索
  
  | 字段       | 含义                                                                 |
|----------|--------------------------------------------------------------------|
| 节点搜索     | 搜索节点名称，右边有NPU侧和标杆侧(Bench)可以选择                                      |
| 精度筛选     | 勾选想要查看的颜色，可得到筛选后的节点列表，鼠标点击列表中节点名称，图自动展开到指定节点（仅展示叶子节点，展示顺序按dump时间序） |
| 标杆侧未匹配节点 | 展示标杆侧未匹配节点，可通过列表或搜索上/下一个按钮来切换展示的节点                                 |

##### 匹配

  | 字段    | 含义                                                                                           |
|-------|----------------------------------------------------------------------------------------------|
| 未匹配节点 | 会展示NPU侧和标杆侧的未匹配节点，点击列表节点会自动展开至对应层并选中该节点                                                      |
| 匹配节点  | 根据数据模式（md5模式/统计值模式/tensor模式）对未匹配两侧的各一个节点进行匹配，若不能匹配则给出原因，若能匹配成功则该对节点移入已匹配节点中，匹配结果将在原始文件中持久化记录 |
| 已匹配节点 | 展示已匹配成功节点，点击列表节点会自动展开至对应层并选中该节点，并且会在另个列表中自动选中对应的节点                                           |
| 匹配列表  | 会显示已经匹配的两个节点的列表，没有点击事件                                                                       |
| 取消匹配  | 将两个节点的所有属性还原至未匹配之前的状态，匹配列表中也会减去这两个节点                                                         |

#### 图例

##### 节点图例

  | 图例名称                           | 说明                      |
|--------------------------------|-------------------------|
| Module or Operators            | 模块或者计算单元                |
| Unexpanded Module or Operators | 无法展开的模块或者计算单元           |
| Api List                       | 模块间游离的API的集合，只会在首层节点中出现 |

##### 颜色图例:
展示颜色及对应的精度区间，精度误差越大，越可疑，颜色越深
 
### 公网URL说明

[公网URL说明](./docs/公网URL说明.xlsx)
