/* Copyright (c) 2025, Huawei Technologies.
 * All rights reserved.
 *
 * Licensed under the Apache License, Version 2.0  (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

import { isEmpty } from 'lodash';
import { fetchPbTxt } from '../../../tf_graph_common/parser';
import { Notification } from '@vaadin/notification';
const useMatched = () => {
    const requestMatchNodes = async (npuNodeName: string, beachNodeName: string, metaData: any) => {
        const params = new URLSearchParams();
        params.set('npuNodeName', JSON.stringify(npuNodeName));
        params.set('beachNodeName', JSON.stringify(beachNodeName));
        params.set('metaData', JSON.stringify(metaData));
        // 接口请求
        const precisionPath = 'addMatchNodes?' + String(params);
        const precisionStr = await fetchPbTxt(precisionPath); // 获取异步的 ArrayBuffer
        const decoder = new TextDecoder();
        const decodedStr = decoder.decode(precisionStr); // 解码 ArrayBuffer 到字符串
        // 接口返回
        const mactchResult = JSON.parse(decodedStr.replace(/"None"/g, '{}'));
        return mactchResult;
    };

    const matchNodes = (npuNodeName: string, beachNodeName: string, selection: any) => {
        if (isEmpty(npuNodeName) || isEmpty(beachNodeName)) {
            Notification.show('错误：调试侧节点或标杆节点为空', {
                position: 'middle',
                duration: 2000,
                theme: 'error',
            });
            return;
        }
        const metaData = {
            run: selection.run,
            tag: selection.tag,
        }
        requestMatchNodes(npuNodeName, beachNodeName, metaData);
    }



    return {
        matchNodes,
    };
};

export default useMatched;

export type useMatchedType = ReturnType<typeof useMatched>;