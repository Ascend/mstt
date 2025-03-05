import type { RsbuildPlugin } from "@rsbuild/core"

const PLUGIN_NAME = "JoinClsPlugin"

const pluginJoinCls = (): RsbuildPlugin => ({
    name: PLUGIN_NAME,

    setup(api) {
        api.transform(
            { test: /\.tsx$/ },
            ({ code }) => code.replace(
                /joinCls\(([^)]+)\)/g,
                (_, args: string) => {
                    const cleaned = args
                        .split(",")
                        .map(arg => {
                            const trimmed = arg.trim()
                            if (/^["'`]/.test(trimmed)) return trimmed.slice(1, -1)
                            return trimmed
                        })
                        .join(" ")
                        .replace(/\s+/g, " ")

                    return `"${cleaned}"`
                }))
    }
})

export default pluginJoinCls
