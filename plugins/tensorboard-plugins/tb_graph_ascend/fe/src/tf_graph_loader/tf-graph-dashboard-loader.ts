/* Copyright 2020 The TensorFlow Authors. All Rights Reserved.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
==============================================================================*/

import { customElement, observe, property } from '@polymer/decorators';
import { PolymerElement } from '@polymer/polymer';
import { LegacyElementMixin } from '../polymer/legacy_element_mixin';
import * as tf_graph_common from '../tf_graph_common/common';
import * as tf_graph from '../tf_graph_common/graph';
import * as tf_graph_hierarchy from '../tf_graph_common/hierarchy';
import * as tf_graph_loader from '../tf_graph_common/loader';
import * as tf_graph_parser from '../tf_graph_common/parser';
import * as tf_graph_util from '../tf_graph_common/util';
import * as tf_graph_node from '../tf_graph_common/node';
import { DATA_LOAD_TIME, DATA_NOTICE_TIME } from '../tf_graph_common/common';
import * as tf_graph_controls from '../tf_graph_controls/tf-graph-controls';

interface GraphRunTag {
  run: string;
  tag: string | null;
}

interface Components {
  Menu: object;
  ToolTip: object;
  Colors: object;
  MicroSteps: number;
  StepList: [];
  UnMatchedNode: [];
  match: [];
}
/**
 * Data loader for tf-graph-dashboard.
 *
 * The loader loads op graph, conceptual graphs, and RunMetadata associated with
 * an op graph which is the major difference from the tf-graph-loader which is
 * only capable of loading an op graph. Another difference is that the loader
 * takes `selection` from the tf-graph-controls as an input as opposed to URL
 * path of an data endpoint.
 */
