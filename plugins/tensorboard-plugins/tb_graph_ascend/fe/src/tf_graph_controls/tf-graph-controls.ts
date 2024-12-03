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

import { computed, customElement, property } from '@polymer/decorators';
import { html, PolymerElement } from '@polymer/polymer';
import * as _ from 'lodash';
import { DarkModeMixin } from '../polymer/dark_mode_mixin';
import '../polymer/irons_and_papers';
import { LegacyElementMixin } from '../polymer/legacy_element_mixin';
import * as tb_debug from '../tb_debug';
import '../tf_dashboard_common/tensorboard-color';
import * as tf_graph_common from '../tf_graph_common/common';
import * as tf_graph_proto from '../tf_graph_common/proto';
import * as tf_graph_render from '../tf_graph_common/render';
import '../tf_graph_common/tf-graph-icon';
import * as tf_graph_util from '../tf_graph_common/util';
import { ColorBy } from '../tf_graph_common/view_types';
import '../tf_graph_node_search/tf-graph-node-search';

interface DeviceNameExclude {
  regex: RegExp;
}
const DEVICE_NAME_REGEX = /device:([^:]+:[0-9]+)$/;
/**
 * Display only devices matching one of the following regex.
 */
const DEVICE_NAMES_INCLUDE: DeviceNameExclude[] = [
  {
    // Don't include GPU stream, memcpy, etc. devices
    regex: DEVICE_NAME_REGEX,
  },
];
interface StatsDefaultOff {
  regex: RegExp;
  msg: string; // 'Excluded by default since...'
}
/**
 * Stats from device names that match these regexes will be disabled by default.
 * The user can still turn on a device by selecting the checkbox in the device list.
 */
