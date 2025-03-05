import { joinCls } from "libs"
import { Tooltip } from "ui"

type Props = AttrProps<"string-like" | "tensor-val">

const StringLike = ({ name, value }: Props) =>
  <div
    className={joinCls(
      "flex items-center justify-between gap-x-4",
      "rounded-md bg-white px-2 py-1 dark:bg-dark-medium"
    )}>
    <Tooltip content={name} className="w-24 truncate text-left">
      {name}
    </Tooltip>
    <div
      className={joinCls(
        "w-64 truncate rounded-lg bg-cyan-100",
        "px-2 py-1.5 dark:bg-indigo-200"
      )}>{value}</div>
  </div>

export default StringLike
