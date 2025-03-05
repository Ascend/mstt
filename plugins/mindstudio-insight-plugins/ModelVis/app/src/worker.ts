/**
 * ## Note
 * These two lines of code should be placed in a separate file.
 * Otherwise, at least in the development environment, when the software window regains focus,
 * a new worker may be created, causing the interaction between the main thread and the worker to fail.
 */
const WebWorker = new Worker(new URL("src-worker/worker.ts", import.meta.url))

export default WebWorker