const DEVICE_STATS_DEFAULT_OFF: StatsDefaultOff[] = [];
export interface Selection {
  run: string;
  tag: string | null;
  type: tf_graph_common.SelectionType;
}
export interface DeviceForStats {
  [key: string]: boolean;
}
// TODO(stephanwlee): Move this to tf-graph-dashboard
export interface TagItem {
  tag: string | null;
  displayName: string;
  conceptualGraph: boolean;
  opGraph: boolean;
  profile: boolean;
}
// TODO(stephanwlee): Move this to tf-graph-dashboard
export interface RunItem {
  name: string;
  tags: TagItem[];
}
// TODO(stephanwlee): Move this to tf-graph-dashboard
export type Dataset = Array<RunItem>;
interface CurrentDevice {
  device: string;
  suffix: string;
  used: boolean;
  ignoredMsg: string | null;
}
interface ColorParams {
  minValue: number;
  maxValue: number;
  // HEX value describing color.
  startColor: string;
  // HEX value describing color.
  endColor: string;
}
interface DeviceColor {
  device: string;
  color: string;
}
interface XlaClusterColor {
  xla_cluster: string;
  color: string;
}
// TODO(stephanwlee) Move this to tf-graph.html when it becomes TypeScript.
interface ColorByParams {
  compute_time: ColorParams;
  memory: ColorParams;
  device: DeviceColor[];
  xla_cluster: XlaClusterColor[];
}
const GRADIENT_COMPATIBLE_COLOR_BY: Set<ColorBy> = new Set([ColorBy.COMPUTE_TIME, ColorBy.MEMORY]);
@customElement('tf-graph-controls')
class TfGraphControls extends LegacyElementMixin(DarkModeMixin(PolymerElement)) {
  static readonly template = html`
    <style>
      :host {
        color: #555;
        display: flex;
        flex-direction: column;
        font-size: 12px;
        width: 100%;
        --tb-graph-controls-title-color: #000;
        --tb-graph-controls-legend-text-color: #000;
        --tb-graph-controls-text-color: #555;
        --tb-graph-controls-title-font-size: 14px;
        --tb-graph-controls-subtitle-font-size: 14px;
        --paper-input-container-shared-input-style_-_font-size: 14px;
        --paper-font-subhead_-_font-size: 14px;
      }

      :host(.dark-mode) {
        --tb-graph-controls-title-color: #fff;
        --tb-graph-controls-legend-text-color: #f3f3f3;
        --tb-graph-controls-text-color: #eee;
      }

      paper-dropdown-menu {
        --paper-dropdown-menu-input: {
          padding: 0;
          color: gray;
        }
        --iron-icon-width: 15px;
        --iron-icon-height: 15px;
        --primary-text-color: gray;
        --paper-item-min-height: 30px;
      }

      paper-button[raised].keyboard-focus {
        font-weight: normal;
      }

      .run-dropdown {
        --paper-input-container: {
          padding: 5px 0 5px 5px;
        }
      }

      table {
        border-collapse: collapse;
        border-spacing: 0;
      }

      table tr {
        height: 20px;
      }

      table td {
        padding: 0;
        margin: 0;
      }

      .allcontrols {
        padding: 0 20px 20px;
        flex-grow: 1;
        overflow-y: auto;
      }

      .legend-holder {
        background: var(--secondary-background-color);
        box-sizing: border-box;
        color: var(--tb-graph-controls-text-color);
        width: 100%;
      }

      .legend-toolbar {
        appearance: none;
        background-color: inherit;
        border-top: 1px solid #ccc;
        border-bottom: 1px solid #ccc;
        border-right: none;
        border-left: none;
        cursor: pointer;
        color: var(--tb-graph-controls-legend-text-color);
        font: inherit;
        display: flex;
        align-items: center;
        justify-content: space-between;
        width: 100%;
      }

      .legend-toolbar,
      .legend-content {
        padding: 8px 20px;
      }

      .toggle-legend-button {
        max-height: 20px;
        max-width: 20px;
        padding: 0;
      }

      .toggle-legend-text {
        font-size: var(--tb-graph-controls-subtitle-font-size);
      }

      paper-radio-button {
        display: block;
        padding: 5px;
      }
      svg.icon,
      tf-graph-icon {
        width: 60px;
        height: 18px;
      }
      .domainValues {
        margin-bottom: 10px;
        width: 165px;
      }
      .domainStart {
        float: left;
      }
      .domainEnd {
        float: right;
      }
      .colorBox {
        width: 20px;
      }

      .image-icon {
        width: 24px;
        height: 24px;
      }

      .help-icon {
        height: 15px;
        margin: 0;
        padding: 0;
      }

      .gray {
        color: #666;
      }

      .title {
        font-size: var(--tb-graph-controls-title-font-size);
        margin: 8px 5px 8px 0;
        color: var(--tb-graph-controls-title-color);
      }
      .title small {
        font-weight: normal;
      }
      .deviceList,
      .xlaClusterList {
        max-height: 200px;
        overflow-y: auto;
      }

      #file {
        padding: 8px 0;
      }

      .color-legend-row {
        align-items: center;
        clear: both;
        display: flex;
        height: 20px;
        margin-top: 5px;
      }

      .color-legend-row .label,
      .color-legend-row svg,
      .color-legend-row tf-graph-icon {
        flex: 0 0 40px;
        margin-right: 20px;
      }

      .devices-checkbox input {
        text-align: left;
        vertical-align: middle;
      }

      .control-holder .icon-button {
        font-size: var(--tb-graph-controls-subtitle-font-size);
        margin: 0 -5px;
        padding: 5px;
        display: flex;
        justify-content: flex-start;
        color: var(--tb-graph-controls-text-color);
      }

      .button-text {
        padding-left: 20px;
        text-transform: none;
      }

      .upload-button {
        width: 165px;
        height: 25px;
        text-transform: none;
        margin-top: 4px;
      }

      .button-icon {
        width: 26px;
        height: 26px;
        color: var(--paper-orange-500);
      }

      .hidden-input {
        display: none;
      }

      .allcontrols .control-holder {
        clear: both;
        display: flex;
        justify-content: space-between;
      }

      .allcontrols .control-holder.control-options {
        padding: 0 0 15px 15px;
        flex-direction: column;
      }

      .allcontrols .control-holder paper-toggle-button {
        margin-bottom: 5px;
      }

      span.counter {
        font-size: var(--tb-graph-controls-subtitle-font-size);
        color: gray;
        margin-left: 4px;
      }

      .runs-row .title,
      .tags-row .title {
        display: flex;
        align-items: baseline;
      }

      .runs-row paper-item,
      .tags-row paper-item {
        --paper-item: {
          white-space: nowrap;
        }
      }

      table.control-holder {
        border: 0;
        border-collapse: collapse;
      }

      table.tf-graph-controls td.input-element-table-data {
        padding: 0 0 0 20px;
      }

      .spacer {
        flex-grow: 1;
      }

      .color-text {
        overflow: hidden;
      }

      .color-text.gradient-container {
        margin: 0 5px;
      }

      /** Override inline styles that suppress pointer events for disabled buttons. Otherwise, the */
      /*  tooltips do not appear. */
      paper-radio-group paper-radio-button {
        pointer-events: auto !important;
      }

      .legend-clarifier {
        color: #266236;
        cursor: help;
        display: inline-block;
        text-decoration: underline;
      }

      .legend-clarifier paper-tooltip {
        width: 150px;
      }

      /** Otherwise, polymer UI controls appear atop node search. */
      tf-graph-node-search {
        z-index: 1;
        width: 100%;
      }

      paper-dropdown-menu {
        flex-grow: 1;
      }
    </style>

    <div class="allcontrols">
      <div class="control-holder">
        <tf-graph-node-search
          selected-node="{{selectedNode}}"
          render-hierarchy="[[renderHierarchy]]"
        ></tf-graph-node-search>
      </div>
      <div class="control-holder">
        <paper-button class="icon-button" on-tap="_fit" alt="Fit to screen">
          <iron-icon icon="aspect-ratio" class="button-icon"></iron-icon>
          <span class="button-text">Fit to screen</span>
        </paper-button>
      </div>
      <div class="control-holder">
        <paper-button class="icon-button" on-click="download" alt="Download PNG">
          <iron-icon icon="file-download" class="button-icon"></iron-icon>
          <span class="button-text">Download PNG</span>
        </paper-button>
      </div>
      <template is="dom-if" if="[[showUploadButton]]">
        <div class="control-holder">
          <paper-button
            class="icon-button"
            on-click="_getFile"
            alt="Upload file"
            title="Upload a pbtxt file to view a graph from the local filesystem"
          >
            <iron-icon icon="file-upload" class="button-icon"></iron-icon>
            <span class="button-text">Upload file</span>
          </paper-button>

          <div class="hidden-input">
            <input type="file" id="file" name="file" on-change="_updateFileInput" accept=".pbtxt" />
          </div>
        </div>
      </template>
      <div class="control-holder runs-row">
        <div class="title">Run <span class="counter">([[datasets.length]])</span></div>
        <paper-dropdown-menu no-label-float no-animations noink horizontal-align="left" class="run-dropdown">
          <paper-listbox class="dropdown-content" selected="{{_selectedRunIndex}}" slot="dropdown-content">
            <template is="dom-repeat" items="[[datasets]]">
              <paper-item>[[item.name]]</paper-item>
            </template>
          </paper-listbox>
        </paper-dropdown-menu>
      </div>
      <template is="dom-if" if="[[showSessionRunsDropdown]]">
        <div class="control-holder tags-row">
          <div class="title">
            Tag
            <span class="counter">([[_numTags(datasets, _selectedRunIndex)]])</span>
          </div>
          <paper-dropdown-menu no-label-float no-animations horizontal-align="left" noink class="run-dropdown">
            <paper-listbox class="dropdown-content" selected="{{_selectedTagIndex}}" slot="dropdown-content">
              <template is="dom-repeat" items="[[_getTags(datasets, _selectedRunIndex)]]">
                <paper-item>[[item.displayName]]</paper-item>
              </template>
            </paper-listbox>
          </paper-dropdown-menu>
        </div>
      </template>
      <div class="title">Graph type</div>
      <div class="control-holder control-options">
        <paper-radio-group
          selected="{{_selectedGraphType}}"
          on-paper-radio-group-changed="_onGraphTypeChangedByUserGesture"
        >
          <!-- Note that the name has to match that of tf_graph_common.SelectionType. -->
          <paper-radio-button
            name="op_graph"
            disabled="[[_getSelectionOpGraphDisabled(datasets, _selectedRunIndex, _selectedTagIndex)]]"
            >Op graph</paper-radio-button
          >
          <paper-radio-button
            name="conceptual_graph"
            disabled="[[_getSelectionConceptualGraphDisabled(datasets, _selectedRunIndex, _selectedTagIndex)]]"
            >Conceptual graph</paper-radio-button
          >
          <paper-radio-button
            name="profile"
            disabled="[[_getSelectionProfileDisabled(datasets, _selectedRunIndex, _selectedTagIndex)]]"
            >Profile</paper-radio-button
          >
        </paper-radio-group>
      </div>
      <div class="title">Node options</div>
      <div class="control-holder control-options">
        <paper-toggle-button checked="{{traceInputs}}" on-change="_onTraceInputsChangedByUserGesture">
          Trace inputs
        </paper-toggle-button>
        <paper-toggle-button checked="{{autoExtractNodes}}"> Auto-extract high-degree nodes </paper-toggle-button>
      </div>
      <template is="dom-if" if="[[healthPillsFeatureEnabled]]">
        <div class="control-holder">
          <paper-toggle-button checked="{{healthPillsToggledOn}}">Show health pills</paper-toggle-button>
        </div>
      </template>
      <div class="title">Color by</div>
      <div class="control-holder control-options">
        <paper-radio-group selected="{{colorBy}}" on-paper-radio-group-changed="_onColorByChangedByUserGesture">
          <paper-radio-button name="[[ColorBy.NONE]]">None</paper-radio-button>

          <paper-radio-button name="[[ColorBy.STRUCTURE]]">Structure</paper-radio-button>

          <paper-radio-button name="[[ColorBy.DEVICE]]">Device</paper-radio-button>

          <paper-radio-button
            id="xla-cluster-radio-button"
            name="[[ColorBy.XLA_CLUSTER]]"
            disabled="[[!_xlaClustersProvided(renderHierarchy)]]"
          >
            XLA cluster
          </paper-radio-button>
          <paper-tooltip animation-delay="0" for="xla-cluster-radio-button" position="right" offset="0">
            Coloring by XLA cluster is only enabled if at least 1 op specifies an XLA cluster.
          </paper-tooltip>

          <paper-radio-button id="compute-time-radio-button" name="[[ColorBy.COMPUTE_TIME]]" disabled="[[!stats]]">
            Compute time
          </paper-radio-button>
          <paper-tooltip animation-delay="0" for="compute-time-radio-button" position="right" offset="0">
            Coloring by compute time is only enabled if the RunMetadata proto is passed to the FileWriter when a
            specific session is run.
          </paper-tooltip>

          <paper-radio-button id="memory-radio-button" name="[[ColorBy.MEMORY]]" disabled="[[!stats]]">
            Memory
          </paper-radio-button>
          <paper-tooltip animation-delay="0" for="memory-radio-button" position="right" offset="0">
            Coloring by memory is only enabled if the RunMetadata proto is passed to the FileWriter when a specific
            session is run.
          </paper-tooltip>

          <paper-radio-button id="tpu-compatibility-radio-button" name="[[ColorBy.OP_COMPATIBILITY]]">
            TPU compatibility
          </paper-radio-button>
          <paper-tooltip animation-delay="0" for="tpu-compatibility-radio-button" position="right" offset="0">
            Coloring by whether an operation is compatible for the TPU device.
          </paper-tooltip>
        </paper-radio-group>
        <span class="spacer"></span>
      </div>
    </div>
    <div class="legend-holder">
      <button class="legend-toolbar" on-click="_toggleLegendOpen">
        <span class="toggle-legend-text">Legend</span>
        <iron-icon icon="[[_getToggleLegendIcon(_legendOpened)]]" class="toggle-legend-button"> </iron-icon>
      </button>
      <iron-collapse opened="[[_legendOpened]]" class="legend-content">
        <!-- Color-mode-specific legend items -->
        <div>
          <template is="dom-if" if="[[_isGradientColoring(stats, colorBy)]]">
            <svg width="140" height="20" class="color-text gradient-container">
              <defs>
                <linearGradient id="linearGradient" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop class="start" offset="0%" stop-color$="[[_currentGradientParams.startColor]]"></stop>
                  <stop class="end" offset="100%" stop-color$="[[_currentGradientParams.endColor]]"></stop>
                </linearGradient>
              </defs>
              <rect x="0" y="0" width="135" height="20" fill="url(#linearGradient)" stroke="black"></rect>
            </svg>
            <div class="domainValues color-text">
              <div class="domainStart">[[_currentGradientParams.minValue]]</div>
              <div class="domainEnd">[[_currentGradientParams.maxValue]]</div>
            </div>
            <br style="clear: both" />
            <div>Devices included in stats:</div>
            <div class="deviceList">
              <template is="dom-repeat" items="[[_currentDevices]]">
                <div class="color-legend-row devices-checkbox">
                  <span
                    ><input
                      type="checkbox"
                      value$="[[item.device]]"
                      checked$="[[item.used]]"
                      on-click="_deviceCheckboxClicked"
                  /></span>
                  <span>[[item.suffix]]</span>
                  <template is="dom-if" if="[[item.ignoredMsg]]">
                    <paper-icon-button icon="help" class="help-icon"></paper-icon-button>
                    <paper-tooltip position="right" offset="0" animation-delay="0">[[item.ignoredMsg]]</paper-tooltip>
                  </template>
                </div>
              </template>
            </div>
          </template>
          <template is="dom-if" if="[[_equals(colorBy, 'structure')]]">
            <div class="color-text">
              <div class="color-legend-row">
                <span class="label"> colors </span>
                <span class="color-legend-value">same substructure</span>
              </div>
              <div class="color-legend-row">
                <tf-graph-icon type="META" height="16" fill-override="#eee" stroke-override="#a6a6a6"></tf-graph-icon>
                <span class="color-legend-value">unique substructure</span>
              </div>
            </div>
          </template>
          <template is="dom-if" if="[[_equals(colorBy, 'device')]]">
            <div>
              <template is="dom-repeat" items="[[_currentDeviceParams]]">
                <div class="color-legend-row">
                  <tf-graph-icon
                    type="META"
                    height="16"
                    fill-override="[[item.color]]"
                    stroke-override="#a6a6a6"
                  ></tf-graph-icon>
                  <span class="color-legend-value">[[item.device]]</span>
                </div>
              </template>
              <div class="color-legend-row">
                <tf-graph-icon type="META" height="16" fill-override="#eee" stroke-override="#a6a6a6"></tf-graph-icon>
                <span class="color-legend-value">unknown device</span>
              </div>
            </div>
          </template>
          <template is="dom-if" if="[[_equals(colorBy, 'xla_cluster')]]">
            <div>
              <template is="dom-repeat" items="[[_currentXlaClusterParams]]">
                <div class="color-legend-row">
                  <svg>
                    <use
                      xmlns:xlink="http://www.w3.org/1999/xlink"
                      xlink:href="#unfilled-rect"
                      x="0"
                      y="0"
                      style="fill:[[item.color]]"
                    ></use>
                  </svg>
                  <span class="color-legend-value">[[item.xla_cluster]]</span>
                </div>
              </template>
              <div class="color-legend-row">
                <svg>
                  <use xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="#grey-rect" x="0" y="0"></use>
                </svg>
                <span class="color-legend-value">unknown XLA cluster</span>
              </div>
            </div>
          </template>
          <template is="dom-if" if="[[_equals(colorBy, 'op_compatibility')]]">
            <div class="color-text">
              <div class="color-legend-row">
                <tf-graph-icon type="OP" height="16" fill-override="#0f9d58" stroke-override="#ccc"></tf-graph-icon>
                <span class="color-legend-value">Valid Op</span>
              </div>
              <div class="color-legend-row">
                <tf-graph-icon type="OP" height="16" fill-override="#db4437" stroke-override="#ccc"></tf-graph-icon>
                <span class="color-legend-value">Invalid Op</span>
              </div>
            </div>
          </template>
          <template is="dom-if" if="[[_statsNotNull(stats)]]">
            <div class="color-legend-row">
              <tf-graph-icon type="META" height="16" faded></tf-graph-icon>
              <span class="color-legend-value">unused substructure</span>
            </div>
          </template>
        </div>

        <!-- Common legend items -->
        <div>
          <table>
            <tbody>
              <tr>
                <td></td>
                <td>(* = expandable)</td>
              </tr>
              <tr>
                <td>
                  <tf-graph-icon type="META" height="16" fill-override="#d9d9d9" stroke-override="#ccc"></tf-graph-icon>
                </td>
                <td>
                  Namespace<span class="gray">*</span>
                  <div class="legend-clarifier">
                    <span>?</span>
                    <paper-tooltip animation-delay="0" position="right" offset="0">
                      Encapsulates a set of nodes. Namespace is hierarchical and based on scope.
                    </paper-tooltip>
                  </div>
                </td>
              </tr>
              <tr>
                <td>
                  <tf-graph-icon type="OP" height="16"></tf-graph-icon>
                </td>
                <td>
                  OpNode
                  <div class="legend-clarifier">
                    <span>?</span>
                    <paper-tooltip animation-delay="0" position="right" offset="0">
                      Node that performs an operation. These nodes cannot expand.
                    </paper-tooltip>
                  </div>
                </td>
              </tr>
              <tr>
                <td>
                  <tf-graph-icon type="SERIES" height="16"></tf-graph-icon>
                </td>
                <td>
                  Unconnected series<span class="gray">*</span>
                  <div class="legend-clarifier">
                    <span>?</span>
                    <paper-tooltip animation-delay="0" position="right" offset="0">
                      Sequence of numbered nodes that are not connected to each other.
                    </paper-tooltip>
                  </div>
                </td>
              </tr>
              <tr>
                <td>
                  <tf-graph-icon type="SERIES" height="16" vertical></tf-graph-icon>
                </td>
                <td>
                  Connected series<span class="gray">*</span>
                  <div class="legend-clarifier">
                    <span>?</span>
                    <paper-tooltip animation-delay="0" position="right" offset="0">
                      Sequence of numbered nodes that are connected to each other.
                    </paper-tooltip>
                  </div>
                </td>
              </tr>
              <tr>
                <td>
                  <svg class="icon">
                    <circle fill="white" stroke="#848484" cx="10" cy="10" r="5"></circle>
                  </svg>
                </td>
                <td>
                  Constant
                  <div class="legend-clarifier">
                    <span>?</span>
                    <paper-tooltip animation-delay="0" position="right" offset="0">
                      Node that outputs a constant value.
                    </paper-tooltip>
                  </div>
                </td>
              </tr>
              <tr>
                <td>
                  <tf-graph-icon type="SUMMARY" height="20"></tf-graph-icon>
                </td>
                <td>
                  Summary
                  <div class="legend-clarifier">
                    <span>?</span>
                    <paper-tooltip animation-delay="0" position="right" offset="0">
                      Node that collects data for visualization within TensorBoard.
                    </paper-tooltip>
                  </div>
                </td>
              </tr>
              <tr>
                <td>
                  <svg class="icon" height="15px" preserveAspectRatio="xMinYMid meet" viewBox="0 0 15 15">
                    <defs>
                      <marker
                        id="dataflow-arrowhead-legend"
                        fill="#bbb"
                        markerWidth="10"
                        markerHeight="10"
                        refX="9"
                        refY="5"
                        orient="auto-start-reverse"
                      >
                        <path d="M 0,0 L 10,5 L 0,10 C 3,7 3,3 0,0"></path>
                      </marker>
                    </defs>
                    <path
                      marker-end="url(#dataflow-arrowhead-legend)"
                      stroke="#bbb"
                      d="M2 9 l 29 0"
                      stroke-linecap="round"
                    ></path>
                  </svg>
                </td>
                <td>
                  Dataflow edge
                  <div class="legend-clarifier">
                    <span>?</span>
                    <paper-tooltip animation-delay="0" position="right" offset="0">
                      Edge showing the data flow between operations. Edges flow upwards unless arrowheads specify
                      otherwise.
                    </paper-tooltip>
                  </div>
                </td>
              </tr>
              <tr>
                <td>
                  <svg class="icon" height="15px" preserveAspectRatio="xMinYMid meet" viewBox="0 0 15 15">
                    <path stroke="#bbb" d="M2 9 l 29 0" stroke-linecap="round" stroke-dasharray="2, 2"></path>
                  </svg>
                </td>
                <td>
                  Control dependency edge
                  <div class="legend-clarifier">
                    <span>?</span>
                    <paper-tooltip animation-delay="0" position="right" offset="0">
                      Edge showing the control dependency between operations.
                    </paper-tooltip>
                  </div>
                </td>
              </tr>
              <tr>
                <td>
                  <svg class="icon" height="15px" preserveAspectRatio="xMinYMid meet" viewBox="0 0 15 15">
                    <defs>
                      <marker
                        id="reference-arrowhead-legend"
                        fill="#FFB74D"
                        markerWidth="10"
                        markerHeight="10"
                        refX="9"
                        refY="5"
                        orient="auto-start-reverse"
                      >
                        <path d="M 0,0 L 10,5 L 0,10 C 3,7 3,3 0,0"></path>
                      </marker>
                    </defs>
                    <path
                      marker-end="url(#reference-arrowhead-legend)"
                      stroke="#FFB74D"
                      d="M2 9 l 29 0"
                      stroke-linecap="round"
                    ></path>
                  </svg>
                </td>
                <td>
                  Reference edge
                  <div class="legend-clarifier">
                    <span>?</span>
                    <paper-tooltip animation-delay="0" position="right" offset="0">
                      Edge showing that the outgoing operation node can mutate the incoming tensor.
                    </paper-tooltip>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </iron-collapse>
    </div>
  `;
  @property({
    type: Array,
    observer: '_datasetsChanged',
  })
  datasets: any = [];
  @property({
    type: Object,
  })
  colorset;
  @property({
    type: Object,
  })
  matchednodeset: any = [];
  @property({
    type: Object,
  })
  unMatchednodeset: any = [];
  @property({
    type: Object,
  })
  colorSetChanged;
  @property({
    type: Array,
  })
  selectColor: any = [];
  /**
   * @type {tf_graph_render.RenderGraphInfo}
   */
  @property({
    type: Object,
  })
  renderHierarchy: tf_graph_render.RenderGraphInfo;
  /**
   * @type {!Selection}
   */
  @property({
    type: Object,
    notify: true,
    readOnly: true,
    computed:
      '_computeSelection(datasets, _selectedRunIndex, _selectedTagIndex, _selectedGraphType, _selectedBatch, _selectedStep)',
  })
  selection: object;
  @property({
    type: Object,
    notify: true,
  })
  selectedFile: object;
  @property({
    type: Object,
  })
  _selectedColors;
  @property({
    type: Number,
    observer: '_selectedRunIndexChanged',
  })
  _selectedRunIndex: number = 0;
  @property({
    type: Number,
  })
  _selectedBatch: number = -1;
  @property({
    type: Number,
  })
  _selectedStep: number = -1;
  @property({
    type: Boolean,
    notify: true,
  })
  traceInputs: boolean = false;
  @property({
    type: Number,
    observer: '_selectedTagIndexChanged',
  })
  _selectedTagIndex: number = 0;
  /**
   * @type {tf_graph_common.SelectionType}
   */
  @property({
    type: String,
  })
  _selectedGraphType: string = tf_graph_common.SelectionType.OP_GRAPH;
  @property({
    type: String,
    notify: true,
  })
  selectedNode: string;
  selectedNPUNode: string = '';
  selectedBenchNode: string = '';
  selectedMatchedNPUNode: string = '';
  selectedMatchedBenchNode: string = '';
  @property({
    type: Boolean,
  })
  showSessionRunsDropdown: boolean = true;
  @property({
    type: Boolean,
  })
  showUploadButton: boolean = false;
  @property({
    type: Boolean,
  })
  _expanded: boolean = true;
  @property({
    type: Boolean,
  })
  _legendOpened: boolean = true;
  _Colors: boolean = true;
  @property({ type: Object })
  _downloadFilename = 'graph.png';
  menuData: any;
  graphDef: any;
  @property({ type: Object, observer: '_newMenu' })
  microsteps: any;
  steplist: any;
  @property({ type: Object, observer: '_updateColorItems' })
  colors: any;
  @property({ type: Object })
  nodeName: any;
  @property({ type: Object })
  menu: any;
  @property({ type: Object })
  unmatched: any = [];
  NPU_unmatched: any = [];
  Bench_unmatched: any = [];
  NPU_matched: any = [];
  Bench_matched: any = [];
  matched: any = [];
  matchedlist: any = [];
  @property({ type: Object })
  precisionmenu: any = [];
  @property({ type: Number })
  selectedSide: number = 0;
  _selectedNpuMatchMenu: number = -1;
  _selectedBenchMatchMenu: number = -1;
  _selectedUnMatchMenu: number = -1;

