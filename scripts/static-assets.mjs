export const mediaPattern = /\/cms-media\/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})(?:\/)?/gi;

export function collectMedia(value, result = new Set()) {
  if (typeof value === 'string') {
    for (const match of value.matchAll(mediaPattern)) result.add(match[1].toLowerCase());
  } else if (Array.isArray(value)) value.forEach(item => collectMedia(item, result));
  else if (value && typeof value === 'object') Object.values(value).forEach(item => collectMedia(item, result));
  return result;
}

export function mapMedia(value, replacements) {
  if (typeof value === 'string') return value.replace(mediaPattern, (original, id) => replacements[id.toLowerCase()] || original);
  if (Array.isArray(value)) return value.map(item => mapMedia(item, replacements));
  if (value && typeof value === 'object') return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, mapMedia(item, replacements)]));
  return value;
}

export function assetExtension(bytes, contentType) {
  const type = contentType.split(';')[0].trim().toLowerCase();
  if (type === 'image/webp' && bytes.toString('ascii', 0, 4) === 'RIFF' && bytes.toString('ascii', 8, 12) === 'WEBP') return 'webp';
  if (type === 'image/png' && bytes.subarray(0, 8).equals(Buffer.from([137,80,78,71,13,10,26,10]))) return 'png';
  if (type === 'image/jpeg' && bytes[0] === 255 && bytes[1] === 216 && bytes[2] === 255) return 'jpg';
  if (type === 'application/pdf' && bytes.toString('ascii', 0, 5) === '%PDF-') return 'pdf';
  throw new Error('Archivo público vacío, dañado o con un formato no permitido.');
}

export function validSnapshot(data) {
  return data && typeof data === 'object' && data.site && typeof data.site.name === 'string' &&
    ['products','brands','categories','services','articles','events','campaigns','locations'].every(key => Array.isArray(data[key]));
}
