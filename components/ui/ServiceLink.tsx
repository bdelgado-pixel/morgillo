import Link from "next/link";
import type { ReactNode } from "react";
export default function ServiceLink({slug, className, children}: {slug: string; className?: string; children: ReactNode}) {
  return slug === "servicio-tecnico"
    ? <Link href={`/servicios/${slug}`} className={className}>{children}</Link>
    : <div className={className} data-service-disabled="true">{children}</div>;
}
