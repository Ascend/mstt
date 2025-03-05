import { useI18n } from "hooks"
import { useAtomValue } from "jotai"
import { joinCls } from "libs"
import { modelDataAtom, selectedNodeIdAtom } from "stores"
import Attributes from "./Attributes"
import Divider from "./Divider"
import InputOrOutput from "./InputOrOutput"
import Metadata from "./Metadata"
import PropertiesContext from "./context"

const Properties = () => {
  const model = useAtomValue(modelDataAtom)
  const id = useAtomValue(selectedNodeIdAtom)

  const t = useI18n()

  if (!id) return <></>

  const { nodes, parameters } = model
  const node = nodes[id]
  const attributes = Object.entries(node.attributes)

  const contextValue = { nodes, parameters, t }

  return <PropertiesContext.Provider value={contextValue}>
    <div
      className={joinCls(
        "scrollbar absolute top-16 right-16 z-10 max-h-3/4 w-96 select-none",
        "overflow-x-hidden rounded-xl bg-neutral-100 px-4 py-2.5 dark:bg-dark-light"
      )}
    >
      <Metadata id={id} node={node}/>
      <Divider/>
      <Attributes attributes={attributes}/>
      <InputOrOutput data={node.input}/>
      <InputOrOutput data={node.output} last/>
    </div>
  </PropertiesContext.Provider>
}

export default Properties
