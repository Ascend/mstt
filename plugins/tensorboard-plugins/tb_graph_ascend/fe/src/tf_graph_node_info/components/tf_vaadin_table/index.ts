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
          width: 100%;
          height: 100%;
          /* height: 300px; */
        }
      </style>
      <!-- 绑定 data 到 vaadin-grid 的 items -->
      <vaadin-grid  class='vaadin-grid' items="[[data]]" theme="no-border row-stripes">
        <!-- 定义列 -->
        <vaadin-grid-column path="name" header="Name"></vaadin-grid-column>
        <vaadin-grid-column path="age" header="Age"></vaadin-grid-column>
        <vaadin-grid-column path="email" header="Email"></vaadin-grid-column>
      </vaadin-grid>
    `;
  }
  // 定义表格数据
  @property({ type: Array })
  data = [
    { name: 'John Doe', age: 25, email: 'john.doe@example.com' },
    { name: 'Jane Smith', age: 30, email: 'jane.smith@example.com' },
    { name: 'Sam Wilson', age: 35, email: 'sam.wilson@example.com' },
  ];

}
