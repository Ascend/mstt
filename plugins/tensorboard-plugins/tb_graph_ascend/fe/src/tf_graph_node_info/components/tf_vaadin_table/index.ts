import { PolymerElement, html } from '@polymer/polymer';
import { customElement, property } from '@polymer/decorators';
import '@vaadin/grid'; // 引入新的 Vaadin Grid 组件

@customElement('tf-vaadin-table')
class TfVaadinTable extends PolymerElement {

  static get template() {
    return html`
      <style>
        :host {
          display: block;
        }

        .vaadin-grid {
          height: 100%;
          font-size: 14px;
        }
      </style>
      <!-- 绑定 data 到 vaadin-grid 的 items -->

      <vaadin-grid  class='vaadin-grid' items="[[data]]" theme="no-border row-stripes ">
        <!-- 定义列 -->
        <vaadin-grid-column path="name" header="name" resizable></vaadin-grid-column>
        <vaadin-grid-column path="type" header="type" resizable></vaadin-grid-column>
        <vaadin-grid-column path="dtype" header="dtype" resizable></vaadin-grid-column>
        <vaadin-grid-column path="shape" header="shape" resizable></vaadin-grid-column>
        <vaadin-grid-column path="Max" header="Max" resizable></vaadin-grid-column>
        <vaadin-grid-column path="Min" header="Min" resizable></vaadin-grid-column>
        <vaadin-grid-column path="Mean" header="Mean" resizable></vaadin-grid-column>
        <vaadin-grid-column path="Norm" header="Norm" resizable></vaadin-grid-column>
      </vaadin-grid>
    `;
  }
  // 定义表格数据
  @property({ type: Array })
  data = [
    { name: 'input0', type: 'Conv2D', dtype: 'float32', shape: '[1, 3, 224, 224]', Max: 0.5, Min: -0.523425345345364564535233423423543453524235345345234235345645634523432534, Mean: 0.0, Norm: 1.0 },
    { name: 'input1', type: 'MaxPool2D', dtype: 'float32', shape: [1, 3, 112, 112], Max: 0.5, Min: -0.5, Mean: 0.0, Norm: 1.0 },
    { name: 'input2', type: 'Flatten', dtype: 'float32', shape: [1, 3 * 112 * 112], Max: 0.5, Min: -0.5, Mean: 0.0, Norm: 1.0 },
    { name: 'output0', type: 'Dense', dtype: 'float32', shape: [1, 1000], Max: 0.5, Min: -0.5, Mean: 0.0, Norm: 1.0 },
    { name: 'output1', type: 'Softmax', dtype: 'float32', shape: [1, 1000], Max: 0.5, Min: -0.5, Mean: 0.0, Norm: 1.0 },
  ];

}