  getMenuNodeName() {
    return this.nodeName;
  }
  _showTabContent(buttonText, contentId) {
    // Remove 'active' class from all buttons
    this.shadowRoot?.querySelectorAll('.tab-button').forEach((button) => {
      button.classList.remove('active');
    });

    // Add 'active' class to the clicked button
    const buttons = this.shadowRoot?.querySelectorAll('.tab-button');
    buttons?.forEach((button) => {
      if ((button as HTMLElement).innerHTML === buttonText) {
        button?.classList.add('active');
      }
    });

    // Hide all content
    this.shadowRoot?.querySelectorAll('.tab-content').forEach((content) => {
      content.classList.add('hidden');
    });

    // Show the selected content
    const selectedContent = this.shadowRoot?.getElementById(contentId);
    if (selectedContent) {
      selectedContent.classList.remove('hidden');
    }
  }

  // 使用示例
  _showNodeControls() {
    this._showTabContent('设置', 'nodes-content');
  }

  _showDirectoryStructure() {
    this._showTabContent('目录', 'directory-content');
  }

  _showSearchStructure() {
    this._showTabContent('搜索', 'search-content');
  }

  _showMatch() {
    this._showTabContent('匹配', 'match-content');
  }

  _onGraphTypeChangedByUserGesture() {
    tf_graph_util.notifyDebugEvent({
      actionId: tb_debug.GraphDebugEventId.GRAPH_TYPE_CHANGED,
      eventLabel: this._selectedGraphType,
    });
  }

