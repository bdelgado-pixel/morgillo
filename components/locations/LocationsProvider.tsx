"use client";

import { createContext, useContext, useEffect, useState } from "react";
import type { Branch } from "@/types/content";
import { locationsEndpoint, parseLocations } from "@/lib/locations";

const LocationsContext = createContext<Branch[] | null>(null);

export function useLocations() {
  const branches = useContext(LocationsContext);
  if (branches === null) throw new Error('Falta LocationsProvider.');
  return branches;
}

export default function LocationsProvider({initial,children}: {initial: Branch[];children: React.ReactNode}) {
  const [branches,setBranches] = useState(initial);
  useEffect(() => {
    const controller = new AbortController();
    const staticExport = process.env.NEXT_PUBLIC_STATIC_EXPORT === 'true';
    let busy = false;
    async function refresh() {
      if (busy) return;
      busy = true;
      const request = new AbortController();
      const abort = () => request.abort();
      controller.signal.addEventListener('abort',abort,{once:true});
      const timeout = setTimeout(abort,10000);
      try {
        let endpoint = '/api/locations/';
        if (staticExport) {
          const configResponse = await fetch('/morgillo-config.json',{cache:'no-store',credentials:'omit',signal:request.signal});
          if (!configResponse.ok) return;
          const config = await configResponse.json();
          endpoint = locationsEndpoint(config.backendUrl,window.location.origin);
          if (!endpoint) return;
        }
        const response = await fetch(endpoint,{cache:'no-store',credentials:'omit',signal:request.signal});
        if (!response.ok) return;
        const payload = await response.json();
        const next = parseLocations(payload.locations);
        // A valid empty list must clear both views after the last site is hidden.
        if (next !== null && !controller.signal.aborted) setBranches(next);
      } catch { /* Keep the last public copy if Django is temporarily unavailable. */ }
      finally {
        clearTimeout(timeout);
        controller.signal.removeEventListener('abort',abort);
        busy = false;
      }
    }
    void refresh();
    const timer = setInterval(refresh,30000);
    window.addEventListener('focus',refresh);
    document.addEventListener('visibilitychange',refresh);
    return () => { controller.abort(); clearInterval(timer); window.removeEventListener('focus',refresh); document.removeEventListener('visibilitychange',refresh); };
  },[]);
  return <LocationsContext.Provider value={branches}>{children}</LocationsContext.Provider>;
}
