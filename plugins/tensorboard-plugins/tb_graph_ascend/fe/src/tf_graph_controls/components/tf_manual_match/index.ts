/* Copyright (c) 2025, Huawei Technologies.
 * All rights reserved.
 *
 * Licensed under the Apache License, Version 2.0  (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

import '@vaadin/button';
import '@vaadin/details';
import '@vaadin/combo-box';
import { PolymerElement, html } from '@polymer/polymer';
import { customElement, property } from '@polymer/decorators';
@customElement('tf-manual-match')
class legend extends PolymerElement {
    // 定义模板
    static get template() {
        return html`
            <style>
                .matched-button{
                    display:flex;
                    justify-content: end;
                    margin-top: 10px;
                }
                .matched-button button{
                    border: 1px solid #ccc;
                    cursor: pointer;
                }
                .vaadin-details-selected{
                    display:flex;
                    padding-top: 0;
                }
                vaadin-combo-box::part(input-field){
                    height:30px;
                    border: 1px solid var(--paper-input-container-color, var(--secondary-text-color));
                    background-color: white;
                    font-size: 14px;
                }
                vaadin-combo-box::part(toggle-button){
                    font-size: 14px;
                }
                .vaadin-details vaadin-details-summary{
                    font-size: 14px;
                    color: #333333;
                    font-weight: 600;
                }
                .match-button{
                    display:flex;
                    justify-content: center;
                }
                .match-button vaadin-button{
                    color:rgb(31, 31, 31);
                    font-weight: 500;
                }
            </style>
            <div class='matched-node'>
                <vaadin-details class='vaadin-details' summary="未匹配节点" opened>
                    <vaadin-combo-box
                        class='vaadin-details-selected'
                        label="NPU"
                        items="[[unMatchedNodes]]"
                    ></vaadin-combo-box>
                    <vaadin-combo-box
                        class='vaadin-details-selected'
                        label="标杆"
                        items="[[unMatchedNodes]]"
                    ></vaadin-combo-box>
                    <div class='match-button'>
                        <vaadin-button theme="secondary small">点击匹配</vaadin-button>
                    </div>   
                </vaadin-details>
            </div>
            <div class='unmatched-node'>
                <vaadin-details class='vaadin-details' summary="已匹配节点" opened>
                    <vaadin-combo-box
                        class='vaadin-details-selected'
                        label="匹配列表"
                        items="[[unMatchedNodes]]"
                    ></vaadin-combo-box>
                    <vaadin-combo-box
                        class='vaadin-details-selected'
                        label="NPU"
                        items="[[unMatchedNodes]]"
                    ></vaadin-combo-box>
                    <vaadin-combo-box
                        class='vaadin-details-selected'
                        label="标杆"
                        items="[[unMatchedNodes]]"
                    ></vaadin-combo-box>
                    <div class='match-button'>
                        <vaadin-button theme="secondary small">取消匹配</vaadin-button>
                    </div>
                </vaadin-details>
            </div>
         `;
    }

    @property({
        type: Array,
    })
    unMatchedNodes: any = ['1', '2', '3', '4', '5'];

    @property({
        type: Array,
    })
    matchedNodes: any = ['1', '2', '3', '4', '5'];
}
