import { type StartAnimFunc, useAnimatedTranslate, useI18n } from "hooks"
import { useAtomValue } from "jotai"
import { joinCls } from "libs"
import { dynamicNodesAtom, dynamicVisibleAtom } from "stores"
import { workerHighlight } from "worker-apis"

const DynamicNodesBrowser = () => {
  const visible = useAtomValue(dynamicVisibleAtom)
  const nodes = useAtomValue(dynamicNodesAtom)

  const t = useI18n()

  const startAnimation = useAnimatedTranslate()

  if (!visible) return <></>

  return <div className={joinCls(
    "scrollbar absolute top-16 left-16 z-10 max-h-3/4 max-w-96",
    "flex select-none flex-col gap-y-2 overflow-x-hidden rounded-xl",
    "bg-neutral-100 px-4 py-2.5 dark:bg-dark-light"
  )}>
    <h2 className="text-center font-medium">{t("dynamicNodes")}</h2>
    {nodes?.map(node =>
      <DynamicNodeCandidate
        key={node.id} node={node}
        startAnimation={startAnimation}
      />
    )}
  </div>
}

type Props = {
  node: RenderNode
  startAnimation: StartAnimFunc
}

const DynamicNodeCandidate = ({ node, startAnimation }: Props) => {
  const { id, opType, x, y, width, height } = node

  const handleClick = () => {
    startAnimation({
      x: innerWidth / 2 - x - width / 2,
      y: innerHeight / 2 - y - height / 2
    }, 500)
    workerHighlight(node)
  }

  return <button
    type="button"
    className="rounded-sm bg-white px-2 py-1 dark:bg-dark-medium"
    onClick={handleClick}
  >
    {`${opType}(${id})`}
  </button>
}

export default DynamicNodesBrowser
