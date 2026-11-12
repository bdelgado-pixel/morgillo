"use client";

import { useState, useSyncExternalStore } from "react";
import Link from "next/link";
import { ArrowUpRight, Clock3, HardHat, MapPin, Minus, Plus, RotateCcw, Warehouse } from "lucide-react";
import { branchMapsHref, branchTypeLabels, type Branch } from "@/data/locations";
import { useLocations } from "@/components/locations/LocationsProvider";
import { branchName } from "@/lib/locations";
import { mapCountries, peruDepartments } from "@/data/peru-map";
import { focusMap, mapLocationNodes, overviewCamera, screenPoint, type MapCamera } from "@/lib/locations-map";
import { formatContactPhone } from "@/lib/contact";
import { whatsapp } from "@/data/site";
import styles from "./LocationsMap.module.css";

const subscribe = (notify: () => void) => {
  window.addEventListener("popstate", notify);
  return () => window.removeEventListener("popstate", notify);
};
const getRequestedBranch = () => new URLSearchParams(window.location.search).get("sede") ?? "";
const serverBranch = () => "";
const shortName = branchName;

function PinGraphic({type, className}: {type: Branch["tipo"]; className?: string}) {
  return <svg viewBox="0 0 36 48" className={className} aria-hidden="true">
    <path d="M18 46S2 28 2 18a16 16 0 1 1 32 0c0 10-16 28-16 28Z" fill="currentColor" />
    {type === "principal" ? <path d="m18 8 2.9 5.9 6.5.9-4.7 4.6 1.1 6.5-5.8-3.1-5.8 3.1 1.1-6.5-4.7-4.6 6.5-.9Z" fill="white" />
      : type === "construccion" ? <HardHat x={8} y={8} width={20} height={20} color="white" strokeWidth={2} />
      : type === "almacen" ? <Warehouse x={8} y={8} width={20} height={20} color="white" strokeWidth={2} />
      : <circle cx="18" cy="17" r="5.5" fill="white" />}
  </svg>;
}
function WhatsAppIcon() {
  return <svg viewBox="0 0 24 24" width="19" height="19" fill="none" aria-hidden="true"><path d="M20.5 11.7a8.5 8.5 0 0 1-12.6 7.5L3 20.5l1.3-4.8A8.5 8.5 0 1 1 20.5 11.7Z" stroke="currentColor" strokeWidth="1.6"/><path d="M8 7.5c-.7.7-.5 2.4 1.4 4.4 2 2.1 3.7 2.8 4.9 2.4l1.1-1.5-2-1-1 .8c-1.2-.5-2.2-1.5-2.6-2.6l.7-.9-1-2Z" fill="currentColor"/></svg>;
}

