// Copyright (c) 2025, Huawei Technologies Co., Ltd.
// All rights reserved.
//
// Licensed under the Apache License, Version 2.0  (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
// http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

/**
 * ## Note
 *
 * There are several points in the current implementation that need to be changed:
 * 1. **Edge Calculation**: Edges are currently calculated from nodes within this worker.
 *   This step should be moved to the backend to reduce communication costs.
 *   The cost of running this in `JavaScript` should be lower than the communication overhead.
 * 2. **Modified Dagre**: The modified version of `Dagre` has not been fully tested.
 *   We are currently using a version modified by `Netron`.
 *   The quality of their modified version is very poor. The core changes include:
 *    - Replacing objects with ES6 `Map`.
 *    - Replacing lodash with `ES6` syntax.
 *    - Replacing `recursive` with `stack`.
 *
 * The final benchmark test shows a performance improvement up to `10x`.
 */

import { layoutAlg } from "./alg"

type Payload = {
	nodes: Record<string, IRNode>
}

self.onmessage = async (event: MessageEvent<Payload>) => {
	const { nodes: rawNodes } = event.data

	const { nodes, edges } = preProcessNodes(rawNodes)

	layoutAlg(nodes, edges, { ranksep: 5, edgesep: 2, nodesep: 5 }, {})

	const layoutResult = calculateLayoutResult(nodes)

	self.postMessage(layoutResult)
}

const preProcessNodes = (rawNodes: Record<string, IRNode>) => {
	const nodes = []
	const edges = []

	for (const [name, node] of Object.entries(rawNodes)) {
		nodes.push({
			v: name,
			width: 14,
			height: 4,
			op_type: node.opType,
			parent: null
		})

		for (const input of node.input) {
			if (rawNodes[input]) {
				edges.push({
					v: input,
					w: name,
					minlen: 1,
					weight: 1,
					width: 0,
					height: 0,
					labeloffset: 0,
					labelpos: "r"
				})
			}
		}
	}

	return { nodes, edges }
}

const calculateLayoutResult = (processedNodes: RenderNode[]): LayoutResult => {
	let maxX = 0
	let maxY = 0

	const nodes = processedNodes.map(node => {
		const { x, y, width, height, opType } = node

		maxX = Math.max(maxX, x! - width / 2)
		maxY = Math.max(maxY, y! - height / 2)

		return {
			id: (<any>node).v,
			opType,
			x: x!,
			y: y!,
			width,
			height
		}
	})

	return { nodes, edges: [], maxX, maxY }
}
