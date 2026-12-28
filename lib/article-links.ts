export type ArticlePart = { text: string; href?: string };

/** Link CMS text to this site without interpreting HTML or accepting arbitrary schemes. */
export function articleParts(text: string, siteUrl: string): ArticlePart[] {
  const origin = new URL(siteUrl).origin;
  const parts: ArticlePart[] = [];
  let position = 0;
  for (const match of text.matchAll(/https?:\/\/[^\s<>]+/g)) {
    const value = match[0].replace(/[.,;!?)\]}]+$/, "");
    let href: string | undefined;
    try {
      const url = new URL(value);
      if (url.origin === origin && !url.username && !url.password)
        href = url.pathname + url.search + url.hash;
    } catch { /* Invalid URLs remain ordinary CMS text. */ }
    if (!href) continue;
    if (match.index > position) parts.push({ text: text.slice(position, match.index) });
    parts.push({ text: value, href });
    position = match.index + value.length;
  }
  if (position < text.length) parts.push({ text: text.slice(position) });
  return parts;
}
