// Colours the editor with the CSS variables from themes.css, so it follows the chosen theme.
import { HighlightStyle, syntaxHighlighting } from '@codemirror/language'
import { EditorView } from '@codemirror/view'
import { tags as t } from '@lezer/highlight'

const look = EditorView.theme(
  {
    '&': { color: 'var(--code)', backgroundColor: 'var(--bg)' },
    '.cm-content': { caretColor: 'var(--cursor)' },
    '.cm-cursor, .cm-dropCursor': { borderLeftColor: 'var(--cursor)' },
    '&.cm-focused > .cm-scroller > .cm-selectionLayer .cm-selectionBackground, .cm-selectionBackground, .cm-content ::selection':
      { backgroundColor: 'var(--selection)' },
    '.cm-activeLine, .cm-activeLineGutter': { backgroundColor: 'var(--active-line)' },
    '.cm-gutters': { backgroundColor: 'var(--bg)', color: 'var(--comment)', border: 'none' },
    '.cm-selectionMatch, &.cm-focused .cm-matchingBracket': { backgroundColor: 'var(--selection)' },
    '.cm-foldPlaceholder': { backgroundColor: 'transparent', border: 'none', color: 'var(--muted)' },
    '.cm-tooltip, .cm-panels': {
      backgroundColor: 'var(--bg-pop)',
      color: 'var(--text)',
      border: '1px solid var(--line)',
    },
    '.cm-tooltip-autocomplete > ul > li[aria-selected]': {
      backgroundColor: 'var(--selection)',
      color: 'var(--text)',
    },
  },
  { dark: true },
)

const highlight = HighlightStyle.define([
  { tag: [t.name, t.propertyName], color: 'var(--name)' },
  { tag: [t.definition(t.name), t.separator, t.punctuation, t.bracket], color: 'var(--code)' },
  { tag: [t.keyword, t.controlKeyword, t.definitionKeyword, t.moduleKeyword], color: 'var(--keyword)', fontWeight: 'var(--keyword-weight)' },
  { tag: [t.function(t.variableName), t.function(t.propertyName), t.function(t.definition(t.variableName))], color: 'var(--function)' },
  { tag: [t.typeName, t.className, t.definition(t.className), t.number, t.self, t.meta], color: 'var(--type)' },
  { tag: [t.operator, t.operatorKeyword, t.escape], color: 'var(--operator)' },
  { tag: [t.bool, t.null, t.atom], color: 'var(--constant)' },
  { tag: [t.string, t.special(t.string)], color: 'var(--string)' },
  { tag: t.comment, color: 'var(--comment)' },
])

export const editorTheme = [look, syntaxHighlighting(highlight)]