  _numTags(datasets: Dataset, _selectedRunIndex: number) {
    return this._getTags(datasets, _selectedRunIndex).length;
  }
  _getTags(datasets: Dataset, _selectedRunIndex: number) {
    if (!datasets || !datasets[_selectedRunIndex]) {
      return [];
    }
    return datasets[_selectedRunIndex].tags;
  }
  _fit() {
    this.fire('fit-tap');
  }
  @observe('colorset')
  _observe() {
    if (this.colorset.length != 0) {
      const colorsets = this.colorset;
      for (const item of colorsets) {
        if (item[1].value.length === 0) {
          item[1].value.push('无匹配节点');
        }
      }
      this.colorSetChanged = colorsets;
    } else {
      return;
    }
  }
  @observe('unmatched')
  _observeUnmatchedNode() {
    this.set('NPU_unmatched', this.unmatched[0])
    this.set('Bench_unmatched', this.unmatched[1])
  }
  @observe('matchedlist', 'selection')
  _observeMatchedList() {
    this.set('NPU_matched', [])
    this.set('Bench_matched', [])
    this.set('matched', [])
    if (this.matchedlist) {
      for (const item of this.matchedlist) {
        this.NPU_matched = [...this.NPU_matched, item[0]];
        this.Bench_matched = [...this.Bench_matched, item[1]];
        this.matched = [...this.matched, [item[0], item[1]]];
      }
      this.set('NPU_matched', this.NPU_matched)
      this.set('Bench_matched', this.Bench_matched)
      this.set('matched', this.matched)
    }
  }
  _observePrecsionNode(event) {
    let prefix = '';
    const hasBNode = this.renderHierarchy.renderedOpNames.some((name: string) => name.startsWith('B___'));
    if (hasBNode) {
      prefix = 'N___';
    }
    const node = prefix + event.model.item;
    this.set('selectedNode', node);
  }
  _observeNPUUnMatchedNode(event) {
    let prefix = '';
    const hasBNode = this.renderHierarchy.renderedOpNames.some((name: string) => name.startsWith('B___'));
    if (hasBNode) {
      prefix = 'N___';
    }
    const node = prefix + event.model.item;
    this.set('selectedNPUNode', node);
    this.set('selectedNode', node);
  }
  _observeBenchUnMatchedNode(event) {
    let prefix = '';
    const hasBNode = this.renderHierarchy.renderedOpNames.some((name: string) => name.startsWith('B___'));
    if (hasBNode) {
      prefix = 'B___';
    }
    const node = prefix + event.model.item;
    this.set('selectedBenchNode', node);
    this.set('selectedNode', node);
  }
  _observeNPUMatchedNode(event) {
    let prefix = '';
    const hasBNode = this.renderHierarchy.renderedOpNames.some((name: string) => name.startsWith('B___'));
    if (hasBNode) {
      prefix = 'N___';
    }
    const node = prefix + event.model.item;
    this.set('selectedMatchedNPUNode', node);
    const matched_node = this.findNodeInMatched(node.slice(4), 0)
    if (matched_node) {
      this.set('selectedMatchedBenchNode', `B___${matched_node}`);
    }
    this.set('selectedNode', node);
  }
  _observeBenchMatchedNode(event) {
    let prefix = '';
    const hasBNode = this.renderHierarchy.renderedOpNames.some((name: string) => name.startsWith('B___'));
    if (hasBNode) {
      prefix = 'B___';
    }
    const node = prefix + event.model.item;
    this.set('selectedMatchedBenchNode', node);
    const matched_node = this.findNodeInMatched(node.slice(4), 1)
    if (matched_node) {
      this.set('selectedMatchedNPUNode', `N___${matched_node}`);
    }
    this.set('selectedNode', node);
  }
  findNodeInMatched(node, side) {
    // 遍历 matched 数组
    for (let i = 0; i < this.matched.length; i++) {
      // 获取当前子数组
      const pair = this.matched[i];
      // 确保子数组的长度为 2，防止越界
      if (pair.length >= 2 && pair[side] === node) {
        if (side == 0) {
          return pair[1]; // 返回第二项
        } else {
          return pair[0]; // 返回第一项
        }
      }
    }
    // 如果没找到 node
    return null; // 返回 null 或其他指示未找到的值
  }
  _searchNpu() {
    this.selectedSide = 0;
  }
  _searchBench() {
    this.selectedSide = 1;
  }
  showDynamicDialog(message) {
    // 检查是否已经有显示的对话框，避免重复添加
    let existingDialog = this.shadowRoot?.querySelector('#dynamicDialog');
    if (existingDialog) {
      existingDialog.remove(); // 删除旧的对话框
    }
    // 创建新的对话框
    const dialog = document.createElement('paper-dialog');
    dialog.id = 'dynamicDialog';
    // 添加标题
    const title = document.createElement('h2');
    title.textContent = '提示';
    dialog.appendChild(title);
    // 添加提示内容
    const content = document.createElement('div');
    content.textContent = message;
    dialog.appendChild(content);
    // 添加按钮
    const buttonContainer = document.createElement('div');
    buttonContainer.classList.add('buttons');
    const closeButton = document.createElement('paper-button');
    closeButton.setAttribute('dialog-dismiss', '');
    closeButton.textContent = '关闭';
    buttonContainer.appendChild(closeButton);
    dialog.appendChild(buttonContainer);
    // 添加到 shadow DOM
    this.shadowRoot?.appendChild(dialog);
    // 打开对话框
    dialog.open();
  }