export default function LocationsMap({phone, hours}: {phone:string; hours:string}) {
  const branches=useLocations();
  const requested = useSyncExternalStore(subscribe, getRequestedBranch, serverBranch);
  const [selection,setSelection]=useState<{source:string;id:string}|null>(null);
  const [camera,setCamera]=useState<MapCamera>(overviewCamera);
  const [expandedCluster,setExpandedCluster]=useState<string|null>(null);
  const selectedId=selection?.source===requested ? selection.id : requested || "trujillo";
  const selected=branches.find(branch=>branch.id===selectedId) ?? branches.find(branch=>branch.tipo==='principal') ?? branches[0];
  const nodes=mapLocationNodes(branches,camera.zoom);
  if(!selected) return null;
  const mapsHref=branchMapsHref(selected);
  const contactHref=whatsapp(`Hola, quisiera información sobre ${selected.tipo==="almacen" ? "los almacenes de Morgillo en" : "Morgillo"} ${selected.nombre}, ${selected.region}.`,selected.telefono || phone);
  const scrollToDetail = () => document.getElementById("branch-detail")?.scrollIntoView({block:"nearest",behavior:window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth"});
  function select(branch:Branch) {
    setSelection({source:requested,id:branch.id});
    setExpandedCluster(null);
    const isCloseGroup=mapLocationNodes(branches,1).some(node=>node.branches.length>1 && node.branches.some(item=>item.id===branch.id));
    if(branch.coordinates && (isCloseGroup || camera.zoom>1)) setCamera(focusMap(branch.coordinates,isCloseGroup ? 2.8 : 2));
    if(!branch.coordinates) setCamera(overviewCamera);
    if(window.matchMedia("(max-width: 700px)").matches) requestAnimationFrame(scrollToDetail);
  }
  function zoomBy(factor:number) {
    const zoom=Math.min(3.5,Math.max(1,camera.zoom*factor));
    if(zoom===1) setCamera(overviewCamera);
    else setCamera(focusMap([camera.x/35-83,2-camera.y/35],zoom));
  }
  const worldTransform=`translate(325 350) scale(${camera.zoom}) translate(${-camera.x} ${-camera.y})`;

  return <section id="sedes" className={styles.section} aria-labelledby="branches-map-title">
    <div className={styles.layout}>
      <div className={styles.mapPanel}>
        <div className={styles.mapHeading}>
          <p className={styles.eyebrow}><span />Nuestra red en el Perú</p>
          <h3 id="branches-map-title">Encuentra tu sede <em>Morgillo.</em></h3>
          <p>Selecciona una ubicación para conocer su dirección y atención.</p>
        </div>
        <div className={styles.mapViewport}>
          <svg viewBox="0 -80 650 860" className={styles.map} role="img" aria-label="Mapa del Perú con sus departamentos y países vecinos">
            <g transform={worldTransform}>
              {mapCountries.map(country=><path key={country.id} d={country.path} className={country.id==="PER" ? styles.country : styles.neighbor} />)}
              {peruDepartments.map((path,index)=><path key={index} d={path} className={styles.department} />)}
              <g className={styles.countryLabels} aria-hidden="true"><text x="139" y="100">ECUADOR</text><text x="444" y="110">COLOMBIA</text><text x="537" y="352">BRASIL</text><text x="568" y="631">BOLIVIA</text><text x="446" y="748">CHILE</text></g>
            </g>
            <text x="28" y="477" className={styles.ocean} aria-hidden="true"><tspan x="28">OCÉANO</tspan><tspan x="28" dy="22">PACÍFICO</tspan></text>
          </svg>
          <div className={styles.markerLayer} role="group" aria-label="Seleccionar una ubicación en el mapa">
            {nodes.map(node=>{
              const [x,y]=screenPoint(node.coordinates,camera);
              if(x < -20 || x > 670 || y < -100 || y > 800) return null;
              const cluster=node.branches.length>1;
              const primary=node.branches.some(branch=>branch.tipo==="principal");
              const branch=node.branches[0];
              const active=node.branches.some(branch=>branch.id===selected.id);
              const type=primary ? "principal" : node.branches.some(branch=>branch.tipo==="almacen") ? "almacen" : branch.tipo;
              return <div key={node.id} className={`${styles.markerPosition} ${active ? styles.activePosition : ""}`} style={{left:`${x/650*100}%`,top:`${(y+80)/860*100}%`}}>
                <button type="button" className={`${styles.marker} ${primary ? styles.primaryMarker : ""} ${type==="almacen" ? styles.storageMarker : ""} ${type==="construccion" ? styles.buildingMarker : ""} ${active ? styles.activeMarker : ""} ${cluster && !primary ? styles.cluster : ""}`}
                  aria-label={cluster ? `Ampliar ${node.branches.length} ubicaciones: ${node.branches.map(shortName).join(", ")}` : `Seleccionar ${branch.nombre}, ${branchTypeLabels[branch.tipo]}`}
                  aria-pressed={active} aria-controls="branch-detail" onClick={()=>{
                    if(cluster) {setCamera(focusMap(node.coordinates,2.8));setExpandedCluster(node.id);}
                    else select(branch);
                  }}>
                  {cluster && !primary ? <span>{node.branches.length}</span> : <><PinGraphic type={type} className={styles.pinGraphic} />{cluster && <span className={styles.clusterCount}>{node.branches.length}</span>}</>}
                </button>
                {!cluster && active && <div className={`${styles.tooltip} ${styles.selectedTooltip} ${x>480 ? styles.tooltipLeft : ""} ${branch.id==="trujillo" && camera.zoom<1.8 ? styles.tooltipBelow : ""}`}><strong>{shortName(branch)}</strong><button type="button" onClick={scrollToDetail}>Ver sede<ArrowUpRight size={12} aria-hidden="true" /></button></div>}
                {cluster && (expandedCluster===node.id || active && camera.zoom>=1.8) && <div className={`${styles.tooltip} ${styles.clusterChoices}`} role="group" aria-label="Ubicaciones cercanas">
                  <strong>Elige una ubicación</strong>
                  {node.branches.map(item=><button key={item.id} type="button" aria-pressed={selected.id===item.id} onClick={()=>select(item)}><PinGraphic type={item.tipo} className={item.tipo==='almacen' ? styles.warehouseIcon : item.tipo==='construccion' ? styles.constructionIcon : undefined}/><span>{shortName(item)}<small>{branchTypeLabels[item.tipo]}</small></span></button>)}
                </div>}
              </div>;
            })}
          </div>
          <div className={styles.zoomControls} role="group" aria-label="Controles del mapa"><button type="button" aria-label="Acercar mapa" disabled={camera.zoom>=3.5} onClick={()=>zoomBy(1.6)}><Plus size={19}/></button><button type="button" aria-label="Alejar mapa" disabled={camera.zoom<=1} onClick={()=>zoomBy(1/1.6)}><Minus size={19}/></button><button type="button" aria-label="Ver todo el Perú" disabled={camera.zoom===1} onClick={()=>{setCamera(overviewCamera);setExpandedCluster(null);}}><RotateCcw size={16}/></button></div>
        </div>
        <div className={styles.legend} aria-label="Leyenda del mapa"><span><PinGraphic type="principal" />Principal</span><span><PinGraphic type="sucursal" />Sucursales</span><span><Warehouse size={19}/>Almacenes</span><span><HardHat size={19}/>En construcción</span></div>
        <p className={styles.mapNote}>Ubicaciones referenciales por ciudad.</p>
      </div>
      <div className={styles.locationsPanel}>
        <div className={styles.listHeading}><h4>Nuestras ubicaciones</h4><p>Elige una sede.</p></div>
        <div className={styles.branchList} role="group" aria-label="Seleccionar ubicación de Morgillo">
          {branches.map(branch=><button key={branch.id} type="button" aria-pressed={selected.id===branch.id} aria-controls="branch-detail" className={`${styles.branchButton} ${selected.id===branch.id ? styles.activeButton : ""}`} onClick={()=>select(branch)}>
            {branch.tipo==="almacen" ? <Warehouse className={styles.warehouseIcon} size={25} strokeWidth={2.2} aria-hidden="true"/> : <PinGraphic type={branch.tipo} className={`${styles.listPin} ${branch.tipo==="construccion" ? styles.constructionIcon : ""}`}/>}
            <span>{shortName(branch)}{branch.tipo==="almacen" || branch.tipo==="construccion" ? <small>{branchTypeLabels[branch.tipo]}</small> : null}</span>
          </button>)}
        </div>
        <article id="branch-detail" className={styles.detail} aria-live="polite" aria-atomic="true">
          <div className={styles.detailTop}><span className={`${styles.status} ${selected.tipo==="construccion" ? styles.constructionStatus : ""}`}><MapPin size={20} aria-hidden="true"/>{branchTypeLabels[selected.tipo]}</span><small>{selected.region}</small></div>
          <h4>Morgillo <span>{selected.nombre}</span></h4>
          {selected.direccion && <p className={styles.address}>{selected.direccion}</p>}
          {(selected.descripcion || !selected.direccion) && <p className={styles.statusDescription}>{selected.descripcion || (selected.tipo==="almacen" ? `En ${selected.nombre} contamos con almacenes. Coordina con nuestro equipo cualquier visita o atención logística.` : selected.tipo==="construccion" ? `Nuestra sede de ${selected.nombre}, ${selected.region}, está en construcción. Por ahora puedes comunicarte con nuestro equipo para recibir atención.` : `Comunícate con nuestro equipo para coordinar atención en ${selected.nombre}.`)}</p>}
          {(selected.horario || selected.tipo==="principal") && <p className={styles.hours}><Clock3 size={17} aria-hidden="true"/>{selected.horario || hours}</p>}
          <p><a href={"tel:+"+((selected.telefono || phone).replace(/\D/g, "").startsWith("51") ? (selected.telefono || phone).replace(/\D/g, "") : "51"+(selected.telefono || phone).replace(/\D/g, ""))}>{selected.telefono ? "Teléfono de la sede" : "Central de atención"}: {formatContactPhone(selected.telefono || phone)}</a></p>
          {selected.region.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase() === "san martin" && <p className={styles.regionalProof}><strong>Trabajo real en San Martín</strong><Link href="/#en-campo">Kubota en el Alto Mayo y BULL en Lamas: ver experiencias de clientes →</Link></p>}
          <div className={styles.actions}>{mapsHref && <a href={mapsHref} target="_blank" rel="noopener noreferrer" className={styles.mapsAction}>Cómo llegar<ArrowUpRight size={19} aria-hidden="true"/></a>}<a href={contactHref} target="_blank" rel="noopener noreferrer" className={styles.contactAction}><WhatsAppIcon/>{selected.tipo==="almacen" ? "Coordinar con Morgillo" : "Consultar atención"}</a></div>
        </article>
      </div>
    </div>
  </section>;
}
