// Paste in a logged-in n8n tab (DevTools console or the agent's JS tool). Returns executions per IST day per workflow.
(async () => {
  const h = { 'browser-id': localStorage.getItem('n8n-browserId') };
  const wf = (await fetch('/rest/workflows', { headers: h }).then(r => r.json())).data;
  const names = {}; wf.forEach(w => names[w.id] = w.name);
  let all = [], cur = null;
  for (let i = 0; i < 50; i++) {
    const r = (await fetch('/rest/executions?limit=100' + (cur ? '&cursor=' + encodeURIComponent(cur) : ''), { headers: h }).then(r => r.json())).data;
    all = all.concat(r.results); cur = r.nextCursor; if (!cur || !r.results.length) break;
  }
  const agg = {};
  for (const e of all) {
    const d = new Date(new Date(e.startedAt).getTime() + 5.5 * 3600e3).toISOString().slice(0, 10);
    const k = d + '|' + (names[e.workflowId] || e.workflowId); agg[k] = (agg[k] || 0) + 1;
  }
  return agg;
})();
