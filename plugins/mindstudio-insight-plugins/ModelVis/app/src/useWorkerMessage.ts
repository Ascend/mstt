import { useSetAtom } from "jotai"
import { dynamicNodesAtom, searchResultAtom, selectedNodeIdAtom } from "./stores"
import WebWorker from "./worker"

const useWorkerMessage = () => {
    const setSelectedNodeId = useSetAtom(selectedNodeIdAtom)
    const setSearchResult = useSetAtom(searchResultAtom)
    const setDynamicNodes = useSetAtom(dynamicNodesAtom)

    WebWorker.onmessage = ({ data: payload }) => {
        switch (payload.type) {
            case "search/ret":
                setSearchResult(payload.nodes)
                break

            case "hit-test/ret":
                setSelectedNodeId(payload.id)
                break

            case "dynamic-nodes":
                setDynamicNodes(payload.dynamicNodes)
                break
        }
    }
}

export default useWorkerMessage
