import fs from 'node:fs/promises';
import path from 'node:path';

// Next 16 on Windows can export nested segment files while its browser router
// requests the equivalent dot-separated filename (vercel/next.js#85374).
export function segmentAlias(relative) {
  const parts = relative.split(/[\\/]/);
  const index = parts.findIndex(part => part.startsWith('__next.'));
  if (index < 0 || index === parts.length - 1 || !parts.at(-1).endsWith('.txt')) return null;
  return [...parts.slice(0, index), parts.slice(index).join('.')].join('/');
}

export async function writeSegmentAliases(directory) {
  const entries = await fs.readdir(directory, { recursive: true });
  let count = 0;
  for (const relative of entries) {
    const alias = segmentAlias(relative);
    if (!alias) continue;
    const source = path.join(directory, relative);
    if (!(await fs.stat(source)).isFile()) continue;
    const bytes = await fs.readFile(source);
    const target = path.join(directory, alias);
    const existing = await fs.readFile(target).catch(error => {
      if (error.code !== 'ENOENT') throw error;
      return null;
    });
    if (existing && !existing.equals(bytes)) throw new Error(`Conflicto de segmento estático: ${alias}`);
    if (!existing) await fs.writeFile(target, bytes);
    count++;
  }
  console.log(`Navegación estática: ${count} alias de segmentos verificados.`);
  return count;
}