  _handleUnmatchSearch(event) {
    const action = event.target.getAttribute('data-action');
    const menuFirstRow = this.menu[1];
    const selectedNode = this.selectedNode;
    if (this.Bench_unmatched.length === 0) {
      this.showDynamicDialog('标杆侧没有未匹配节点');
      return;
    }
    /* 如果用户没选中节点，默认选中 precisionmenu 的第一个节点，
    获取 selectedNode 在 menuFirstRow 中的索引，不存在则默认选中 precisionmenu 的第一个节点*/
    const startIndex = selectedNode 
    ? menuFirstRow.indexOf(selectedNode.slice(4)) 
    : -1;
    if (!selectedNode || startIndex === -1) {
      this.set('selectedNode', `B___${this.Bench_unmatched[0]}`);
      return;
    }
    const findNextNode = () => {
      if (this.Bench_unmatched.includes(selectedNode)) {
        const currentIndex = this.Bench_unmatched.indexOf(selectedNode);
        if (currentIndex + 1 >= this.Bench_unmatched.length) {
          this.showDynamicDialog('没有下一个未匹配节点');
          return null;
        }
        return this.Bench_unmatched[currentIndex + 1];
      }
      for (let i = startIndex + 1; i < menuFirstRow.length; i++) {
        if (this.Bench_unmatched.includes(menuFirstRow[i])) {
          return menuFirstRow[i];
        }
      }
      this.showDynamicDialog('没有下一个未匹配节点');
      return null;
    };
    const findPreviousNode = () => {
      if (this.Bench_unmatched.includes(selectedNode)) {
        const currentIndex = this.Bench_unmatched.indexOf(selectedNode);
        if (currentIndex === 0) {
          this.showDynamicDialog('没有上一个未匹配节点');
          return null;
        }
        return this.Bench_unmatched[currentIndex - 1];
      }
  
      for (let i = startIndex - 1; i >= 0; i--) {
        if (this.Bench_unmatched.includes(menuFirstRow[i])) {
          return menuFirstRow[i];
        }
      }
      this.showDynamicDialog('没有上一个未匹配节点');
      return null;
    };
    // 执行查找操作
    const nextNode = action === "next" ? findNextNode() : findPreviousNode();
    if (nextNode) {
      this.set('selectedNode', `B___${nextNode}`);
    }
  } 

  _handlePrecisonSearch(event) {
    const action = event.target.getAttribute('data-action');
    const menuFirstRow = this.menu[0];
    const selectedNode = this.selectedNode;
    const hasBNode = this.renderHierarchy.renderedOpNames.some((name: string) => name.startsWith('B___'));
    const showDialog = (message: string) => {
      this.showDynamicDialog(message);
    };
    // 设置 selectedNode 方法封装
    const setDefaultNode = () => {
      const defaultNode = hasBNode ? `N___${this.precisionmenu[0]}` : this.precisionmenu[0];
      this.set('selectedNode', defaultNode);
    };
    // 校验用户是否选择了颜色
    if (this.selectColor.length === 0) {
      showDialog('请选择颜色');
      return;
    }
    // 校验 precisionmenu 是否为空
    if (this.precisionmenu.length === 0) {
      showDialog('选择的颜色没有节点存在');
      return;
    }
    // 如果用户未选中节点，设置默认节点
    if (!selectedNode) {
      setDefaultNode();
      return;
    }
    // 获取 selectedNode 在 menuFirstRow 中的索引
    const slicedNode = hasBNode ? selectedNode.slice(4) : selectedNode;
    const startIndex = menuFirstRow.indexOf(slicedNode);
    // 如果索引无效，设置默认节点
    if (startIndex === -1) {
      setDefaultNode();
      return;
    }
    // 根据操作类型查找下一个或上一个节点
    const findNextNode = () => {
      if (this.precisionmenu.includes(selectedNode)) {
        const currentIndex = this.precisionmenu.indexOf(selectedNode);
        if (currentIndex + 1 >= this.precisionmenu.length) {
          this.showDynamicDialog('没有下一个问题节点');
          return null;
        }
        return this.precisionmenu[currentIndex + 1];
      }
      for (let i = startIndex + 1; i < menuFirstRow.length; i++) {
        if (this.precisionmenu.includes(menuFirstRow[i])) {
          return menuFirstRow[i];
        }
      }
      this.showDynamicDialog('没有下一个问题节点');
      return null;
    };
    const findPreviousNode = () => {
      if (this.precisionmenu.includes(selectedNode)) {
        const currentIndex = this.precisionmenu.indexOf(selectedNode);
        if (currentIndex === 0) {
          this.showDynamicDialog('没有上一个问题节点');
          return null;
        }
        return this.precisionmenu[currentIndex - 1];
      }
  
      for (let i = startIndex - 1; i >= 0; i--) {
        if (this.precisionmenu.includes(menuFirstRow[i])) {
          return menuFirstRow[i];
        }
      }
      this.showDynamicDialog('没有上一个问题节点');
      return null;
    };
    // 执行查找操作
    const nextNode = action === "next" ? findNextNode() : findPreviousNode();
    if (nextNode) {
      if (hasBNode) {
        this.set('selectedNode', `N___${nextNode}`);
      } else {
        this.set('selectedNode', nextNode);
      }
    }
  }
  
