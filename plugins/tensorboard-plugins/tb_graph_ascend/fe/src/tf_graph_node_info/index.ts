
import '@vaadin/tabs';
import '@vaadin/tabsheet';
import { isEmpty, cloneDeep } from 'lodash';
import { PolymerElement, html } from '@polymer/polymer';
import { observe, customElement, property } from '@polymer/decorators';

import useNodeInfo from './useNodeInfo';
import './components/tf_vaadin_table/index';
import * as tf_graph_hierarchy from '../tf_graph_common/hierarchy';
import * as tf_graph_node_common from '../tf_graph_common/node';

import type { useNodeInfoType } from './useNodeInfo';
import type { MactchResult } from "../types/service";
@customElement('tf-graph-vaadin-tab')
class TfGraphNodeInfo extends PolymerElement {


  static get template() {
    return html`
    <style>
      .vaadin-tab-content{
        height: 260px;
  
      }
      .tab-content-wrapper{
        height: 100%;
        display: flex;
        justify-content: space-between;
      }
      .io-vaadin-table {
        width: 100%;
        height: 100%;
      }
      .vaadin-tab{
        font-size: 14px;
      }
      .table-wrapper{
        height: 100%;
        width: 100%;
      }
      .vertical-line{
        width:2px;
        height:100%;
        background-color: #e0e0e0;
      }

    </style>
    <vaadin-tabsheet>
      <vaadin-tabs slot="tabs">
        <vaadin-tab id="io-tab" class='vaadin-tab' >I/O</vaadin-tab>
        <vaadin-tab id="stack-info-tab" class='vaadin-tab'>StackInfo</vaadin-tab>
      </vaadin-tabs>
    
      <div tab="io-tab" class='vaadin-tab-content'>
          <div class='table-wrapper'>
            <tf-vaadin-table 
              id='main-table' 
              class='io-vaadin-table' 
              input-dataset="[[inputDataset]]"
              handle-cell-click="[[handleGridCellClick]]"
            >
            <tf-vaadin-table/>
          </div>
      </div>
      <div tab="stack-info-tab" class='vaadin-tab-content'>This is the Payment tab content</div>
    </vaadin-tabsheet>
  `;
  }

  @property({
    type: Object,
    computed: '_getNode(selectedNode)',
  })
  _node: any;

  @property({
    type: Object,
    computed: '_getMatchedNodeLink(selectedNode)',
  })
  _matchedNode: any;

  @property({ type: Object })
  selectedNode: any;

  @property({ type: Object })
  graphHierarchy?: tf_graph_hierarchy.Hierarchy;

  @property({ type: Array })
  inputDataset: any[] = [];

  useNodeInfo: useNodeInfoType = useNodeInfo();

  override ready() {
    super.ready();
  }

  @observe('_node')
  _updateInputsData() {
    if (!this._node?.inputData) { this.set('inputDataset', []); return; }
    const isNeedSlice = this._node.name.startsWith('N___') || this._node.name.startsWith('B___');
    const nodeName = isNeedSlice ? this._node.name.slice(4) : this._node.name;
    const npuInputData = this._node.inputData;    // 获取当前节点的输入数据
    const beachInputData = this._matchedNode?.inputData;    // 获取匹配节点的输入数据
    const matchStorage = this.useNodeInfo.converMatchArrayToObject(tf_graph_node_common.getMatched()); // 将匹配数组转换为对象
    const matchItem: MactchResult['result'] = matchStorage.find((matchedItem) =>
      matchedItem?.NPU_node_name === this._node.name);    // 获取两个节点数据的不同
    const inputDataset: Array<{}> = []; // 初始化输入数据集
    Object.keys(npuInputData).forEach((inputName) => {
      const npuInputDataRow = {
        name: inputName.replace(`${nodeName}.`, ''),
        ...npuInputData[inputName],
        ...matchItem?.input?.[inputName]
      }
      inputDataset.push(npuInputDataRow)
      const beachInputDataRow = {
        name: inputName.replace(`${nodeName}.`, ''),
        ...beachInputData?.[inputName],
      }
      inputDataset.push(beachInputDataRow)
    })
    this.set('inputDataset', inputDataset);
  }



  _getNode(selectedNode) {
    return this.graphHierarchy?.node(selectedNode);
  }
  _getMatchedNodeLink(selectedNode) {
    console.log('selectedNode', selectedNode);
    //@ts-ignore 
    const matchedNodes: Array<string> = this.graphHierarchy?.node(selectedNode)?.matchedNodeLink;
    if (isEmpty(matchedNodes)) return null;
    const matchNodeName = matchedNodes[matchedNodes.length - 1]; // 取出最后一个匹配节点
    console.log('matchNodeName', matchNodeName);
    const matchNode = matchNodeName ? this.graphHierarchy?.node(matchNodeName) : null;
    console.log('matchNode', matchNode)
    return matchNode; // 返回匹配节点
  }


  // 点击单元格高亮
  handleGridCellClick(e: MouseEvent, syncGrid: HTMLElement) {
    const target = e.composedPath()[0] as HTMLElement; // 获取点击的目标元素
    const slotValue = target.getAttribute('slot');  // 提取 slot 属性
    if (!slotValue || !slotValue.startsWith('vaadin-grid-cell-content-')) return;
    const cellIndex = parseInt(slotValue.split('-').pop() || '0', 10);
    if (cellIndex <= 8) return; // 前8个元素是表头不可选中，所以跳过
    const highlightedCells = this.shadowRoot?.querySelectorAll('.highlight-cell');
    highlightedCells?.forEach((cell) => cell.classList.remove('highlight-cell'));// 清除所有高亮样式
    target.classList.add('highlight-cell');  // 添加高亮样式到当前单元格
  }

}


