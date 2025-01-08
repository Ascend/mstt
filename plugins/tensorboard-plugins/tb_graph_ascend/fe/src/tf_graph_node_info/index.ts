import { PolymerElement, html } from '@polymer/polymer';
import { observe, customElement, property } from '@polymer/decorators';
import './components/tf_vaadin_table/index';
import '@vaadin/tabs';
import '@vaadin/tabsheet';
import * as _ from 'lodash';
import * as tf_graph_hierarchy from '../tf_graph_common/hierarchy';

let matchStorage: [string, number, any[], any[]][] = [];
let unMatchStorage: [] = [];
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
            <tf-vaadin-table class='io-vaadin-table' input-dataset="[[inputDataset]]"><tf-vaadin-table/>
          </div>
          <div class='vertical-line'></div>
          <div class='table-wrapper'>
            <tf-vaadin-table class='io-vaadin-table'><tf-vaadin-table/>
          </div>
        </div>
      </div>
      <div tab="stack-info-tab" class='vaadin-tab-content'>This is the Payment tab content</div>
    </vaadin-tabsheet>
  `;
  }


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

  @property({type: Array})
  inputDataset: any[] = [];

  @observe('_node')
  _updateInputsData(){
    const node = this._node;
    let nodeName = '';
    if (!node || !node.inputData) {
      this.set('inputDataset', []);
      return;
    }
    if (this._node.name.startsWith('N___') || this._node.name.startsWith('B___')) {
      nodeName = this._node.name.slice(4);
    } else {
      nodeName = this._node.name;
    }
    const inputDataCopy = _.cloneDeep(node.inputData);   // 深拷贝 node.inputData，以免直接修改原始数据
    const foundMatchItem = matchStorage.find(
      (item) => Array.isArray(item) && item.length > 0 && item[0] === this._node.name,
    );
    if (foundMatchItem) {
      let counter = 0;
      for (let key of Object.keys(inputDataCopy)) {
        if (this._node.name.startsWith('N___')) {
          const item = inputDataCopy[key];
          if (item.hasOwnProperty('Norm') && matchStorage.length !== 0 && foundMatchItem[2].length !== 0) {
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
    // 使用 inputDataCopy 生成输出，而不影响原始的 node.outputData
    const inputDataset = Object.keys(inputDataCopy).map((key, _index) => {
      const uniqueKey = `${key.replace(`${nodeName}.`, '')}`;
      return {
        name: uniqueKey,
        ...inputDataCopy[key]
      };
    });
    this.set('inputDataset', inputDataset);
  }

  _getNode(selectedNode) {
    console.log('selectedNode', selectedNode);
    console.log('graphHierarchy', this.graphHierarchy);
    return this.graphHierarchy?.node(selectedNode);
  }

}

