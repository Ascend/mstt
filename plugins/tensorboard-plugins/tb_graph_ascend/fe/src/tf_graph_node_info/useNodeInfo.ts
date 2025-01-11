import { isEmpty } from "lodash";
import { MactchResult } from "../types/service";

const useNodeInfo = () => {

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
  const converMatchArrayToObject = (resArray: Array<any>): MactchResult['result'] => {
    if (resArray.length == 0) return undefined;
    const matchObject = {};
    const covertIo = (arrayData: Array<any>) => {
      if (isEmpty(arrayData)) return undefined;
      const result = {};
      arrayData.forEach((inputArray: any) => {
        const inputKey = inputArray[0];
        const inputobject = {};
        inputArray.slice(1).forEach((inputValue: any) => {
          inputobject[inputValue[0]] = inputValue[1];
        })
        result[inputKey] = inputobject;
      })
      return result;
    }
    matchObject['NPU_node_name'] = resArray?.[0];;
    matchObject['max_precision_error'] = resArray?.[1];
    matchObject['input'] = covertIo(resArray?.[2]);
    matchObject['output'] = covertIo(resArray?.[3]);
    return matchObject as MactchResult['result'];
  }
  return {
    converMatchArrayToObject
  }
}
export default useNodeInfo

export type useNodeInfoType = ReturnType<typeof useNodeInfo>;