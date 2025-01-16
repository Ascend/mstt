import { PolymerElement, html } from '@polymer/polymer';
import { customElement, property, query } from '@polymer/decorators';
import '@vaadin/grid'; // 引入新的 Vaadin Grid 组件
import '@vaadin/tooltip';
import type { GridEventContext } from '@vaadin/grid';
@customElement('tf-vaadin-text-table')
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
        .no-data {
          font-size: 14px;
          color: #999;
        }
      </style>
      <template is="dom-if" if="[[!isEmptyGrid]]">
        <vaadin-grid
          id='grid'
          on-click="handleGridClick" 
          items="[[dataset]]" 
          class="vaadin-grid"
          theme="force-outline no-border"
        >
            <!-- 动态生成列 -->
            <template is="dom-repeat" items="[[headers]]"  as="header">
              <vaadin-grid-column path="[[header]]" header="[[header]]" resizable  renderer="[[renderDefaultValue]]">
                <template>
                  [[item[header]]]
                </template>
              </vaadin-grid-column>
            </template>
            <vaadin-tooltip slot="tooltip" generator="[[tooltipGenerator]]"></vaadin-tooltip>
        </vaadin-grid>
      </template>
      <template is="dom-if" if="[[isEmptyGrid]]">
        <p class='no-data'>当前节点暂无数据</p>
      </template>
    `;
    }


    renderDefaultValue!: (root: HTMLElement, column: any, rowData: any) => void;
    tooltipGenerator!: (context: GridEventContext<{}>) => string;

    @property({ type: Object })
    syncGrid!: HTMLElement; // 点击高亮需要同步的表格元素

    @property({ type: Object })
    handleCellClick!: (e: MouseEvent, syncGrid: HTMLElement) => void;

    @property({
        type: Array,
        computed: '_computeHeaders(dataset)'
    })
    headers!: any[];

    @property({
        type: Boolean,
        computed: '_isEmptyGrid(dataset)'
    })
    isEmptyGrid!: false

    override connectedCallback() {
        super.connectedCallback();
        this.renderDefaultValue = this._renderDefaultValue.bind(this);
        // this.tooltipGenerator = this._tooltipGenerator.bind(this);
    }
    /**
     * 计算表头（所有唯一的键）
     * @param {Array<Object>} data 数据源
     * @return {Array<string>} 表头数组
     */
    _computeHeaders(data) {
        if (!Array.isArray(data) || data.length === 0) {
            return [];
        }
        const ignoreDataIndex = ['data_name', 'isBeach'];
        const headers = Array.from(
            data.slice(0, 5).reduce((keys, item) => { // 只取前5个数据项，避免性能问题
                Object.keys(item).forEach(key => {
                    if (!ignoreDataIndex.includes(key)) {
                        keys.add(key)
                    }
                });
                return keys;
            }, new Set())
        );
        return headers;
    }

    _isEmptyGrid(data) {
        return !Array.isArray(data) || data.length === 0;
    }

    _renderDefaultValue(root: HTMLElement, column: any, rowData: any) {
        if (rowData.item['isBeach']) root.style.backgroundColor = 'yellow';
        root.textContent = rowData.item[column.path] || 'null';
    }

    _tooltipGenerator = (context: GridEventContext<{}>): string => {
        const { column, item } = context;
        return item?.[column?.path || ''] || '';
    };

    handleGridClick(e: MouseEvent) {
        this.handleCellClick(e, this.syncGrid) // 调用后方法的this会指向当前组件，无法拿到同级别的表格组件，所以需要回传
    }

}
