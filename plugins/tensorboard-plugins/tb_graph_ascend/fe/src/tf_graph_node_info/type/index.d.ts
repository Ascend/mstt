export type MatchNodeInfo = {
    success: boolean;
    data?: {
        name?: string;
        inputData?: {};
        outputData?: {};
        stackData?: string;
        suggestions?: {};
    };
    error?: string;
};