  async _handleMatchedNodesClick(this) {
    // 打开弹窗
    if (this.selectedNPUNode == '' || this.selectedBenchNode == '') {
      this.showDynamicDialog('节点不可匹配');
      return;
    }
    const params = new URLSearchParams();
    const run = this.datasets[this._selectedRunIndex].name;
    const tag = this.datasets[this._selectedRunIndex].tags[this._selectedTagIndex].tag;
    params.set('run', run);
    if (tag) params.set('tag', tag);
    params.set('NPU', this.selectedNPUNode);
    params.set('Bench', this.selectedBenchNode);
    const precisionPath = getRouter().pluginRouteForSrc('graph_ascend', '/match', params);
    const precisionStr = await tf_graph_parser.fetchPbTxt(precisionPath); // 获取异步的 ArrayBuffer
    const decoder = new TextDecoder();
    const decodedStr = decoder.decode(precisionStr); // 解码 ArrayBuffer 到字符串
    const dialogMessageMap: { [key: string]: string } = {
      inputshape: '匹配失败，inputshape不匹配',
      outputshape: '匹配失败，outputshape不匹配',
      inputNone: '匹配失败，input中包含None值',
      outputNone: '匹配失败，output中包含None值',
    };
    
    const message = dialogMessageMap[decodedStr];
    if (message) {
      this.showDynamicDialog(message); // 使用动态生成的对话框
    } 
    let resultArray: any[] = [];
    resultArray = JSON.parse(decodedStr) as any[];
    if (resultArray.length != 0) {
      this.push('matchednodeset', resultArray);
      if (this.unMatchednodeset.length != 0) {
        const has = this.unMatchednodeset.indexOf(this.selectedNPUNode);
        if (has !== -1) {
          this.unMatchednodeset = [...this.unMatchednodeset.slice(0, has), ...this.unMatchednodeset.slice(has + 1)];
        }
      }
      tf_graph_node.getMatched(this.matchednodeset);
      tf_node_info.getMatched(this.matchednodeset);
      const index_N = this.NPU_unmatched.indexOf(this.selectedNPUNode.slice(4));
      if (index_N !== -1) {
        this.splice('NPU_unmatched', index_N, 1);
        this.notifyPath('NPU_unmatched');
      }
      const index_B = this.Bench_unmatched.indexOf(this.selectedBenchNode.slice(4));
      if (index_B !== -1) {
        this.splice('Bench_unmatched', index_B, 1);
        this.notifyPath('Bench_unmatched');
      }
      this.set('_selectedNpuMatchMenu', -1)
      this.set('_selectedBenchMatchMenu', -1)
      this.NPU_matched = [...this.NPU_matched, this.selectedNPUNode.slice(4)];
      this.Bench_matched = [...this.Bench_matched, this.selectedBenchNode.slice(4)];
      this.matched = [...this.matched, [this.selectedNPUNode.slice(4), this.selectedBenchNode.slice(4)]];
      this.showDynamicDialog('节点匹配成功');
      this.set('selectedNode', '')
      this.set('selectedNode', this.selectedNPUNode)
      this.selectedNPUNode = '';
      this.selectedBenchNode = '';
    } else {
      this.showDynamicDialog('节点不可匹配');
    }
  }

