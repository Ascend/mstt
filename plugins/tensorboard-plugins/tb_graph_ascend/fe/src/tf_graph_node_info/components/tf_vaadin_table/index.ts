import { PolymerElement, html } from '@polymer/polymer';
import { customElement, property, query } from '@polymer/decorators';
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

        .highlight-cell {
          border: 1px solid #005fdb;
          border-radius: 4px;
        }
      </style>
      <vaadin-grid
        on-click="handleGridClick" 
        items="[[inputDataset]]" 
        class="vaadin-grid"
        theme="force-outline no-border row-stripes"
      >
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

  @property({ type: Object })
  syncGrid!: HTMLElement; // 点击高亮需要同步的表格元素

  @property({ type: Object })
  handleCellClick!: (e: MouseEvent, syncGrid: HTMLElement) => void;
  
  handleGridClick(e: MouseEvent) {
    console.log('this.subTable',this.syncGrid)
    this.handleCellClick(e,this.syncGrid) // 调用后方法的this会指向当前组件，无法拿到同级别的表格组件，所以需要回传
  }

}
