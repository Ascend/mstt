import { PolymerElement, html } from '@polymer/polymer';
import { customElement, property, query } from '@polymer/decorators';
import '@vaadin/grid'; // 引入新的 Vaadin Grid 组件
import type { Grid, GridCellFocusEvent } from '@vaadin/grid';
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
      <vaadin-grid
        on-click="_handleGridCellClick" 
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


  @query('vaadin-grid')
  _grid?: Grid<any>;


  @property({ type: Array })
  data = [
    { name: 'input0', type: 'Conv2D', dtype: 'float32', shape: '[1, 3, 224, 224]', Max: 0.5, Min: -0.523425345345364564535233423423543453524235345345234235345645634523432534, Mean: 0.0, Norm: 1.0 },
    { name: 'input1', type: 'MaxPool2D', dtype: 'float32', shape: [1, 3, 112, 112], Max: 0.5, Min: -0.5, Mean: 0.0, Norm: 1.0 },
    { name: 'input2', type: 'Flatten', dtype: 'float32', shape: [1, 3 * 112 * 112], Max: 0.5, Min: -0.5, Mean: 0.0, Norm: 1.0 },
    { name: 'output0', type: 'Dense', dtype: 'float32', shape: [1, 1000], Max: 0.5, Min: -0.5, Mean: 0.0, Norm: 1.0 },
    { name: 'output1', type: 'Softmax', dtype: 'float32', shape: [1, 1000], Max: 0.5, Min: -0.5, Mean: 0.0, Norm: 1.0 },
  ];

  _handleGridCellClick(e) {
    console.log('this._grid', this._grid);
    const eventContext = this._grid?.getEventContext(e);
    console.log(eventContext);
    const section = eventContext?.section ?? 'Not available';
    const row = eventContext?.index ?? -1;
    const column = eventContext?.column?.path ?? '';

    console.log(`You clicked on ${section} ${row} ${column}`);
    if (row >= 0 && column) {
      this._highlightCell(row, column);
    }

  }
  _highlightCell(rowIndex: number, columnPath: string) {
    // Clear previous highlights
    this.shadowRoot
      ?.querySelectorAll('.highlight-cell')
      .forEach((cell) => cell.classList.remove('highlight-cell'));

    // Highlight the new cell
    const grid = this._grid;
    if (grid) {
      const columns = grid.querySelectorAll('vaadin-grid-column');
      console.log(columns);

      columns.forEach((col) => {
        if ((col as any).path === columnPath) {
          const cells = col.cells;
          if (cells[rowIndex]) {
            cells[rowIndex].classList.add('highlight-cell');
          }
        }
      });
    }
  }


}