  async _handleUnMatchedNodesClick(this) {
    // 打开弹窗
    if (this.selectedMatchedNPUNode == '' || this.selectedMatchedBenchNode == '') {
      this.showDynamicDialog('取消匹配失败，请核对选择节点');
      return;
    }
    const existsInMatch = this.matched.some(
      ([NPU_matched, Bench_matched]) =>
        NPU_matched === this.selectedMatchedNPUNode.slice(4) && Bench_matched === this.selectedMatchedBenchNode.slice(4)
    );
    if (!existsInMatch) {
      this.showDynamicDialog('取消匹配失败，请核对选择节点');
      return;
    }
    this.NPU_unmatched.push(this.selectedMatchedNPUNode.slice(4));
    this.NPU_unmatched = [...this.NPU_unmatched];
    this.notifyPath('NPU_unmatched');
    this.Bench_unmatched.push(this.selectedMatchedBenchNode.slice(4));
    this.Bench_unmatched = [...this.Bench_unmatched];
    this.notifyPath('Bench_unmatched');
    const index_N = this.NPU_matched.indexOf(this.selectedMatchedNPUNode.slice(4));
    if (index_N !== -1) {
      this.NPU_matched = [...this.NPU_matched.slice(0, index_N), ...this.NPU_matched.slice(index_N + 1)];
    }
    const index_B = this.Bench_matched.indexOf(this.selectedMatchedBenchNode.slice(4));
    if (index_B !== -1) {
      this.Bench_matched = [...this.Bench_matched.slice(0, index_B), ...this.Bench_matched.slice(index_B + 1)];
    }
    const index_M = this.matched.findIndex(
      (item) => item[0] === this.selectedMatchedNPUNode.slice(4) && item[1] === this.selectedMatchedBenchNode.slice(4)
    );
    if (index_M !== -1) {
      this.matched = [...this.matched.slice(0, index_M), ...this.matched.slice(index_M + 1)];
    }
    const index_U = this.matchednodeset.findIndex((item) => item[0] === this.selectedMatchedNPUNode);
    if (index_U !== -1) {
      this.matchednodeset = [...this.matchednodeset.slice(0, index_U), ...this.matchednodeset.slice(index_U + 1)];
    } else {
      this.unMatchednodeset.push(this.selectedMatchedNPUNode)
    }
    this.set('_selectedUnMatchMenu', -1)
    const params = new URLSearchParams();
    const run = this.datasets[this._selectedRunIndex].name;
    const tag = this.datasets[this._selectedRunIndex].tags[this._selectedTagIndex].tag;
    params.set('run', run);
    if (tag) params.set('tag', tag);
    params.set('NPU', this.selectedMatchedNPUNode);
    params.set('Bench', this.selectedMatchedBenchNode);
    const precisionPath = getRouter().pluginRouteForSrc('graph_ascend', '/unmatch', params);
    const precisionStr = await tf_graph_parser.fetchPbTxt(precisionPath); // 获取异步的 ArrayBuffer
    const decoder = new TextDecoder();
    const decodedStr = decoder.decode(precisionStr); // 解码 ArrayBuffer 到字符串
    tf_graph_node.getMatched(this.matchednodeset);
    tf_node_info.getMatched(this.matchednodeset);
    tf_graph_node.getUnMatched(this.unMatchednodeset);
    tf_node_info.getUnMatched(this.unMatchednodeset);
    this.set('selectedNode', this.selectedMatchedNPUNode)
    this.set('selectedNode', '')
    this.showDynamicDialog('已取消匹配');
  }
  // 写一个如果切换数据清除所有checkbox和所有this.selectColor
  @observe('selection')
  _clearAllToggleCheckbox() {
    this._searchNpu();
    const dropdown = this.$.dropdown as any;
    dropdown.selected = 0;
    const allCheckboxes = this.shadowRoot?.querySelectorAll('paper-checkbox');
    if (allCheckboxes) {
      allCheckboxes.forEach((checkbox) => {
        checkbox.checked = false; // 清空每个 checkbox 的选中状态
      });
    }
    this.selectColor = [];
    this.precisionmenu = [];
  }
  async _toggleCheckbox(this, event) {
    const { batch, step } = this.selection;
    const item = event.model.item;
    const checkbox = this.shadowRoot?.getElementById(`checkbox-${event.model.index}`) as HTMLInputElement;
    const run = this.datasets[this._selectedRunIndex].tags[this._selectedTagIndex].run;
    const tag = this.datasets[this._selectedRunIndex].tags[this._selectedTagIndex].tag;
    this.precisionmenu = [];
    // 更新 selectColor 数组
    if (checkbox && checkbox.checked) {
      this.selectColor.push(item[1].value); // 添加选中的颜色
    } else {
      const index = this.selectColor.findIndex(
        (color) => color[0] === item[1].value[0] && color[1] === item[1].value[1]
      );
      if (index !== -1) {
        this.selectColor.splice(index, 1); // 取消选中的颜色
      }
    }
    // 无selectColor，对应没有选择，全清0
    if (this.selectColor.length == 0) {
      this.precisionmenu = [];
      return;
    }
    const params = new URLSearchParams();
    params.set('precison', this.selectColor.join(','));
    if (run) params.set('run', run);
    if (tag) params.set('tag', tag);
    params.set('batch', String(batch === -1 ? -1 : batch - 1));
    params.set('step', String(step === -1 ? -1 : step - 1));
    const precisionPath = getRouter().pluginRouteForSrc('graph_ascend', '/precision', params);
    try {
      const precisionStr = tf_graph_parser.fetchPbTxt(precisionPath);
      this.precisionmenu = JSON.parse(new TextDecoder().decode(await precisionStr).replace(/'/g, '"')) as object;
    } catch (e) {
      console.error('Parse tooltips failed, please check the format of tooltips in the input vis file');
    }
    // 更新数据绑定
    this.notifyPath(`menu.${event.model.index}.checked`, checkbox.checked);
  }

  download() {
    this.fire('download-image-requested', this._downloadFilename);
  }
  _clearMicroStep(){
    // 也清除一下MicroStep和Step
    this.set('_selectedBatch', -1)
    this.set('_selectedStep', -1)
  }
  computedLength(microsteps) {
    return microsteps.length > 0 ? microsteps.length - 1 : 0;
  }
  _updateFileInput(e: Event) {
    const file = (e.target as HTMLInputElement).files?.[0];
    if (!file) return;
    // Strip off everything before the last "/" and strip off the file
    // extension in order to get the name of the PNG for the graph.
    let filePath = file.name;
    const dotIndex = filePath.lastIndexOf('.');
    if (dotIndex >= 0) {
      filePath = filePath.substring(0, dotIndex);
    }
    const lastSlashIndex = filePath.lastIndexOf('/');
    if (lastSlashIndex >= 0) {
      filePath = filePath.substring(lastSlashIndex + 1);
    }
    this._setDownloadFilename(filePath);
    this.set('selectedFile', e);

    tf_graph_util.notifyDebugEvent({
      actionId: tb_debug.GraphDebugEventId.UPLOADED_GRAPH_FROM_FILESYSTEM,
    });
  }
  _datasetsChanged(newDatasets: Dataset, oldDatasets: Dataset) {
    if (oldDatasets != null) {
      // Select the first dataset by default.
      this._selectedRunIndex = 0;
    }
    this._setDownloadFilename(this.datasets[this._selectedRunIndex]?.name);
  }
  _computeSelection(
    datasets: Dataset,
    _selectedRunIndex: number,
    _selectedTagIndex: number,
    _selectedGraphType: tf_graph_common.SelectionType,
    _selectedBatch: number,
    _selectedStep: number
  ) {
    // _selectedStep = this.steplist[_selectedStep]
    if (!datasets[_selectedRunIndex] || !datasets[_selectedRunIndex].tags[_selectedTagIndex]) {
      return null;
    }
    return {
      run: datasets[_selectedRunIndex].name,
      tag: datasets[_selectedRunIndex].tags[_selectedTagIndex].tag,
      type: _selectedGraphType,
      batch: _selectedBatch,
      step: _selectedStep,
    };
  }
  _selectedRunIndexChanged(runIndex: number) {
    if (!this.datasets) return;
    this._selectedTagIndex = 0;
    this._selectedGraphType = this._getDefaultSelectionType();
    this.traceInputs = false; // Set trace input to off-state.
    this._setDownloadFilename(this.datasets[runIndex]?.name);
  }
  _selectedTagIndexChanged(): void {
    this._selectedGraphType = this._getDefaultSelectionType();
  }
  _getDefaultSelectionType(): tf_graph_common.SelectionType {
    const { datasets, _selectedRunIndex: run, _selectedTagIndex: tag } = this;
    if (!datasets || !datasets[run] || !(datasets[run] as any).tags[tag] || (datasets[run] as any).tags[tag].opGraph) {
      return tf_graph_common.SelectionType.OP_GRAPH;
    }
    const datasetForRun = datasets[run] as any;
    if (datasetForRun.tags[tag].profile) {
      return tf_graph_common.SelectionType.PROFILE;
    }
    if (datasetForRun.tags[tag].conceptualGraph) {
      return tf_graph_common.SelectionType.CONCEPTUAL_GRAPH;
    }
    return tf_graph_common.SelectionType.OP_GRAPH;
  }
  _getFile() {
    (this.$$('#file') as HTMLElement).click();
  }
  _setDownloadFilename(name?: string) {
    this._downloadFilename = (name || 'graph') + '.png';
  }
  _statsNotNull(stats: tf_graph_proto.StepStats) {
    return stats !== null;
  }
  _toggleLegendOpen(): void {
    this.set('_legendOpened', !this._legendOpened);
  }
  _toggleColorsOpen(): void {
    this.set('_Colors', !this._Colors);
  }
  _getToggleLegendIcon(legendOpened: boolean): string {
    // This seems counter-intuitive, but actually makes sense because the
    // expand-more button points downwards, and the expand-less button points
    // upwards. For most collapsibles, this works because the collapsibles
    // expand in the downwards direction. This collapsible expands upwards
    // though, so we reverse the icons.
    return legendOpened ? 'expand-more' : 'expand-less';
  }
  _getSelectionOpGraphDisabled(datasets: Dataset, _selectedRunIndex: number, _selectedTagIndex: number) {
    return (
      !datasets[_selectedRunIndex] ||
      !datasets[_selectedRunIndex].tags[_selectedTagIndex] ||
      !datasets[_selectedRunIndex].tags[_selectedTagIndex].opGraph
    );
  }
  _getSelectionProfileDisabled(datasets: Dataset, _selectedRunIndex: number, _selectedTagIndex: number) {
    return (
      !datasets[_selectedRunIndex] ||
      !datasets[_selectedRunIndex].tags[_selectedTagIndex] ||
      !datasets[_selectedRunIndex].tags[_selectedTagIndex].profile
    );
  }
  _getSelectionConceptualGraphDisabled(datasets: Dataset, _selectedRunIndex: number, _selectedTagIndex: number) {
    return (
      !datasets[_selectedRunIndex] ||
      !datasets[_selectedRunIndex].tags[_selectedTagIndex] ||
      !datasets[_selectedRunIndex].tags[_selectedTagIndex].conceptualGraph
    );
  }
  _getToggleIcon(expanded) {
    return expanded ? 'expand-less' : 'expand-more';
  }
  _toggleExpanded() {
    this._expanded = !this._expanded;
  }
  triggerMenuExpandEvent(newName) {
    const detailsElement = this.shadowRoot?.getElementById(newName) as HTMLDetailsElement;
    if (detailsElement?.open) {
      const event = new CustomEvent('menu-expand-node-changed', {
        detail: { name: newName, open: 'unexpand' },
      });
      document.dispatchEvent(event);
    } else {
      const event = new CustomEvent('menu-expand-node-changed', {
        detail: { name: newName, open: 'expand' },
      });
      document.dispatchEvent(event);
    }
  }
  _getdata(this, event) {
    const { batch, step } = this.selection;
    var nodeName = event.currentTarget.getAttribute('id');
    if (nodeName != 'root') {
      this.triggerMenuExpandEvent(nodeName);
    }
    const run = this.datasets[this._selectedRunIndex].name;
    const tag = this.datasets[this._selectedRunIndex].tags[this._selectedTagIndex].tag;
    const params = new URLSearchParams();
    params.set('run', run);
    if (tag) params.set('tag', tag);
    params.set('node', nodeName);
    params.set('batch', String(batch === -1 ? -1 : batch - 1));
    params.set('step', String(step === -1 ? -1 : step - 1));
    const subnode_list = getRouter().pluginRouteForSrc('graph_ascend', '/subgraph', params);
    fetchPbTxt(subnode_list).then((arrayBuffer: ArrayBuffer) => {
      parseGraphPbTxt(arrayBuffer).then((graphDef) => {
        this.updateGraphData(graphDef, nodeName);
        return graphDef;
      });
    });
  }
  _newMenu() {
    let menubox;
    menubox = this.shadowRoot?.getElementById('menubox');
    menubox.innerHTML = '';
    const summary = document.createElement('summary');
    const detail = document.createElement('details');
    summary.id = 'root';
    summary.textContent = '目录';
    summary.addEventListener('click', this._getdata.bind(this));
    detail.appendChild(summary);
    menubox?.appendChild(detail);
  }
  _updateColorItems() {
    const coloritems = this.shadowRoot?.getElementById('coloritems');
    const tbody = coloritems?.querySelector('tbody');
    if (Object.entries(this.colors).length != 0) {
      if (tbody) {
        tbody.innerHTML = '';
        Object.entries(this.colors).forEach(([color, details]) => {
          let detailsArray: any[] = [];
          detailsArray = [details];
          if (detailsArray) {
            const tr = document.createElement('tr');
            const td = document.createElement('td');
            const div = document.createElement('div');
            div.className = 'rectangle';
            div.style.backgroundColor = color;
            const td2 = document.createElement('td');
            const td3 = document.createElement('td');
            const divInTd3 = document.createElement('div');
            const span = document.createElement('span');
            const paperTooltip = document.createElement('paper-tooltip');
            const divInPaperTooltip = document.createElement('div');
            divInTd3.className = 'legend-clarifier';
            span.textContent = '?';
            paperTooltip.setAttribute('animation-delay', '0');
            paperTooltip.setAttribute('position', 'right');
            paperTooltip.setAttribute('offset', '0');
            divInPaperTooltip.className = 'custom-tooltip';
            divInPaperTooltip.textContent = detailsArray[0].description;
            if (detailsArray[0].value[0] != undefined) {
              td2.textContent = detailsArray[0].value[0] + '-' + detailsArray[0].value[1];
            } else {
              td2.textContent = '无匹配节点';
            }
            tbody.appendChild(tr);
            tr.appendChild(td);
            td.appendChild(div);
            tr.appendChild(td2);
            tr.appendChild(td3);
            td3.appendChild(divInTd3);
            divInTd3.appendChild(span);
            divInTd3.appendChild(paperTooltip);
            paperTooltip.appendChild(divInPaperTooltip);
          }
        });
      }
    } else {
      if (tbody) {
        tbody.innerHTML = '';
        const rows = [
          { color: '#FFFCF3', text: '1-0.8' },
          { color: '#FFEDBE', text: '0.8-0.6' },
          { color: '#FFDC7F', text: '0.6-0.4' },
          { color: '#FFC62E', text: '0.4-0.2' },
          { color: '#ff704d', text: '0.2-0' },
          { color: '#C7C7C7', text: 'Not Connected' },
        ];
        rows.forEach(({ color, text }) => {
          const tr = document.createElement('tr');
          tr.innerHTML = `<td><div class="rectangle" style="background-color: ${color};"></div></td><td>${text}</td>`;
          tbody.appendChild(tr);
        });
      }
      this.colorset = [
        [
          '#FFFCF3',
          {
            description:
              '此节点所有输入输出的统计量相对误差，值越大代表测量值与标杆值的偏差越大，相对误差计算方式：|(测量值-标杆值)/标杆值|',
            value: [0.8, 1],
          },
        ],
        [
          '#FFEDBE',
          {
            description:
              '此节点所有输入输出的统计量相对误差，值越大代表测量值与标杆值的偏差越大，相对误差计算方式：|(测量值-标杆值)/标杆值|',
            value: [0.6, 0.8],
          },
        ],
        [
          '#FFDC7F',
          {
            description:
              '此节点所有输入输出的统计量相对误差，值越大代表测量值与标杆值的偏差越大，相对误差计算方式：|(测量值-标杆值)/标杆值|',
            value: [0.4, 0.6],
          },
        ],
        [
          '#FFC62E',
          {
            description:
              '此节点所有输入输出的统计量相对误差，值越大代表测量值与标杆值的偏差越大，相对误差计算方式：|(测量值-标杆值)/标杆值|',
            value: [0.2, 0.4],
          },
        ],
        [
          '#ff704d',
          {
            description:
              '此节点所有输入输出的统计量相对误差，值越大代表测量值与标杆值的偏差越大，相对误差计算方式：|(测量值-标杆值)/标杆值|',
            value: [0, 0.2],
          },
        ],
        [
          '#C7C7C7',
          {
            description: '对比过程中节点未匹配上',
            value: [],
          },
        ],
      ];
    }
  }
  updateGraphData(graphDef, nodeName) {
    this.graphDef = graphDef;
    let menubox;
    let detailsElement;
    if (nodeName == 'root') {
      menubox = this.shadowRoot?.getElementById('menubox');
      detailsElement = menubox?.querySelector('details');
    } else {
      detailsElement = this.shadowRoot?.getElementById(nodeName);
    }
    this.graphDef.node.forEach((node) => {
      const detail = document.createElement('details');
      const summary = document.createElement('summary');
      let nodeNameWithoutPrefix;
      detail.id = node.name;
      summary.id = node.name;
      if (!this.shadowRoot?.getElementById(node.name)) {
        if (nodeName == 'root' && node.name.substring(0, 4) == 'N___') {
          nodeNameWithoutPrefix = node.name.substring(4) + '(对比)';
        } else if (nodeName == 'root' && node.name.substring(0, 4) == 'B___') {
          nodeNameWithoutPrefix = node.name.substring(4) + '(标杆)';
        } else {
          if (node.name.substring(0, 4) == 'B___' || node.name.substring(0, 4) == 'N___') {
            nodeNameWithoutPrefix = node.name.substring(4);
          } else {
            nodeNameWithoutPrefix = node.name;
          }
        }

        if (node.isLeaf) {
          summary.classList.add('no-arrow');
          detail.style.paddingLeft = '22px';
        } else {
          summary.classList.remove('no-arrow');
        }
        summary.style.backgroundColor = 'white';
        if (Object.keys(this.colors).length == 0) {
          this.colors = {
            '#FFFCF3': {
              value: [0.8, 1],
              description:
                '此节点所有输入输出的统计量相对误差，值越大代表测量值与标杆值的偏差越大，相对误差计算方式：|(测量值-标杆值)/标杆值|',
            },
            '#FFEDBE': {
              value: [0.6, 0.8],
              description:
                '此节点所有输入输出的统计量相对误差，值越大代表测量值与标杆值的偏差越大，相对误差计算方式：|(测量值-标杆值)/标杆值|',
            },
            '#FFDC7F': {
              value: [0.4, 0.6],
              description:
                '此节点所有输入输出的统计量相对误差，值越大代表测量值与标杆值的偏差越大，相对误差计算方式：|(测量值-标杆值)/标杆值|',
            },
            '#FFC62E': {
              value: [0.2, 0.4],
              description:
                '此节点所有输入输出的统计量相对误差，值越大代表测量值与标杆值的偏差越大，相对误差计算方式：|(测量值-标杆值)/标杆值|',
            },
            '#ff704d': {
              value: [0, 0.2],
              description:
                '此节点所有输入输出的统计量相对误差，值越大代表测量值与标杆值的偏差越大，相对误差计算方式：|(测量值-标杆值)/标杆值|',
            },
            '#C7C7C7': {
              value: [],
              description: '对比过程中节点未匹配上',
            },
          };
        }
        for (const [color, details] of Object.entries(this.colors)) {
          let detailsArray: any[] = [];
          detailsArray = [details];
          const [start, end] = detailsArray[0].value;
          if (
            (start == end && node.precision_index == start) ||
            (node.precision_index >= start && node.precision_index < end) ||
            (node.precision_index == end && end == 1)
          ) {
            summary.style.backgroundColor = color;
            break;
          } else {
            summary.style.backgroundColor = '#C7C7C7';
          }
        }
        summary.textContent = nodeNameWithoutPrefix;
        summary.addEventListener('click', this._getdata.bind(this));
        detail.appendChild(summary);
        detailsElement?.appendChild(detail);
      }
    });
  }
}
