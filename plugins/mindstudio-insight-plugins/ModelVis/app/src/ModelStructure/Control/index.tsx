import { joinCls } from "libs"
import Divider from "./Divider"
import DynOpMarkControl from "./DynOpMarkControl"
import GridControl from "./GridControl"
import MinimapControl from "./MinimapControl"
import SubgraphControl from "./SubgraphControl"
import { TranslateControl, ZoomControl } from "./TransformControl"

const Control = () => <div
  className={joinCls(
    "absolute bottom-8 left-16 z-50 px-4 py-2.5",
    "grid select-none gap-x-2 rounded-xl",
    "auto-cols-min grid-flow-col content-center",
    "bg-neutral-100 dark:bg-dark-light"
  )}
>
  <MinimapControl/>
  <GridControl/>
  <Divider/>
  <ZoomControl/>
  <Divider/>
  <TranslateControl/>
  <SubgraphControl/>
  <DynOpMarkControl/>
</div>

export default Control
