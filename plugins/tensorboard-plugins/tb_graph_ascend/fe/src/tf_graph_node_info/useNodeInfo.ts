import { isEmpty, cloneDeep } from 'lodash';
import { MactchResult } from '../types/service';
import useNodeInfoDomain from './domain/useNodeInfoDomain';
import * as tf_graph_node_common from '../tf_graph_common/node';
import { MatchNodeInfo } from './type';

const useNodeInfo = () => {
  const useNodeInfoService = useNodeInfoDomain();
  const nodeInfoCache = new Map<string, MatchNodeInfo>();
  /**
   * 获取节点信息
   * @param node_name
   * @param graph_name
   * @param run_name
   * @returns
   */
  const getNodeInfo = async (
    nodeInfo: { nodeName: string; nodeType: string },
    metaData: any,
  ): Promise<MatchNodeInfo> => {
    if (nodeInfoCache.has(nodeInfo.nodeName)) {
      //缓存中存在
      return nodeInfoCache.get(nodeInfo.nodeName) as MatchNodeInfo;
    }
    const mactchResult = await useNodeInfoService.getMatchNodeInfo(nodeInfo, metaData);
    mactchResult.data = convertNodeInfo(mactchResult.data); //提取有效数据，统一命名
    nodeInfoCache.set(nodeInfo.nodeName, mactchResult); //缓存
    return mactchResult;
  };

  const convertNodeInfo = (nodeInfo: any): MatchNodeInfo['data'] => {
    if (isEmpty(nodeInfo)) {
      return {};
    }
    return {
      name: nodeInfo.id,
      inputData: nodeInfo.input_data,
      outputData: nodeInfo.output_data,
      stackData: nodeInfo.stack_data,
      suggestions: nodeInfo.suggestions,
    };
  };

  /**
   * 将匹配结果数组转换为对象
   * @param resArray 
   * @example
   * [request.args.get("NPU"),
   *  max_precision_index,
   * [
   *  [
          ['npu_key', npu_key],
          ['Max diff', NPU_max - Bench_max],
          ['Min diff', NPU_min - Bench_min],
          ['Mean diff', NPU_mean - Bench_mean],
          ['L2norm diff', NPU_norm - Bench_norm],
          ['MaxRelativeErr', max_relative_err],
          ['MinRelativeErr', min_relative_err],
          ['MeanRelativeErr', mean_relative_err],
          ['NormRelativeErr', norm_relative_err]
      ]
        .....
      ],
   *   output(同上)]
   * @returns
   * {
   *  NPU_node_name: string,
   *  max_precision_error: number,
   *  input: {inputargs:{
   *    Max diff: number,
   *    Min diff: number,
   *    Mean diff: number,
   * },{}}
   * output: [{
   *    Max diff: number,
   *    Min diff: number,
   *    Mean diff: number,
   * }]
   */
  const converMatchArrayToObject = (resArray: Array<any>): Array<MactchResult['result']> => {
    if (resArray.length == 0) return [];
    //内部函数，将二维数组转换为对象
    const _covertIo = (arrayData: Array<any>) => {
      if (isEmpty(arrayData)) return undefined;
      const inputItems = {};
      arrayData.forEach((inputArray: any) => {
        const inputKey = inputArray[0];
        const inputValue = {};
        inputArray.slice(1).map((item: any) => {
          inputValue[item[0]] = item[1];
        });
        inputItems[inputKey] = inputValue;
      });
      return inputItems;
    };

    //将数组转换为对象
    const matchedeDataset = resArray.map((item) => {
      return {
        NPU_node_name: item?.[0],
        max_precision_error: item?.[1],
        input: _covertIo(item?.[2]),
        output: _covertIo(item?.[3]),
      };
    });

    return matchedeDataset as Array<MactchResult['result']>;
  };

  /**
   * 获取匹配的输入输出数据
   * @param npuNode NPU节点信息
   * @param beachNode 匹配的节点信息
   * @param name 'inputData' | 'outputData'
   * @returns { matchedDataset: Array<{}>, unMatchedNpuDataset: Array<{}>, unMatchedBeachDataset: Array<{}> }
   */
  const getIoDataSet = (
    npuNode: any,
    beachNode: any,
    type: 'inputData' | 'outputData',
  ): { matchedDataset: Array<{}>; unMatchedNpuDataset: Array<{}>; unMatchedBeachDataset: Array<{}> } => {
    if (isEmpty(npuNode?.[type])) {
      return {
        matchedDataset: [],
        unMatchedNpuDataset: [],
        unMatchedBeachDataset: [],
      };
    }
    console.log('npuNode', npuNode);
    console.log('beachNode', beachNode);

    const npuNodeName = npuNode?.name.replace(/^(N___|B___)/, '');
    const beachNodeName = beachNode?.name?.replace(/^(N___|B___)/, '');
    const npuData = cloneDeep(npuNode?.[type]); // 获取当前节点的输入数据
    const beachData = cloneDeep(beachNode?.[type]); // 获取匹配节点的输入数据
    const matchStorage = converMatchArrayToObject(tf_graph_node_common.getMatched()); // 将匹配数组转换为对象
    const matchItem: MactchResult['result'] = matchStorage.find(
      (matchedItem) => matchedItem?.NPU_node_name === npuNode.name,
    ); // 获取两个节点数据的不同
    const matchedDataset: Array<{}> = []; // 初始化输入数据集
    Object.keys(npuData).forEach((npuName) => {
      if (!isEmpty(beachData?.[npuName])) {
        const npuInputDataRow = {
          name: '[Y]' + npuName.replace(`${npuNodeName}.`, ''),
          ...npuData[npuName],
          ...matchItem?.input?.[npuName],
        };
        delete npuData?.[npuName];
        matchedDataset.push(npuInputDataRow);
        const beachInputDataRow = {
          name: '[Y]' + npuName?.replace(`${beachNodeName}.`, ''),
          isBeach: true,
          ...beachData?.[npuName],
        };
        delete beachData?.[npuName];
        matchedDataset.push(beachInputDataRow);
      }
    });
    const unMatchedNpuDataset: Array<{}> = [];
    if (!isEmpty(npuData)) {
      Object.keys(npuData).forEach((npuName) => {
        const beachInputDataRow = {
          name: '[X]' + npuName?.replace(`${npuNodeName}.`, ''),
          ...npuData?.[npuName],
        };
        unMatchedNpuDataset.push(beachInputDataRow);
      });
    }
    const unMatchedBeachDataset: Array<{}> = [];
    if (!isEmpty(beachData)) {
      Object.keys(beachData).forEach((beachName) => {
        const beachInputDataRow = {
          name: '[X]' + beachName?.replace(`${beachNodeName}.`, ''),
          isBeach: true,
          ...beachData?.[beachName],
        };
        unMatchedBeachDataset.push(beachInputDataRow);
      });
    }
    return { matchedDataset, unMatchedNpuDataset, unMatchedBeachDataset };
  };

  /**
   *
   * 获取输入参数数据集
   * @param npuNode NPU节点
   * @param beachNode 匹配节点
   * @returns
   */
  const getInputDataSet = (
    npuNode: any,
    beachNode: any,
  ): { matchedInputDataset: Array<{}>; unMatchedInputDataset: Array<{}> } => {
    if (isEmpty(npuNode?.inputData)) {
      return { matchedInputDataset: [], unMatchedInputDataset: [] };
    }
    console.log('npuNode', npuNode);
    console.log('beachNode', beachNode);

    const nodeName = npuNode?.name?.replace(/^(N___|B___)/, '');
    const beachNodeName = beachNode?.name?.replace(/^(N___|B___)/, '');
    const npuInputData = npuNode.inputData; // 获取当前节点的输入数据
    const beachInputData = cloneDeep(beachNode?.inputData); // 获取匹配节点的输入数据
    const matchStorage = converMatchArrayToObject(tf_graph_node_common.getMatched()); // 将匹配数组转换为对象
    const matchItem: MactchResult['result'] = matchStorage.find(
      (matchedItem) => matchedItem?.NPU_node_name === npuNode.name,
    ); // 获取两个节点数据的不同
    const matchedInputDataset: Array<{}> = []; // 初始化输入数据集
    Object.keys(npuInputData).forEach((inputName) => {
      const npuInputDataRow = {
        name: inputName.replace(`${nodeName}.`, ''),
        ...npuInputData[inputName],
        ...matchItem?.input?.[inputName],
      };
      matchedInputDataset.push(npuInputDataRow);
      if (!isEmpty(beachInputData?.[inputName])) {
        const beachInputDataRow = {
          name: '**' + inputName?.replace(`${beachNodeName}.`, ''),
          isBeach: true,
          ...beachInputData?.[inputName],
        };
        delete beachInputData?.[inputName];
        matchedInputDataset.push(beachInputDataRow);
      }
    });
    const unMatchedInputDataset: Array<{}> = [];
    if (!isEmpty(beachInputData)) {
      Object.keys(beachInputData).forEach((inputName) => {
        const beachInputDataRow = {
          name: '**' + inputName?.replace(`${beachNodeName}.`, ''),
          isBeach: true,
          ...beachInputData?.[inputName],
        };
        unMatchedInputDataset.push(beachInputDataRow);
      });
    }
    console.log('matchedInputDataset', matchedInputDataset);
    console.log('unMatchedInputDataset', unMatchedInputDataset);
    return { matchedInputDataset, unMatchedInputDataset };
  };
  /**
   * 获取输出参数数据集
   * @param npuNode NPU节点
   * @param beachNode 匹配节点
   * @returns
   */
  const getOutputDataSet = (npuNode: any, beachNode: any): Array<{}> => {
    if (isEmpty(npuNode?.outputData)) {
      return [];
    }
    console.log('npuNode', npuNode);
    console.log('beachNode', beachNode);
    const outputDataset: Array<{}> = []; // 初始化输入数据集
    const nodeName = npuNode?.name?.replace(/^(N___|B___)/, '');
    const beachNodeName = beachNode?.name?.replace(/^(N___|B___)/, '');
    const npuInputData = npuNode.outputData; // 获取当前节点的输入数据
    const beachInputData = cloneDeep(beachNode?.outputData); // 获取匹配节点的输入数据
    const matchStorage = converMatchArrayToObject(tf_graph_node_common.getMatched()); // 将匹配数组转换为对象
    const matchItem: MactchResult['result'] = matchStorage.find(
      (matchedItem) => matchedItem?.NPU_node_name === npuNode.name,
    ); // 获取两个节点数据的不同

    Object.keys(npuInputData).forEach((name) => {
      const npuInputDataRow = {
        name: name.replace(`${nodeName}.`, ''),
        ...npuInputData[name],
        ...matchItem?.input?.[name],
      };
      outputDataset.push(npuInputDataRow);
      if (!isEmpty(beachInputData?.[name])) {
        const beachInputDataRow = {
          name: '**' + name?.replace(`${beachNodeName}.`, ''),
          isBeach: true,
          ...beachInputData?.[name],
        };
        outputDataset.push(beachInputDataRow);
      }
    });
    return outputDataset;
  };

  const getStackInfo = (npuNode: any, beachNode: any): {} => {
    if (isEmpty(npuNode?.stackData)) {
      return {};
    }
    const stackInfo: {} = {}; // 初始化输入数据集
    const nodeName = npuNode?.name?.replace(/^(N___|B___)/, '');
    const beachNodeName = beachNode?.name?.replace(/^(N___|B___)/, '');
    const npustackInfo = npuNode.stackData; // 获取当前节点的输入数据
    const beachstackInfo = beachNode?.stackData; // 获取匹配节点的输入数据
    stackInfo['title'] = 'stackInfo';
    stackInfo[nodeName] = JSON.parse(npustackInfo.replace(/'/g, '"')).join('\n');
    if (!isEmpty(beachstackInfo)) stackInfo[`**${beachNodeName}`] = JSON.parse(beachstackInfo.replace(/'/g, '"'));
    return stackInfo;
  };

  const getSuggestion = (npuNode: any, beachNode: any): {} => {
    if (isEmpty(npuNode?.suggestions)) {
      return {};
    }
    const suggestion: {} = {}; // 初始化输入数据集
    const nodeName = npuNode?.name?.replace(/^(N___|B___)/, '');
    const beachNodeName = beachNode?.name?.replace(/^(N___|B___)/, '');
    const npusuggestion = npuNode.suggestions; // 获取当前节点的输入数据
    const beachsuggestion = beachNode?.suggestions; // 获取匹配节点的输入数据
    suggestion['title'] = 'suggestions';
    suggestion[nodeName] = converObjectToString(npusuggestion);
    if (!isEmpty(beachsuggestion)) suggestion[`**${beachNodeName}`] = converObjectToString(beachsuggestion);
    return suggestion;
  };

  const converObjectToString = (obj: any) => {
    return Object.entries(obj)
      .map(([key, value]) => `${key}: ${value}`)
      .join('\n');
  };

  return {
    getNodeInfo,
    getIoDataSet,
    getStackInfo,
    getSuggestion,
    getInputDataSet,
    getOutputDataSet,
    converMatchArrayToObject,
  };
};

export default useNodeInfo;

export type useNodeInfoType = ReturnType<typeof useNodeInfo>;
