<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import CodeEditor from './components/CodeEditor.vue'
import ComplexityCard from './components/ComplexityCard.vue'
import { usePython } from './composables/usePython'
import { starterCode } from './starter'
import { theme, themes } from './themes'

const STORAGE_KEY = 'python-sandbox-code'

const code = ref(localStorage.getItem(STORAGE_KEY) ?? starterCode)
watch(code, (value) => localStorage.setItem(STORAGE_KEY, value))

const { status, version, output, result, bigO, run, stop, clear } = usePython()

const shortcut = navigator.platform.startsWith('Mac') ? '⌘ Enter' : 'Ctrl Enter'

const statusText = computed(() => {
  if (status.value === 'loading') return 'Loading Python…'
  if (status.value === 'running') return 'Running…'
  if (status.value === 'failed') return 'Python failed to load'
  return `Python ${version.value}`
})

const placeholder = computed(() => {
  if (status.value === 'running') return ''
  return result.value ? 'No output. Use print() to see a value.' : 'Run your code to see the output here.'
})

function onKeydown(event) {
  if (event.key !== 'Enter' || !(event.metaKey || event.ctrlKey)) return
  event.preventDefault()
  event.stopPropagation()
  run(code.value)
}

// Capture phase: runs before the editor, which would insert a new line.
onMounted(() => window.addEventListener('keydown', onKeydown, true))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown, true))
</script>

<template>
  <main class="sandbox">
    <section class="pane" aria-label="Editor">
      <header class="bar">
        <h1>main.py</h1>
        <span class="muted" role="status">{{ statusText }}</span>
        <button v-if="status === 'running'" class="stop" @click="stop">Stop</button>
        <button v-else class="run" :disabled="status !== 'ready'" @click="run(code)">
          Run <kbd>{{ shortcut }}</kbd>
        </button>
      </header>
      <CodeEditor v-model="code" />
    </section>

    <section class="pane" aria-label="Output">
      <header class="bar">
        <h2>Output</h2>
        <span v-if="result" :class="result.ok ? 'ok' : 'error'" role="status">{{ result.label }}</span>
        <select v-model="theme" aria-label="Theme">
          <option v-for="t in themes" :key="t.id" :value="t.id">{{ t.label }}</option>
        </select>
        <button :disabled="!result || status === 'running'" @click="clear">Clear</button>
      </header>
      <pre v-if="output.length" class="output" :class="{ 'has-card': bigO.length }" tabindex="0"><span
        v-for="(chunk, i) in output" :key="i" :class="{ error: chunk.stream === 'stderr' }"
      >{{ chunk.text }}</span></pre>
      <p v-else class="output muted">{{ placeholder }}</p>
      <ComplexityCard v-if="bigO.length" :rows="bigO" @close="bigO = []" />
    </section>
  </main>
</template>
