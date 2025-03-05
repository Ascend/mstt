import { createContext } from "react"
import type { I18nFunc } from "hooks"

type NodesParametersT = {
    nodes: ModelNodes
    parameters: ModelParameters
    t: I18nFunc
}

const PropertiesContext = createContext<NodesParametersT>(null!)

export default PropertiesContext
