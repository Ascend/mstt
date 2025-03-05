import { useSetAtom } from "jotai"
import { themeAtom } from "stores"
import { setBaseURL, useCleanup, useLanguage, useNewPathForLayout } from "hooks"
import { useEffect } from "react"

const useMainWindowMessage = () => {
    const setTheme = useSetAtom(themeAtom)
    const [_, setLanguage] = useLanguage()
    const importFile = useNewPathForLayout()
    const cleanup = useCleanup()

    useEffect(() => {
        window.parent.postMessage({ event: "pluginMounted" }, "*")
    }, [])

    window.onmessage = async ({ data: raw }: MessageEvent<any>) => {
        const { target, event, data, body } = typeof raw === "string" ? JSON.parse(raw) : raw
        if (target !== "plugin") return

        switch (event) {
            case "wakeupPlugin":
                setBaseURL(data.url)
                window.parent.postMessage({ event: "getLanguage" }, "*")
                window.parent.postMessage({ event: "getTheme" }, "*")
                break
            case "switchLanguage":
                await setLanguage(body.lang)
                break
            case "setTheme":
                setTheme(body.isDark ? "dark" : "light")
                document.documentElement.classList.toggle("dark", body.isDark)
                break
            case "remote/import":
                await importFile(body.dataSource.projectName)
                break
            case "remote/remove":
            case "remote/reset":
                cleanup()
                break
            default:
                break
        }
    }
}

export default useMainWindowMessage
