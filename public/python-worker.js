// Runs Python off the main thread, so an infinite loop can't freeze the page.
import { loadPyodide } from './pyodide/pyodide.mjs'

const MAX_CHARS = 100_000
const MAX_WRITES = 5_000

const RUNNER = `
import builtins, linecache, sys, traceback, typing

sys.stdout.reconfigure(line_buffering=True)

def _no_input(prompt=""):
    raise RuntimeError("input() is not supported here. Put your test values in the code.")

builtins.input = _no_input

# LeetCode templates use these without importing them.
TYPING_NAMES = {name: getattr(typing, name) for name in ("List", "Dict", "Set", "Tuple", "Optional")}

def run_user_code(source):
    # Lets tracebacks show the failing line of code.
    linecache.cache["main.py"] = (len(source), None, source.splitlines(True), "main.py")
    try:
        exec(compile(source, "main.py", "exec"), {"__name__": "__main__", **TYPING_NAMES})
        return True
    except SystemExit as error:
        if isinstance(error.code, str):
            print(error.code, file=sys.stderr)
        return error.code in (None, 0)
    except BaseException as error:
        # tb_next hides this runner's own frame.
        traceback.print_exception(error.with_traceback(error.__traceback__.tb_next))
        return False
    finally:
        sys.stdout.flush()
        sys.stderr.flush()

run_user_code
`

let chars = 0
let writes = 0

function send(stream, text) {
  if (!text || chars >= MAX_CHARS || writes >= MAX_WRITES) return
  text = text.slice(0, MAX_CHARS - chars)
  chars += text.length
  writes += 1
  postMessage({ type: 'output', stream, text })
  if (chars >= MAX_CHARS || writes >= MAX_WRITES) {
    postMessage({ type: 'output', stream: 'stderr', text: '\n[Too much output, the rest is hidden]\n' })
  }
}

function writer(stream) {
  const decoder = new TextDecoder()
  return {
    write(bytes) {
      send(stream, decoder.decode(bytes, { stream: true }))
      return bytes.length
    },
  }
}

let runUserCode
let estimateBigO

async function loadEstimator(pyodide) {
  const source = await (await fetch(new URL('./complexity.py', import.meta.url))).text()
  const namespace = pyodide.toPy({ __name__: 'complexity' })
  pyodide.runPython(source, { globals: namespace })
  pyodide.runPython('import json\ndef estimate_json(source): return json.dumps(estimate(source))', { globals: namespace })
  const estimate = namespace.get('estimate_json')
  return (code) => {
    try {
      return JSON.parse(estimate(code))
    } catch (error) {
      console.warn('Could not estimate Big O', error)
      return []
    }
  }
}

try {
  const pyodide = await loadPyodide()
  pyodide.setStdout(writer('stdout'))
  pyodide.setStderr(writer('stderr'))
  runUserCode = pyodide.runPython(RUNNER)
  estimateBigO = await loadEstimator(pyodide)
  postMessage({ type: 'ready', version: pyodide.runPython('sys.version.split()[0]') })
} catch (error) {
  postMessage({ type: 'load-error', message: String(error) })
}

self.onmessage = ({ data }) => {
  chars = 0
  writes = 0
  const start = performance.now()
  try {
    const ok = runUserCode(data.code)
    const ms = performance.now() - start
    postMessage({ type: 'done', ok, ms, bigO: ok ? estimateBigO(data.code) : [] })
  } catch (error) {
    // Python itself crashed; the page starts a new worker.
    postMessage({ type: 'crash', message: String(error) })
  }
}
