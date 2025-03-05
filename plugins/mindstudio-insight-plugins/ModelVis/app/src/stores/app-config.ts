import { atom } from "jotai"
import en from "locales/enUS.json"

let initTheme: Theme
const classList = document.documentElement.classList
const systemPreferredDark = window.matchMedia("(prefers-color-scheme: dark)").matches
const storedTheme = localStorage.getItem("theme")

if (storedTheme === "dark" || systemPreferredDark) {
    classList.add("dark")
    initTheme = "dark"
} else initTheme = "light"

export const themeAtom = atom<Theme>(initTheme)

export const LangStore: Map<LangCode, LangPart> = new Map()
LangStore.set("enUS", en)

export const langAtom = atom<AppLanguage>({
    code: "enUS",
    content: en
})

export const loadingAtom = atom<boolean>(false)
