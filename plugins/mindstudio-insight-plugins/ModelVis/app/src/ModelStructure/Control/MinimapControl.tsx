import { useI18n } from "hooks"
import MinimapIcon from "icons/minimap.svg?react"
import { Tooltip } from "ui"

const MinimapControl = () => {
  const t = useI18n()

  return <button type="button">
    <Tooltip content={t("control.showMinimap")}
             className="inline-flex h-full items-center">
      <MinimapIcon className="mb-0.5 h-4.5 w-4.5"/>
    </Tooltip>
  </button>
}

export default MinimapControl
