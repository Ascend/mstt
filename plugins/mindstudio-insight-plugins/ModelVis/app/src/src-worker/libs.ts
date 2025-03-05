import { TranslateX, TranslateY, Zoom } from "./worker"

export const getNodeBounds = ({ x, y, width, height }: BoundingRect) => [
    x,
    x + width,
    y,
    y + height
]

/**
 * Adjusts the node coordinates to account for canvas translation and scaling.
 *
 * Since drawing on a canvas may involve translation (translate) and scaling (zoom) transformations,
 * mouse event coordinates are relative to the original coordinate system of the canvas element.
 * This function is used to convert node coordinates to their adjusted positions after applying translation and scaling.
 *
 * @returns Returns adjusted `[x0, y0, width, height]`.
 */
export const transformCoordinates = (
    x: number,
    y: number,
    width: number,
    height: number,
) =>
    [
        x * Zoom + TranslateX,
        y * Zoom + TranslateY,
        width * Zoom,
        height * Zoom
    ] as const
