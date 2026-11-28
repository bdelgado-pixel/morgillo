"use client";

import { createContext, useContext, useEffect, useState } from "react";
import type { Branch } from "@/types/content";
import { watchLocations } from "@/lib/live-data";

const LocationsContext = createContext<Branch[] | null>(null);

export function useLocations() {
  const branches = useContext(LocationsContext);
  if (branches === null) throw new Error('Falta LocationsProvider.');
  return branches;
}

export default function LocationsProvider({initial,children}: {initial: Branch[];children: React.ReactNode}) {
  const [branches,setBranches] = useState(initial);
  useEffect(() => watchLocations({
    staticExport: process.env.NEXT_PUBLIC_STATIC_EXPORT === 'true',
    origin: window.location.origin,
    // A valid empty list must clear both views after the last site is hidden.
    onLocations: setBranches,
  }), []);
  return <LocationsContext.Provider value={branches}>{children}</LocationsContext.Provider>;
}
