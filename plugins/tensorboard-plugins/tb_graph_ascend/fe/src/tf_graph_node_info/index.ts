import { PolymerElement, html } from '@polymer/polymer';
import { customElement, property } from '@polymer/decorators';
import './components/tf_vaadin_table/index';
import '@vaadin/tabs';
import '@vaadin/tabsheet';

@customElement('tf-graph-vaadin-tab')
class TfGraphNodeInfo extends PolymerElement {

  static get template() {
    return html`
    <style>
      .vaadin-tab-content{
        height: 260px;
      }
      .io-vaadin-table {
        height: 100%;
      }
      .vaadin-tab{
        font-size: 14px;
      }

    </style>

    <vaadin-tabsheet>
      <vaadin-tabs slot="tabs">
        <vaadin-tab id="io-tab" class='vaadin-tab'>I/O</vaadin-tab>
        <vaadin-tab id="stack-info-tab" class='vaadin-tab'>StackInfo</vaadin-tab>
      </vaadin-tabs>

      <div tab="io-tab" class='vaadin-tab-content'><tf-vaadin-table class='io-vaadin-table'><tf-vaadin-table/></div>
      <div tab="stack-info-tab" class='vaadin-tab-content'>This is the Payment tab content</div>
    </vaadin-tabsheet>
  `;
  }

}
