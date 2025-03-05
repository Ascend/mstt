import { useVisible } from "hooks"
import {
  type HTMLProps,
  type ReactNode,
  useEffect,
  useRef,
  useState
} from "react"
import { createPortal } from "react-dom"

type Props = {
  children: ReactNode
  content: ReactNode
} & HTMLProps<HTMLDivElement>

export const Tooltip = ({ children, content, ...rest }: Props) => {
  const { visible, open, close } = useVisible()
  const [position, setPosition] = useState({ top: 0, left: 0 })

  const triggerRef = useRef<HTMLDivElement>(null!)
  const tooltipRef = useRef<HTMLDivElement>(null!)

  const calculatePosition = () => {
    if (!triggerRef.current || !tooltipRef.current) return

    const triggerRect = triggerRef.current.getBoundingClientRect()
    const tooltipRect = tooltipRef.current.getBoundingClientRect()

    // offset = 16
    let top = triggerRect.top - tooltipRect.height - 8
    let left = triggerRect.left + triggerRect.width / 2 - tooltipRect.width / 2

    if (top < 0) top = triggerRect.bottom + 8
    if (left < 0) left = 8
    if (left + tooltipRect.width > window.innerWidth) left = window.innerWidth - tooltipRect.width - 8

    setPosition({ top, left })
  }

  useEffect(() => {
    if (!visible) return

    calculatePosition()
  }, [visible])

  const tooltip = createPortal(
    <div
      ref={tooltipRef}
      className="tooltip"
      style={{
        position: "absolute",
        top: position.top,
        left: position.left,
        zIndex: 9999
      }}
    >
      {content}
    </div>,
    document.body
  )

  return <>
    <div
      ref={triggerRef}
      onMouseEnter={open}
      onMouseLeave={close}
      {...rest}
    >
      {children}
    </div>

    {visible && tooltip}
  </>
}
