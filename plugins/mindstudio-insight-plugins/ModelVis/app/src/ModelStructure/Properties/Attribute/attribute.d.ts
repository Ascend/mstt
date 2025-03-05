type AttrMap = {
    [K in AttrValue["type"]]: Extract<AttrValue, { type: K }>
}

type AttrProps<T extends AttrValue["type"]> = {
    name: string
    value: AttrMap[T]["value"]
}
