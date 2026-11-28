const API_BASE = '/api';

export async function getBuyers() {
  const res = await fetch(`${API_BASE}/buyers`);
  if (!res.ok) throw new Error('Failed to load buyers');
  return res.json();
}

export async function getProducts() {
  const res = await fetch(`${API_BASE}/products`);
  if (!res.ok) throw new Error('Failed to load products');
  return res.json();
}

export async function getDashboard() {
  const res = await fetch(`${API_BASE}/dashboard`);
  if (!res.ok) throw new Error('Failed to load dashboard metrics');
  return res.json();
}

export async function getPastSimulations() {
  const res = await fetch(`${API_BASE}/simulations`);
  if (!res.ok) throw new Error('Failed to load past simulations');
  return res.json();
}

export async function getSimulationDetails(simId) {
  const res = await fetch(`${API_BASE}/simulations/${simId}`);
  if (!res.ok) throw new Error('Failed to load simulation transcript');
  return res.json();
}
