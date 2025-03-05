import { transformCoordinates } from "./libs"
import {
    GraphTheme,
    Height,
    HighlightCtx,
    HighlightTarget,
    Width
} from "./worker"

const highlight = () => {
    if (!HighlightTarget) return

    const { x, y, width, height } = HighlightTarget

    const [x1, y1, width1, height1] = transformCoordinates(x, y, width, height)

    HighlightCtx.clearRect(0, 0, Width, Height)

    HighlightCtx.save()
    HighlightCtx.lineWidth = 8
    HighlightCtx.strokeStyle = GraphTheme === "dark" ? "#FFFFFF22" : "#F12C5F22"
    HighlightCtx.fillStyle = GraphTheme === "dark" ? "#FFFFFF22" : "#9F52E022"
    HighlightCtx.strokeRect(x1, y1, width1, height1)
    HighlightCtx.fillRect(x1, y1, width1, height1)
    HighlightCtx.restore()
}

export default highlight
