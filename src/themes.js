import { ref, watchEffect } from 'vue'
import './themes.css'

const STORAGE_KEY = 'python-sandbox-theme'

export const themes = [
  { id: 'one-dark', label: 'One Dark' },
  { id: 'terminal', label: 'Terminal' },
  { id: 'console', label: 'Console' },
  { id: 'dark', label: 'Dark' },
  { id: 'cyber', label: 'Cyber' },
  { id: 'fall', label: 'Fall' },
  { id: 'light', label: 'Light' },
]

const saved = localStorage.getItem(STORAGE_KEY)
export const theme = ref(themes.some((t) => t.id === saved) ? saved : 'one-dark')

watchEffect(() => {
  document.documentElement.dataset.theme = theme.value
  localStorage.setItem(STORAGE_KEY, theme.value)
})
