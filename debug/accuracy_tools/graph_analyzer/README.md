# Graph Analyzer

#### 介绍
图分析精度工具

#### 软件架构
软件架构说明


#### 安装教程

1. 下载源码 
```
git clone https://gitee.com/tajh/graph_analyzer.git
```
2.  pip安装
```
cd graph_analyzer
pip install .
```

#### 使用说明
- ir图使用推荐：
    - ir图推荐使用`anf_after_graph_build`图
1.  ir图结构分析
使用方式：
```
graph_analyzer --ir /path/to/ir/file --output /path/to/output/directory[非必选]
```
执行后，会自动分析ir文件，将ir文件分析后的结果输出到指定output目录下的struct.json，如果未指定output则默认为当前目录


2.  数码关联
数码关联是指数据和代码调用栈的关联，数据一般意义上指静态图O0,O1,O2下dump下来的数据
目前支持：
- [x] 全量[tensor(npy)]数据格式的数码关联
- [x] 统计值[statisitc]数据格式的数码关联
- [x] 融合算子场景
- [x] 反向算子的正向绑定  
使用方式:
```
graph_analyzer --ir /path/to/ir/file --data /path/to/dump/data/dir --output /path/to/output/directory[非必选]
```
- 如果是全量模式，则会把数据文件路径和代码调用栈的关联关系存到output路径下的mapping.csv中
- 如果是统计值模式，则会把统计值csv中每个条目加上该条目对应的代码栈


#### 参与贡献

1.  Fork 本仓库
2.  新建 Feat_xxx 分支
3.  提交代码
4.  新建 Pull Request


#### 特技

1.  使用 Readme\_XXX.md 来支持不同的语言，例如 Readme\_en.md, Readme\_zh.md
2.  Gitee 官方博客 [blog.gitee.com](https://blog.gitee.com)
3.  你可以 [https://gitee.com/explore](https://gitee.com/explore) 这个地址来了解 Gitee 上的优秀开源项目
4.  [GVP](https://gitee.com/gvp) 全称是 Gitee 最有价值开源项目，是综合评定出的优秀开源项目
5.  Gitee 官方提供的使用手册 [https://gitee.com/help](https://gitee.com/help)
6.  Gitee 封面人物是一档用来展示 Gitee 会员风采的栏目 [https://gitee.com/gitee-stars/](https://gitee.com/gitee-stars/)
