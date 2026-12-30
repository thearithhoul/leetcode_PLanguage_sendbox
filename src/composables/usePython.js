import { onBeforeUnmount, ref } from 'vue'

export function usePython() {
  const status = ref('loading') // loading | ready | running | failed
  const version = ref('')
  const output = ref([]) // [{ stream, text }]
  const result = ref(null) // { ok, label }
  const bigO = ref([]) // [{ name, time, timeWhy, space, spaceWhy }]
  let worker

  function print(stream, text) {
    const last = output.value.at(-1)
    if (last?.stream === stream) last.text += text
    else output.value.push({ stream, text })
  }

  function start() {
    status.value = 'loading'
    worker = new Worker(`${import.meta.env.BASE_URL}python-worker.js`, { type: 'module' })
    worker.onmessage = ({ data }) => handle(data)
    worker.onerror = (event) => handle({ type: 'load-error', message: event.message || 'Worker failed to start' })
  }

  function restart() {
    worker.terminate()
    start()
  }

  function handle(message) {
    switch (message.type) {
      case 'ready':
        version.value = message.version
        status.value = 'ready'
        break
      case 'output':
        print(message.stream, message.text)
        break
      case 'done':
        result.value = { ok: message.ok, label: `${message.ok ? 'Finished' : 'Error'} in ${message.ms.toFixed(0)} ms` }
        bigO.value = message.bigO
        status.value = 'ready'
        break
      case 'crash':
        print('stderr', `Python crashed: ${message.message}\n`)
        result.value = { ok: false, label: 'Crashed' }
        restart()
        break
      case 'load-error':
        print('stderr', `Could not load Python: ${message.message}\n`)
        status.value = 'failed'
        break
    }
  }

  function clear() {
    output.value = []
    result.value = null
    bigO.value = []
  }

  function run(code) {
    if (status.value !== 'ready') return
    clear()
    status.value = 'running'
    worker.postMessage({ code })
  }

  function stop() {
    if (status.value !== 'running') return
    result.value = { ok: false, label: 'Stopped' }
    restart()
  }

  start()
  onBeforeUnmount(() => worker.terminate())

  return { status, version, output, result, bigO, run, stop, clear }
}
