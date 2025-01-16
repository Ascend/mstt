
export type MatchNodeInfo = {
    success: boolean,
    data?: {
        name?: string,
        inputData?: {}
        outputData?: {}
        stackData?: [],
        suggestions?: {}
    },
    error?: string

}