@customElement('tf-graph-dashboard-loader')
class TfGraphDashboardLoader extends LegacyElementMixin(PolymerElement) {
  @property({ type: Array })
  datasets: any[];
  /**
   * @type {{value: number, msg: string}}
   *
   * A number between 0 and 100 denoting the % of progress
   * for the progress bar and the displayed message.
   */
  @property({
    type: Object,
    notify: true,
  })
  progress: object;
  @property({ type: Object })
  selection: any;
  /**
   * TODO(stephanwlee): This should be changed to take in FileList or
   * the prop should be changed to `fileInput`.
   * @type {?Event}
   */
  @property({ type: Object })
  selectedFile: object;
  @property({
    type: Object,
  })
  hierarchyParams = tf_graph_hierarchy.DefaultHierarchyParams;
  @property({
    type: Object,
    readOnly: true, //readonly so outsider can't change this via binding
    notify: true,
  })
  outGraphHierarchy: tf_graph_hierarchy.Hierarchy;
  @property({
    type: Object,
    readOnly: true, //readonly so outsider can't change this via binding
    notify: true,
  })
  outGraph: tf_graph.SlimGraph;
  @property({
    type: Object,
    readOnly: true, // This property produces data.
    notify: true,
  })
  outStats: object;
  @property({ type: Object })
  _graphRunTag: GraphRunTag;
  override _template = null;
  @property({
    type: Object,
    readOnly: true, //readonly so outsider can't change this via binding
    notify: true,
  })
  menu: object;
  @property({
    type: Object,
    readOnly: true, //readonly so outsider can't change this via binding
    notify: true,
  })
  colorset: object;
  @property({
    type: Object,
    readOnly: true, //readonly so outsider can't change this via binding
    notify: true,
  })
  tooltips: object;
  @property({
    type: Object,
    readOnly: true, //readonly so outsider can't change this via binding
    notify: true,
  })
  colors: any;
  @property({
    type: Object,
    readOnly: true, //readonly so outsider can't change this via binding
    notify: true,
  })
  microsteps: any;
  @property({
    type: Object,
    readOnly: true, //readonly so outsider can't change this via binding
    notify: true,
  })
  steplist: any;
  @property({
    type: Object,
    readOnly: true, //readonly so outsider can't change this via binding
    notify: true,
  })
  unmatched: object;
  @property({
    type: Object,
    readOnly: true, //readonly so outsider can't change this via binding
    notify: true,
  })
  matchedlist: object;
  getColors() {
    return this.colors;
  }
  @observe('selection')
  _selectionChanged(): void {
    if (!this.selection) {
      return;
    }
    // selection can change a lot within a microtask.
    // Don't fetch too much too fast and introduce race condition.
    this.debounce('selectionchange', () => {
      this._load(this.selection);
    });
  }
  _setCompoments(componentsPath) {
    return new Promise<void>(async (resolve, reject) => {
      this.set('progress', {
        value: 0,
        msg: '',
      });
  
      const tracker = tf_graph_util.getTracker(this);
      const dataTracker = tf_graph_util.getSubtaskTracker(tracker, 100, 'Data');
      dataTracker.setMessage('Initialization in progress');
  
      let timer = 0;
      let shouldBreak = false; // 标志位，用于控制循环退出
  
      // 启动定时器任务
      const timerTask = async function() {
        let previousProgress = 0;  // 记录上一次更新的进度
        
        while (timer <= DATA_LOAD_TIME && !shouldBreak) {
          // 使用对数函数实现减速效果
          if (timer < DATA_NOTICE_TIME) {
            const progress = Math.log(timer + 1) / Math.log(DATA_NOTICE_TIME);  // 使用对数函数，减速增长
            const progressIncrement = progress * 100 - previousProgress;  // 计算增量（当前进度 - 上一次进度）
            // 累加进度增量
            dataTracker.updateProgress(progressIncrement);  // 更新累加进度
            previousProgress = progress * 100;  // 更新上次的进度值
          } else {
            dataTracker.setMessage('File data too large, still reading');
          }
          
          await new Promise(resolve => setTimeout(resolve, 100));  // 等待 100 毫秒
          timer++;  // 递增计时器
        }
      }.bind(this);            
  
      const fetchTask = async function() {
        try {
          let componentsStr;
          try {
            componentsStr = await tf_graph_parser.fetchPbTxt(componentsPath);
          } catch (e) {
            console.error('Failed to fetch components:', e);
            componentsStr = ''; // 或者赋予一个默认值，保证后续逻辑不出错
          }
      
          shouldBreak = true; // 即使出错，也确保标志位为 true，跳出循环
      
          let components: Components = {
            Menu: [],
            ToolTip: {},
            Colors: {},
            MicroSteps: 0,
            StepList: [],
            UnMatchedNode: [],
            match: [],
          };
      
          try {
            if (componentsStr) {
              components = {
                ...components,
                ...(JSON.parse(new TextDecoder().decode(componentsStr).replace(/'/g, '"')) as Components),
              };
            }
          } catch (e) {
            console.error('Parse components failed, please check the format of config data in the input vis file');
          }
      
          // 继续执行后续的逻辑...
          const entries = Object.entries(components.ToolTip);
          const toolTipObject = Object.fromEntries(entries);
      
          this._setMenu(components.Menu);
          this._setTooltips(toolTipObject);
          this._setColors(components.Colors);
          this._setColorset(Object.entries(components.Colors));
          this._setUnmatched(components.UnMatchedNode);
          this._setMatchedlist(components.match);
      
          tf_graph_node.getColors(components.Colors);
      
          const microstepsCount = Number(components.MicroSteps);
          if (microstepsCount) {
            const microstepsArray = ['ALL', ...Array.from({ length: microstepsCount }, (_, index) => index)];
            this._setMicrosteps(microstepsArray);
          } else {
            this._setMicrosteps([]);
          }
      
          const steplistCount = Number(components.MicroSteps);
          if (steplistCount) {
            this._setSteplist(components.StepList);
          } else {
            this._setSteplist([]);
          }
      
          resolve(); // 完成后调用 resolve()，表示 Promise 完成
        } catch (error) {
          reject(error); // 捕获其他错误并 reject
        }
      }.bind(this); // 绑定 this      
  
      // 同时启动定时器和 fetchPbTxt 任务
      await Promise.all([timerTask(), fetchTask()]);
    });
  }  
  
  _load(selection: tf_graph_controls.Selection) {
    const { run, tag, type: selectionType, batch, step } = selection;
    switch (selectionType) {
      case tf_graph_common.SelectionType.OP_GRAPH:
      case tf_graph_common.SelectionType.CONCEPTUAL_GRAPH: {
        // Clear stats about the previous graph.
        (function () {
          this._setOutStats(null);
        }).bind(this)();
        const params = new URLSearchParams();
        params.set('run', run);
        params.set('conceptual', String(selectionType === tf_graph_common.SelectionType.CONCEPTUAL_GRAPH));
        if (tag) params.set('tag', tag);
        params.set('batch', String(batch === -1 ? -1 : batch - 1));
        params.set('step', String(step === -1 ? -1 : step - 1));
        const componentsPath = 'components?' + String(params);
        params.set('node', 'root');
        const graphPath = 'subgraph?' + String(params);
        this._setCompoments(componentsPath).then(() => {
          // _setCompoments 完成后执行此行
          this._fetchAndConstructHierarchicalGraph(graphPath).then(() => {
            this._graphRunTag = { run, tag }; // 图形构建完成后执行
          });
        });
        return;
      }
      default:
        return Promise.reject(new Error(`Unknown selection type: ${selectionType}`));
    }
  }
  _readAndParseMetadata(path: string) {
    // Reset the progress bar to 0.
    this.set('progress', {
      value: 0,
      msg: '',
    });
    var tracker = tf_graph_util.getTracker(this);
    tf_graph_parser.fetchAndParseMetadata(path, tracker).then(
      function (stats) {
        this._setOutStats(stats);
      }.bind(this),
    );
  }
  _fetchAndConstructHierarchicalGraph(path: string | null, pbTxtFile?: Blob) {
    // Reset the progress bar to 0.
    this.set('progress', {
      value: 0,
      msg: '',
    });
    const tracker = tf_graph_util.getTracker(this);
    return tf_graph_loader
      .fetchAndConstructHierarchicalGraph(
        tracker,
        path,
        pbTxtFile !== undefined ? pbTxtFile : null,
        this.hierarchyParams,
      )
      .then(
        function ({ graph, graphHierarchy }) {
          this._setOutGraph(graph);
          this._setOutGraphHierarchy(graphHierarchy);
        }.bind(this),
      );
  }
  @observe('selectedFile')
  _selectedFileChanged() {
    var e = this.selectedFile;
    if (!e) {
      return;
    }
    const target = (e as any).target as HTMLInputElement;
    const file = target.files?.[0];
    if (!file) {
      return;
    }
    // Clear out the value of the file chooser. This ensures that if the user
    // selects the same file, we'll re-read it.
    target.value = '';
    this._fetchAndConstructHierarchicalGraph(null, file);
  }
}
