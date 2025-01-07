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
      .tab-content-wrapper{
        height: 100%;
        display: flex;
        justify-content: space-between;
      }
      .io-vaadin-table-container{
  
    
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
        width:1px;
        height:100%;
        background-color: #e0e0e0;
      }

    </style>

    <vaadin-tabsheet>
      <vaadin-tabs slot="tabs">
        <vaadin-tab id="io-tab" class='vaadin-tab'>I/O</vaadin-tab>
        <vaadin-tab id="stack-info-tab" class='vaadin-tab'>StackInfo</vaadin-tab>
      </vaadin-tabs>
      <div tab="io-tab" class='vaadin-tab-content'>
        <div class='tab-content-wrapper'>
          <div class='table-wrapper'>
            <tf-vaadin-table class='io-vaadin-table'><tf-vaadin-table/>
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

}
