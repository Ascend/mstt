import { useAtom, useAtomValue } from "jotai"
import { LangStore, langAtom } from "stores"

export const useLanguage = () => {
    const [language, setLang] = useAtom(langAtom)

    const setLanguage = async (code: LangCode) => {
        let content: LangPart | undefined = LangStore.get(code)
        if (!content) {
            content = await import(`locales/${code}.json`)
            LangStore.set(code, content)
        }
        setLang({ code, content })
        localStorage.setItem("lang", code)
    }

    return [language, setLanguage] as const
}

/**
 * Because the translation rate of all languages is 100%,
 * it is guaranteed that the locale string will be returned.
 */
const findPartForData = (contents: LangPart, parts: string[]): string => {
    let localed: LangPart | string = contents

    for (const part of parts) localed = localed?.[part]

    return localed
}

export type I18nFunc = (path: string) => string

export const useI18n = (): I18nFunc => {
    const language = useAtomValue(langAtom)

    return (path: string) => {
        const parts = path.split(".")
        return findPartForData(language.content, parts)
    }
}
