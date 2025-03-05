import { useAtom, useSetAtom } from "jotai"
import {
    loadingAtom,
    modelDataAtom,
    modelPathAtom,
    nodesEdgesAtom,
} from "stores"
import { toast } from "sonner"

let baseURL: string

export const setBaseURL = (url: string) => {
    const [_, URL] = url.split("://")
    baseURL = `http://${URL}`
}

const importFileReq = async (data: string): Promise<LayoutRet> => {
    const res = await fetch(baseURL + "ModelVisual/Layout", {
        body: data,
        headers: {"Content-Type": "text/plain"},
        method: "POST"
    })

    return res.json()
}

type LayoutNewPath = (path: string | null) => Promise<void>

export const useNewPathForLayout = (): LayoutNewPath => {
    const [modelPath, setModelPath] = useAtom(modelPathAtom)
    const setModelData = useSetAtom(<any>modelDataAtom)
    const setLayoutRet = useSetAtom(<any>nodesEdgesAtom)
    const setLoading = useSetAtom(loadingAtom)

    return async (path: string | null) => {
        if (!path || path === modelPath) return

        setModelPath(path)

        const start = performance.now()
        setLoading(true)
        const {
            model,
            nodes,
            edges
        } = await importFileReq(path)
        setLoading(false)

        if (model) {
            setModelData(model)
            setLayoutRet({ nodes, edges })
        }

        toast.success(`parse + transfer cost ${Math.round(performance.now() - start)}ms`, {
            richColors: true,
            closeButton: true
        })
    }
}
