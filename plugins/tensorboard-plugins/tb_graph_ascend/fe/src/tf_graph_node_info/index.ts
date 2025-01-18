import '@vaadin/tabs';
import '@vaadin/tabsheet';
import { Notification } from '@vaadin/notification';
import { isEmpty } from 'lodash';
import { PolymerElement, html } from '@polymer/polymer';
import { observe, customElement, property } from '@polymer/decorators';

import useNodeInfo from './useNodeInfo';

import './components/tf_vaadin_table/index';
import './components/tf_vaddin_text_table/index';
import './components/tf_resize_height/index';
import * as tf_graph_hierarchy from '../tf_graph_common/hierarchy';

import type { useNodeInfoType } from './useNodeInfo';

@customElement('tf-graph-vaadin-tab')
class TfGraphNodeInfo extends PolymerElement {
  static get template() {
    return html`
    <style>
      :host {
        --selected-color: rgb(241, 241, 241); 
        --matched-color: rgb(255, 198, 46);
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
        display: flex;
        flex-direction: column;
      }
      .vertical-line{
        width:2px;
        height:100%;
        background-color: #e0e0e0;
      }
      .node-info{
        font-family: Roboto, sans-serif;
        display: flex;
        justify-content: flex-start;
        font-weight: 400;
        font-size: 14px;
      }
      .node-info-item{
        margin-right: 20px;
        display: flex;
        align-items: center;
      }
      .legend-selected{
        display: inline-block;
        width: 12px;
        height: 12px;
        background-color: var(--selected-color);
        margin-right: 5px;
      }
      .legend-matched{
        display: inline-block;
        width: 12px;
        height: 12px;
        background-color: var(--matched-color);
        margin-right: 5px;
      }
    </style>
    <vaadin-tabsheet>
      <vaadin-tabs slot="tabs">
        <vaadin-tab id="io-tab" class='vaadin-tab' >比对详情</vaadin-tab>
        <vaadin-tab id="stack-info-tab" class='vaadin-tab'>节点信息</vaadin-tab>
      </vaadin-tabs>
     
      <div tab="io-tab" class='vaadin-tab-content'>
        <tf-resize-height height="{{height}}">   
          <div class='table-wrapper'>
            <div class='node-info'>
              <p class='node-info-item selected-node'>
                <span class='legend-selected'></span>
                选中节点：[[_node.name]]
              </p>
              <template is="dom-if" if="[[_matchedNode.name]]">
                <p class='node-info-item match-node' >
                  <span class='legend-matched'></span>
                  匹配节点：[[_matchedNode.name]]
                </p>
                <p class='node-info-item'>匹配数据：[Y]</p>
                <p class='node-info-item'>未匹配数据：[X]</p>
              </template>
            </div>
              <tf-vaadin-table 
                id='main-table' 
                class='io-vaadin-table' 
                io-dataset="[[ioDataset]]"
                handle-cell-click="[[handleGridCellClick]]"
              >
              <tf-vaadin-table/>
          </div>
        </tf-resize-height>
      </div>
    
      <div tab="stack-info-tab" class='vaadin-tab-content'>
        <tf-resize-height height="{{height}}">   
          <div class='table-wrapper'>
            <tf-vaadin-text-table
              id='main-table' 
              class='io-vaadin-table' 
              dataset="[[detailData]]"
              handle-cell-click="[[handleGridCellClick]]"
            >
            <tf-vaadin-text-table/>
          </div>
        </tf-resize-height>
      </div>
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
  })
  _matchedNode: any;

  @property({ type: Object })
  selectedNode: any;

  @property({ type: Object })
  selection: any;

  @property({ type: Object })
  graphHierarchy?: tf_graph_hierarchy.Hierarchy;

  @property({ type: Array })
  ioDataset: any[] = [];

  @property({ type: Array })
  detailData: any[] = [];

  useNodeInfo: useNodeInfoType = useNodeInfo();

  @observe('_node')
  async _updateInputsData() {
    if (isEmpty(this._node)) return;
    await this._getMatchedNodeLink(this.selectedNode);
    // 考虑选中的节点是匹配节点的情况
    // const npuNode = this._node.name.startsWith('N___') ? this._node : this._matchedNode;
    // const beachNode = this._node.name.startsWith('N___') ? this._matchedNode : this._node;
    const npuNode = this._node;
    const beachNode = this._matchedNode;
    const inputDataset = this.useNodeInfo.getIoDataSet(npuNode, beachNode, 'inputData');
    const outputDataSet = this.useNodeInfo.getIoDataSet(npuNode, beachNode, 'outputData');
    const ioDataset = [
      ...inputDataset.matchedDataset,
      ...outputDataSet.matchedDataset,
      ...inputDataset.unMatchedNpuDataset,
      ...outputDataSet.unMatchedNpuDataset,
      ...inputDataset.unMatchedBeachDataset,
      ...outputDataSet.unMatchedBeachDataset,
    ];
    this.set('ioDataset', ioDataset);
    const detailData: Array<{}> = [];
    const stackInfo = this.useNodeInfo.getStackInfo(npuNode, beachNode);
    if (!isEmpty(stackInfo)) detailData.push(stackInfo);
    const suggestion = this.useNodeInfo.getSuggestion(npuNode, beachNode);
    if (!isEmpty(suggestion)) detailData.push(suggestion);
    this.set('detailData', detailData);
  }

  _getNode(selectedNode) {
    return this.graphHierarchy?.node(selectedNode);
  }

  async _getMatchedNodeLink(selectedNode) {
    //@ts-ignore
    const matchedNodes: Array<string> = this.graphHierarchy?.node(selectedNode)?.matchedNodeLink;
    if (isEmpty(matchedNodes)) {
      this.set('_matchedNode', null);
      return null;
    }
    const matchNodeName = matchedNodes[matchedNodes.length - 1];
    let matchNode = matchNodeName ? this.graphHierarchy?.node(matchNodeName) : null;
    if (isEmpty(matchNode)) {
      const nodeInfo = {
        nodeName: matchNodeName?.replace(/^(N___|B___)/, ''), // 去掉前缀
        nodeType: this._node.name.startsWith('N___') ? 'Bench' : 'NPU',
      };
      const { success, data, error } = await this.useNodeInfo.getNodeInfo(nodeInfo, this.selection);
      if (success) {
        //@ts-ignore
        matchNode = data;
      } else {
        Notification.show(`获取匹配节点失败：${error}`, {
          position: 'middle',
          duration: 2000,
          theme: 'error',
        });
      }
    }
    this.set('_matchedNode', matchNode);
    return matchNode; // 返回匹配节点
  }

  // 点击单元格高亮
  handleGridCellClick(e: MouseEvent, syncGrid: HTMLElement) {
    const target = e.composedPath()[0] as HTMLElement; // 获取点击的目标元素
    const slotValue = target.getAttribute('slot'); // 提取 slot 属性
    if (!slotValue || !slotValue.startsWith('vaadin-grid-cell-content-')) return;
    const cellIndex = parseInt(slotValue.split('-').pop() || '0', 10);
    if (cellIndex <= 8) return; // 前8个元素是表头不可选中，所以跳过
    const highlightedCells = this.shadowRoot?.querySelectorAll('.highlight-cell');
    highlightedCells?.forEach((cell) => cell.classList.remove('highlight-cell')); // 清除所有高亮样式
    target.classList.add('highlight-cell'); // 添加高亮样式到当前单元格
  }
}
