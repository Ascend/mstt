import { useI18n } from "hooks"
import { useAtom, useAtomValue } from "jotai"
import { dynamicNodesAtom, dynamicVisibleAtom } from "stores"
import { Tooltip } from "ui"
import { workerToggleDynOp } from "worker-apis"
import Divider from "./Divider"

const DynOpMarkControl = () => {
  const [visible, setVisible] = useAtom(dynamicVisibleAtom)
  const nodes = useAtomValue(dynamicNodesAtom)

  const t = useI18n()

  if (!nodes) return <></>

  const i18nKey = visible ? "control.unmarkDynOp" : "control.markDynOp"

  const handleDynOpMark = () => {
    workerToggleDynOp(!visible)
    setVisible(!visible)
  }

  return <>
    <Divider/>
    <button type="button" onClick={handleDynOpMark}>
      <Tooltip
        content={t(i18nKey)}
        className="inline-flex h-full items-center">
        <div className="font-mono opacity-80">ds</div>
      </Tooltip>
    </button>
  </>
}

export default DynOpMarkControl
