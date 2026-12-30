// Checks the code as you type with Ruff and underlines the problems.
import { linter } from '@codemirror/lint'
import wasmUrl from '@astral-sh/ruff-wasm-web/ruff_wasm_bg.wasm?url'

const SETTINGS = {
  'target-version': 'py314',
  // LeetCode templates use these without importing them. The runner provides them too.
  builtins: ['List', 'Dict', 'Set', 'Tuple', 'Optional'],
  lint: { select: ['F'] }, // F = real mistakes, not style opinions
}

let workspace

function loadWorkspace() {
  workspace ??= import('@astral-sh/ruff-wasm-web').then(async (ruff) => {
    await ruff.default({ module_or_path: wasmUrl })
    return new ruff.Workspace(SETTINGS, ruff.PositionEncoding.Utf16)
  })
  return workspace
}

// Unused or redefined names still run, so they are only warnings.
const WARNINGS = /^F(4|54|811|841|842)/

// A missing ":" or ")" is reported on blank space. Underline the word before it so it's visible.
function visibleRange(text, from, to) {
  if (text.slice(from, to).trim()) return { from, to }
  const before = text.slice(0, from).trimEnd()
  const word = before.match(/\w+$|\S$/)?.[0] ?? ''
  return { from: before.length - word.length, to: before.length }
}

export const pythonLinter = linter(
  async (view) => {
    const { doc } = view.state
    const toOffset = ({ row, column }) => {
      const line = doc.line(Math.min(Math.max(row, 1), doc.lines))
      return Math.min(line.from + column - 1, line.to)
    }
    const text = doc.toString()
    const problems = (await loadWorkspace()).check(text)
    return problems.map(({ code, message, start_location, end_location }) => ({
      ...visibleRange(text, toOffset(start_location), toOffset(end_location)),
      severity: WARNINGS.test(code) ? 'warning' : 'error',
      message,
    }))
  },
  { delay: 400 },
)
