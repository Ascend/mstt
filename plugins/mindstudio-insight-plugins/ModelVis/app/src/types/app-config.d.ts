type Theme = "light" | "dark"

type LangCode = "enUS" | "zhCN"

type LangPart = Record<string, string | LangPart>

type AppLanguage = {
    code: LangCode
    content: LangPart
}
