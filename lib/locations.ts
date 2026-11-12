import type { Branch } from "../types/content";

export function parseLocations(value: unknown): Branch[] | null {
  if (!Array.isArray(value)) return null;
  const ids = new Set<string>();
  for (const item of value) {
    if (!item || typeof item !== 'object') return null;
    const branch = item as Branch;
    if (typeof branch.id !== 'string' || !/^[a-zA-Z0-9_-]+$/.test(branch.id) || ids.has(branch.id)) return null;
    ids.add(branch.id);
    if (typeof branch.nombre !== 'string' || !branch.nombre.trim() || typeof branch.region !== 'string' || !['principal','sucursal','almacen','construccion'].includes(branch.tipo)) return null;
    for (const key of ['nombreCorto','direccion','descripcion','telefono','horario','videoUrl'] as const) if (branch[key] !== undefined && typeof branch[key] !== 'string') return null;
    if (branch.coordinates !== null && (!Array.isArray(branch.coordinates) || branch.coordinates.length !== 2 || !branch.coordinates.every(Number.isFinite) || branch.coordinates[0] < -82 || branch.coordinates[0] > -68 || branch.coordinates[1] < -19 || branch.coordinates[1] > 1)) return null;
  }
  if (value.filter(branch => branch.tipo === 'principal').length > 1) return null;
  return value;
}

export function locationsEndpoint(value: unknown, pageOrigin: string) {
  if (typeof value !== 'string' || !value.trim()) return '';
  try {
    const url = new URL(value), page = new URL(pageOrigin);
    const local = (host: string) => ['localhost','127.0.0.1','[::1]'].includes(host);
    if (url.username || url.password || url.pathname !== '/' || url.search || url.hash) return '';
    if (url.protocol !== 'https:' && !(url.protocol === 'http:' && local(url.hostname) && local(page.hostname))) return '';
    return `${url.origin}/api/locations/`;
  } catch { return ''; }
}

export function branchName(branch: Branch) { return branch.nombreCorto || branch.nombre; }
export function safeVideoUrl(value?: string) {
  try { const url = new URL(value || ''); return url.protocol === 'https:' && !url.username && !url.password ? url.href : ''; }
  catch { return ''; }
}
