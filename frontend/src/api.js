const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export async function fetchScores(weights = {}, sector = '') {
  const params = new URLSearchParams();
  if (weights.w1 !== undefined) params.set('w1', weights.w1);
  if (weights.w2 !== undefined) params.set('w2', weights.w2);
  if (weights.w3 !== undefined) params.set('w3', weights.w3);
  if (weights.w4 !== undefined) params.set('w4', weights.w4);
  if (weights.w5 !== undefined) params.set('w5', weights.w5);
  if (sector) params.set('sector', sector);

  const res = await fetch(`${API_BASE}/api/scores?${params}`);
  if (!res.ok) throw new Error('Failed to fetch scores');
  return res.json();
}

export async function fetchUniverse() {
  const res = await fetch(`${API_BASE}/api/universe`);
  if (!res.ok) throw new Error('Failed to fetch universe');
  return res.json();
}

export async function fetchStockDetail(ticker) {
  const res = await fetch(`${API_BASE}/api/stock/${ticker}`);
  if (!res.ok) throw new Error(`Failed to fetch detail for ${ticker}`);
  return res.json();
}

export async function refreshData() {
  const res = await fetch(`${API_BASE}/api/refresh`);
  if (!res.ok) throw new Error('Failed to refresh data');
  return res.json();
}
