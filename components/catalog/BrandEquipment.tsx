"use client";
import { useState } from "react";
import type { Product } from "@/types/content";
import { equipmentType } from "@/lib/product-display";
import ProductCard from "./ProductCard";
export default function BrandEquipment({products,phone}:{products:Product[];phone:string}) {
 const types=[...new Set(products.map(equipmentType))];
 const [selected,setSelected]=useState(types[0] || "");
 const visible=products.filter(product=>equipmentType(product)===selected);
 return <section aria-label="Equipos por tipo">
  <div className="mg-tabs" role="group" aria-label="Tipo de maquinaria">{types.map(type=><button key={type} type="button" aria-pressed={selected===type} onClick={()=>setSelected(type)}>{type} ({products.filter(product=>equipmentType(product)===type).length})</button>)}</div>
  <div className="mg-grid" aria-live="polite">{visible.map(product=><ProductCard key={product.id} product={product} salesPhone={phone}/>)}</div>
 </section>;
}
