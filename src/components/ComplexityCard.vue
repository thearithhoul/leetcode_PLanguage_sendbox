<script setup>
defineProps({ rows: { type: Array, required: true } })
defineEmits(['close'])
</script>

<template>
  <aside class="card" aria-label="Big O estimate">
    <header>
      <h3>Big O estimate</h3>
      <button aria-label="Close Big O estimate" @click="$emit('close')">✕</button>
    </header>
    <section v-for="row in rows" :key="row.name">
      <h4>{{ row.name }}</h4>
      <dl>
        <dt>Time</dt>
        <dd><strong>{{ row.time }}</strong> <span class="muted">{{ row.timeWhy }}</span></dd>
        <dt>Space</dt>
        <dd><strong>{{ row.space }}</strong> <span class="muted">{{ row.spaceWhy }}</span></dd>
      </dl>
    </section>
    <p class="muted">n is the input size. Based on code patterns, so it can be wrong.</p>
  </aside>
</template>

<style scoped>
.card {
  position: absolute;
  right: 16px;
  bottom: 16px;
  width: min(340px, calc(100% - 32px));
  max-height: 60%;
  overflow: auto;
  padding: 12px 16px;
  background: var(--bg-bar);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  box-shadow: 0 8px 24px rgb(0 0 0 / 0.35);
}
header { display: flex; align-items: center; justify-content: space-between; }
header button { padding: 2px 8px; border-color: transparent; }
h3 { font-size: 14px; }
h4 { margin-top: 8px; font: 13px var(--mono); }
dl { display: grid; grid-template-columns: auto 1fr; gap: 4px 12px; margin-top: 4px; }
dt { color: var(--muted); }
dd { overflow-wrap: anywhere; }
strong { color: var(--accent); font-family: var(--mono); margin-right: 6px; }
dd span, p { font-size: 12px; }
p { margin-top: 10px; }
</style>
