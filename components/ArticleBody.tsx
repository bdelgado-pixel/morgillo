import Link from "next/link";
import { articleParts } from "@/lib/article-links";

export default function ArticleBody({ body, siteUrl }: { body: string; siteUrl: string }) {
  return <>{body.split(/\n\s*\n/).filter(Boolean).map((paragraph, index) =>
    <p key={index} style={{ margin: "0 0 1.25em", overflowWrap: "anywhere" }}>
      {articleParts(paragraph, siteUrl).map((part, i) => part.href
        ? <Link key={i} href={part.href} style={{ textDecoration: "underline", textUnderlineOffset: 3 }}>{part.text}</Link>
        : part.text)}
    </p>)}</>;
}
