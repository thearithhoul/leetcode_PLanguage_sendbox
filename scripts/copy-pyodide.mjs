// Copies the Python runtime out of node_modules so the browser can load it.
import { cpSync, mkdirSync } from 'node:fs'

const from = new URL('../node_modules/pyodide/', import.meta.url)
const to = new URL('../public/pyodide/', import.meta.url)
const files = ['pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide-lock.json']

mkdirSync(to, { recursive: true })
for (const file of files) cpSync(new URL(file, from), new URL(file, to))
