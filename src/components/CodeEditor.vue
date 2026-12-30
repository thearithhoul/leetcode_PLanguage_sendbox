<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { basicSetup } from 'codemirror'
import { EditorView, keymap } from '@codemirror/view'
import { indentWithTab } from '@codemirror/commands'
import { indentUnit } from '@codemirror/language'
import { python } from '@codemirror/lang-python'
import { lintGutter } from '@codemirror/lint'
import { editorTheme } from '../editorTheme'
import { pythonLinter } from '../pythonLinter'

const code = defineModel({ type: String, required: true })
const host = ref(null)
let view

onMounted(() => {
  view = new EditorView({
    parent: host.value,
    doc: code.value,
    extensions: [
      basicSetup,
      keymap.of([indentWithTab]),
      indentUnit.of('    '),
      python(),
      pythonLinter,
      lintGutter(),
      editorTheme,
      EditorView.contentAttributes.of({ 'aria-label': 'Python code' }),
      EditorView.updateListener.of((update) => {
        if (update.docChanged) code.value = update.state.doc.toString()
      }),
    ],
  })
  view.focus()
})

onBeforeUnmount(() => view.destroy())
</script>

<template>
  <div ref="host" class="editor"></div>
</template>
