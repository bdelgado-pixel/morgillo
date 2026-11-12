import { cmsOrigin, getLocations } from "@/lib/content";
export const dynamic = "force-static";
export async function GET() {
  if (process.env.MORGILLO_STATIC_EXPORT === '1' || process.env.CONTENT_SOURCE === 'mock') return Response.json({locations:await getLocations()});
  const response = await fetch(`${cmsOrigin()}/api/locations/`,{cache:'no-store',signal:AbortSignal.timeout(8000)});
  if (!response.ok) return Response.json({error:'No se pudieron actualizar las sedes.'},{status:502});
  return Response.json(await response.json());
}
