import type { Branch } from "../types/content";
export type { Branch } from "../types/content";

export const branchTypeLabels = {principal:"Sede principal", sucursal:"Sucursal", almacen:"Almacenes", construccion:"En construcción"} as const;
export function branchMapsHref(branch: Pick<Branch,"direccion">) {
  return branch.direccion ? `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(branch.direccion)}` : undefined;
}
