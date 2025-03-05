import { useAtomValue } from "jotai"
import { Toaster } from "sonner"
import { nodesEdgesAtom } from "stores"
import ModelStructure from "./ModelStructure"
import { Toolbar } from "./features"
import { Loading } from "./ui"
import useMainWindowMessage from "./useMainWindowMessage"
import useWorkerMessage from "./useWorkerMessage"

const App = () => {
    useMainWindowMessage()
    useWorkerMessage()

    const nodesEdges = useAtomValue(nodesEdgesAtom)

    return <div className="flex h-screen w-screen flex-col">
        <Loading/>
        <Toaster position="bottom-right" closeButton richColors/>
        <Toolbar/>
        <div className="flex-1 dark:bg-dark-primary">
            {nodesEdges && <ModelStructure/>}
        </div>
    </div>
}

export default App
