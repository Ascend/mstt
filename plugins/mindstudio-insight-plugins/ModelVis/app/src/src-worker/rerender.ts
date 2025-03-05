import render from "./render"
import {
    Ctx,
    DPR,
    Height,
    TranslateX,
    TranslateY,
    Width,
    Zoom
} from "./worker"

const rerender = () => {
    Ctx.clearRect(0, 0, Width, Height)
    Ctx.resetTransform()

    Ctx.scale(DPR, DPR)
    Ctx.save()
    Ctx.translate(TranslateX, TranslateY)
    Ctx.scale(Zoom, Zoom)
    render()
    Ctx.restore()
}

export default rerender
