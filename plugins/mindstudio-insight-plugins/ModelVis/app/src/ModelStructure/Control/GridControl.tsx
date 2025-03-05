import { useI18n } from "hooks"
import GridIcon from "icons/grid.svg?react"
import { useAtom } from "jotai"
import { gridVisibleAtom } from "stores"
import { Tooltip } from "ui"

const GridControl = () => {
  const [gridVisible, setGridVisible] = useAtom(gridVisibleAtom)

  const toggleGrid = () => setGridVisible(!gridVisible)

  const t = useI18n()

  return <button type="button" onClick={toggleGrid}>
    <Tooltip
      content={t(gridVisible ? "control.hideGrid" : "control.showGrid")}
      className="inline-flex h-full items-center">
      <GridIcon className="h-4 w-h"/>
    </Tooltip>
  </button>
}

export default GridControl
