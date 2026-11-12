import Link from "next/link";
export default function NotFound(){return <main className="mg-band" style={{textAlign:"center",padding:"70px 24px"}}>
 <p>404 · Página no encontrada</p><h1 className="mg-title">Volvamos al terreno.</h1><p>Esta dirección no está disponible. Encuentra aquí tu próximo equipo.</p>
 <div className="mg-tabs" style={{justifyContent:"center"}}><Link className="button button-red" href="/maquinaria/?categoria=agricola">Campo</Link><Link className="button button-red" href="/maquinaria/?categoria=construccion">Construcción</Link><Link className="button button-red" href="/contacto/">Sedes y contacto</Link></div><Link href="/" style={{textDecoration:"underline"}}>Volver al inicio</Link>
 </main>;}
