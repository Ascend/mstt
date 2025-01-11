import { PolymerElement, html } from '@polymer/polymer';
import { observe, customElement, property } from '@polymer/decorators';
import '@vaadin/tabs';
import '@vaadin/tabsheet';
import * as _ from 'lodash';
import * as tf_graph_hierarchy from '../tf_graph_common/hierarchy';

import './components/tf_vaadin_table/index';
import * as tf_graph_node_common from '../tf_graph_common/node';
import useNodeInfo from './useNodeInfo';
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
        <div class='tab-content-wrapper'>
          <div class='table-wrapper'>
            <tf-vaadin-table 
              id='main-table' 
              class='io-vaadin-table' 
              sync-grid='[[subTable]]'
              input-dataset="[[inputDataset]]"
              handle-cell-click="[[handleGridCellClick]]"
            >
            <tf-vaadin-table/>
          </div>
          <div class='vertical-line'></div>
          <div class='table-wrapper'>
            <tf-vaadin-table 
              id='sub-table' 
              class='io-vaadin-table' 
              input-dataset="[[inputDataset]]"
              sync-grid='[[mainTable]]'
              handle-cell-click="[[handleGridCellClick]]"
            >  
            <tf-vaadin-table/>
          </div>
        </div>
      </div>
      <div tab="stack-info-tab" class='vaadin-tab-content'>This is the Payment tab content</div>
    </vaadin-tabsheet>
  `;
  }

  @property({ type: Object })
  subTable!: HTMLElement;

  @property({ type: Object })
  mainTable!: HTMLElement;

  @property({ type: Object })
  selectedNode: any;

  @property({ type: Object })
  graphHierarchy?: tf_graph_hierarchy.Hierarchy;

  @property({
    type: Object,
    computed: '_getNode(selectedNode)',
    observer: '_resetState',
  })
  _node: any;

  @property({ type: Array })
  inputDataset: any[] = [];

  @property({ type: Object })
  matchStorage: any[] = [];

  @property({ type: Object })
  unMatchStorage: any[] = [];

  useNodeInfo: useNodeInfoType = useNodeInfo();

  override ready() {
    super.ready();
    this.set('subTable', this.shadowRoot?.querySelector('#sub-table'));
    this.set('mainTable', this.shadowRoot?.querySelector('#main-table'));
  }

  @observe('_node')
  _updateInputsData() {
    if (!this._node || !this._node.inputData) {
      this.set('inputDataset', []);
      return;
    }
    const matchStorage = this.useNodeInfo.converMatchArrayToObject(tf_graph_node_common.getMatched()); // 将匹配数组转换为对象
    this.set('matchStorage', matchStorage); //主动获取已匹配节点
    this.set('unMatchStorage', tf_graph_node_common.getUnMatched()); // 被动获取未匹配节点
    console.log(this.matchStorage)
    const isSlice = this._node.name.startsWith('N___') || this._node.name.startsWith('B___');
    const nodeName = isSlice ? this._node.name.slice(4) : this._node.name;
    const inputDataCopy = _.cloneDeep(this._node.inputData);   // 深拷贝 node.inputData，以免直接修改原始数据
    const foundMatchItem = this.matchStorage.find((item) =>
      Array.isArray(item) && item.length > 0 && item[0] === this._node.name,
    );

    if (foundMatchItem) {
      let counter = 0;
      for (let key of Object.keys(inputDataCopy)) {
        if (this._node.name.startsWith('N___')) {
          const item = inputDataCopy[key];
          if (item.hasOwnProperty('Norm') && this.matchStorage.length !== 0 && foundMatchItem[2].length !== 0) {
            for (let [_key, value] of foundMatchItem[2][counter].entries()) {
              item[value[0]] = value[1];
            }
          }
        }
        counter++;
        if (counter === foundMatchItem[2].length) {
          break;
        }
      }
    }

    const inputDataset = Object.keys(inputDataCopy).map((key) => {
      return {
        name: `${key.replace(`${nodeName}.`, '')}`,
        ...inputDataCopy[key]
      };
    });
    this.set('inputDataset', inputDataset);
  }


  _getNode(selectedNode) {
    return this.graphHierarchy?.node(selectedNode);
  }

  handleGridCellClick(e: MouseEvent, syncGrid: HTMLElement) {
    const target = e.composedPath()[0] as HTMLElement; // 获取点击的目标元素
    const slotValue = target.getAttribute('slot');  // 提取 slot 属性
    if (!slotValue || !slotValue.startsWith('vaadin-grid-cell-content-')) return;

    const cellIndex = parseInt(slotValue.split('-').pop() || '0', 10);
    if (cellIndex <= 8) return; // 前8个元素是表头不可选中，

    const highlightedCells = this.shadowRoot?.querySelectorAll('.highlight-cell');
    highlightedCells?.forEach((cell) => cell.classList.remove('highlight-cell'));// 清除所有高亮样式
    target.classList.add('highlight-cell');  // 添加高亮样式到当前单元格

    const subGripdhighlightedCells = syncGrid.shadowRoot?.querySelectorAll('.highlight-cell');
    subGripdhighlightedCells?.forEach((cell) => cell.classList.remove('highlight-cell'));  // 清除第标杆表格的高亮样式

    const subTargetCell = syncGrid.shadowRoot?.querySelector(`vaadin-grid-cell-content[slot="${slotValue}"]`) as unknown as HTMLElement; // 查找标杆表格中的目标单元格
    subTargetCell.classList.add('highlight-cell');  // 添加高亮样式到当前单元格
  }

}


