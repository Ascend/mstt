import { defineConfig } from "@rsbuild/core"
import { pluginReact } from "@rsbuild/plugin-react"
import { pluginSvgr } from "@rsbuild/plugin-svgr"
import pluginJoinCls from "./joinClsPlugin"

export default defineConfig({
    plugins: [pluginJoinCls(), pluginReact(), pluginSvgr()],
    tools: {
        rspack(_, { addRules }) {
            addRules([
                {
                    test: /\.lottie$/,
                    type: "asset/resource"
                }
            ])
        },
        postcss: (_, { addPlugins }) => {
            addPlugins(require("@tailwindcss/postcss"))
        }
    },
    output: {
        assetPrefix: "./"
    }
})
