type StringLike = {
    type: "string-like"
    value: string
}

type StringLikeArray = {
    type: "string-like-array"
    value: string[]
}

type TensorVal = {
    type: "tensor-val"
    value: string
}

type TensorVals = {
    type: "tensor-vals"
    value: string[]
}

type TensorsTuple = {
    type: "tensors-tuple"
    value: string[][]
}

type AttrValue =
    | StringLike
    | StringLikeArray
    | TensorVal
    | TensorVals
    | TensorsTuple

type ModelNode = {
    input: string[]
    output: string[]
    opType: string
    attributes: Record<string, AttrValue>
}

type ModelNodes = Record<string, ModelNode>

type ModelParameters = Record<string, string>

type ModelData = {
    name: string
    nodes: ModelNodes
    parameters: ModelParameters
}

type RenderNode = BoundingRect & {
    id: string
    opType: string
    dynamic: boolean
}

type RenderEdge = BoundingRect & {
    source: string
    target: string
    points: Point[]
    path: string
}

type LayoutRet = {
    model: ModelData,
    nodes: RenderNode[]
    edges: RenderEdge[]
}

type NodesEdges = {
    nodes: RenderNode[]
    edges: RenderEdge[]
}

type NodeId = {
    gid: number
    nid: string
}

type SubgraphInstance = {
    node_num: number
    node_ids: NodeId[]
}

type SubgraphRet = {
    total: number
    instances: SubgraphInstance[]
}
