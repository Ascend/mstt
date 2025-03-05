import { useSetAtom } from "jotai"
import { modelDataAtom, modelPathAtom, nodesEdgesAtom } from "stores"
import { workerCleanUp } from "worker-apis"

export const useCleanup = () => {
    const setModelPath = useSetAtom(modelPathAtom)
    const setModelData = useSetAtom(modelDataAtom as any)
    const setNodesEdges = useSetAtom(nodesEdgesAtom as any)

    return () => {
        workerCleanUp()

        setModelData(null)
        setNodesEdges(null)
        setModelPath(null)
    }
}
