import { useAtomValue } from "jotai"
import { useEffect, useRef } from "react"
import { gridVisibleAtom, themeAtom } from "stores"
import type { WindowSize } from "./Responsive"

export const Grid = ({ width, height }: WindowSize) => {
  const ref = useRef<HTMLCanvasElement>(null!)

  const gridVisible = useAtomValue(gridVisibleAtom)

  const theme = useAtomValue(themeAtom)

  useEffect(() => {
    if (!gridVisible || width < 100) return

    const ctx = ref.current.getContext("2d")!
    ctx.scale(devicePixelRatio, devicePixelRatio)

    const color = theme === "dark" ? "#2F2F2F" : "#DDDDDD"
    renderGrid(ctx, width, height, color)

    return () => {
      ctx.clearRect(0, 0, width, height)
      ctx.resetTransform()
    }
  }, [width, height, gridVisible, theme])

  return <canvas
    ref={ref}
    width={width * devicePixelRatio}
    height={height * devicePixelRatio}
    style={{
      width,
      height,
      imageRendering: "pixelated"
    }}
    className="absolute bg-white dark:bg-dark-primary"
  />
}

const SPACING = 30

const renderGrid = (
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  color: string
) => {
  ctx.save()

  const x = Math.floor(height / SPACING)
  const py = height - SPACING * x

  for (let i = 0; i < x; i++) {
    ctx.moveTo(0, SPACING * i - 0.5 + py)
    ctx.lineTo(width, SPACING * i - 0.5 + py)
  }

  const y = Math.floor(width / SPACING)
  const px = width - SPACING * y

  for (let j = 0; j < y; j++) {
    ctx.moveTo(SPACING * j + px, 0)
    ctx.lineTo(SPACING * j + px, height)
  }

  ctx.lineWidth = 1
  ctx.strokeStyle = color
  ctx.stroke()

  ctx.restore()
}
