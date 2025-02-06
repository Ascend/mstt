/*
 * @Author: Maaaax majixi1@h-partners.com
 * @Date: 2024-12-30 10:25:14
 * @LastEditors: Maaaax majixi1@h-partners.com
 * @LastEditTime: 2025-02-06 14:15:04
 * @FilePath: \front\src\components\common\Resizer.tsx
 * @Description: 这是默认设置,请设置`customMade`, 打开koroFileHeader查看配置 进行设置: https://github.com/OBKoro1/koro1FileHeader/wiki/%E9%85%8D%E7%BD%AE
 */
/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2024-2024. All rights reserved.
 */

import React, { useRef } from 'react';

export const Resizer = ({ beforeRef, range, style, callback }:
    { beforeRef: React.RefObject<HTMLDivElement>; range: { min: number; max: number }; style?: object; callback?: () => void }): JSX.Element => {
    const resizeRef = useRef<HTMLDivElement>(null);
    let isDrag = false;
    let offsetX: number;
    let oldWidth: number;

    const handleMouseDown = (event: React.MouseEvent<HTMLDivElement, MouseEvent>) => {
        event.preventDefault();
        if (beforeRef.current) {
            oldWidth = parseInt(beforeRef.current.style.width);
        }
        isDrag = true;
        offsetX = event.clientX;
        document.addEventListener('mousemove', handleMouseMove);
        document.addEventListener('mouseup', handleMouseUp);
    };

    const handleMouseMove = (event: MouseEvent) => {
        event.preventDefault();

        if (isDrag && resizeRef.current && beforeRef.current) {
            const moveLen = event.clientX - offsetX;
            const width = oldWidth + moveLen;
            if (width > range.min && width < range.max) {
                beforeRef.current.style.width = `${width}px`;
                if (callback) {
                    callback();
                }
            }
        }
    };

    const handleMouseUp = (event: MouseEvent) => {
        if (event !== undefined) {
            event.preventDefault();
        }
        isDrag = false;
        document.removeEventListener('mousemove', handleMouseMove);
        document.removeEventListener('mouseup', handleMouseUp);
    };

    return <div ref={resizeRef} onMouseDown={handleMouseDown}
        style={{ minWidth: 3, backgroundColor: 'var(--text-color-primary)', cursor: 'w-resize', position: 'relative', zIndex: 10, ...style }}></div>;
};