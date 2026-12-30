import { createApp } from 'vue'
import { inject } from '@vercel/analytics'
import App from './App.vue'
import './style.css'

createApp(App).mount('#app')

// Counts page visits. Only the live site on Vercel sends them.
if (import.meta.env.PROD) inject()
