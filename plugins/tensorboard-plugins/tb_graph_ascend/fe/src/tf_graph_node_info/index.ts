
import '@vaadin/tabs';
import '@vaadin/tabsheet';
import { isEmpty, cloneDeep } from 'lodash';
import { PolymerElement, html } from '@polymer/polymer';
import { observe, customElement, property } from '@polymer/decorators';

import useNodeInfo from './useNodeInfo';

import './components/tf_vaadin_table/index';
import * as tf_graph_hierarchy from '../tf_graph_common/hierarchy';

import type { useNodeInfoType } from './useNodeInfo';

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
                io-dataset="[[ioDataset]]"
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

  useNodeInfo: useNodeInfoType = useNodeInfo();

  @observe('_node')
  _updateInputsData() {

    if (isEmpty(this._node)) return;
    // 考虑选中的节点是匹配节点的情况
    console.log('this._matchedNode', this._matchedNode)
    const npuNode = this._node.name.startsWith('N___') ? this._node : this._matchedNode;
    const beachNode = this._node.name.startsWith('N___') ? this._matchedNode : this._node;
    const inputDataSet = this.useNodeInfo.getInputDataSet(npuNode, beachNode)
    const outputDataSet = this.useNodeInfo.getOutputDataSet(npuNode, beachNode)
    this.set('ioDataset', [...inputDataSet, ...outputDataSet]);
  }

  _getNode(selectedNode) {
    return this.graphHierarchy?.node(selectedNode);
  }

  @observe('selectedNode')
  async _getMatchedNodeLink(selectedNode) {
    //@ts-ignore 
    const matchedNodes: Array<string> = this.graphHierarchy?.node(selectedNode)?.matchedNodeLink;
    if (isEmpty(matchedNodes)) return null;
    const matchNodeName = matchedNodes[matchedNodes.length - 1];
    const nodeInfo = {
      nodeName: matchNodeName?.replace(/^(N___|B___)/, ''), // 去掉前缀
      nodeType: this._node.name.startsWith('N___') ? 'NPU' : 'Beach',
    }
    let matchNode = matchNodeName ? this.graphHierarchy?.node(matchNodeName) : null;
    if (isEmpty(matchNode)) {
      const { success, data, error } = await this.useNodeInfo.getNodeInfo(nodeInfo, this.selection)
      if (success) {
        matchNode = data
      } else {
        console.log(error)
      }
    }
    console.log('matchNode_getMatchedNodeLinkmatchResult', matchNode)
    this.set('_matchedNode', matchNode)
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


