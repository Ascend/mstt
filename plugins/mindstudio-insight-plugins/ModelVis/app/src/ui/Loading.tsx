import { DotLottieReact } from "@lottiefiles/dotlottie-react"
import { useAtomValue } from "jotai"
import { loadingAtom } from "stores"
import LoadingAnimation from "./loading.lottie"

export const Loading = () => {
  const visible = useAtomValue(loadingAtom)

  if (!visible) return <></>

  return <div
    className="fixed inset-0 z-50 flex items-center justify-center">
    <DotLottieReact
      src={LoadingAnimation}
      loop
      autoplay
      className="absolute z-[100]"
    />
  </div>
}
