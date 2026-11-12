import styles from "./CustomerGallery.module.css";
const stories = [
 {id:"cliente-kubota-rioja", title:"Kubota M108S en el Alto Mayo", zone:"Rioja · San Martín", text:"Trabajo agrícola con un tractor Kubota M108S.", source:"61bnRzbn2Ak"},
 {id:"cliente-bull-lamas", title:"BULL trabajando en Lamas", zone:"Lamas · San Martín", text:"La experiencia de trabajar con una retroexcavadora BULL.", source:"rJttpgc_2vQ"},
 {id:"cliente-kobelco", title:"Roxana y su Kobelco SK210", zone:"Construcción", text:"Roxana comparte su experiencia con su excavadora.", source:"qS_XWCUMg7E"},
];
export default function CustomerGallery() {
 return <section className={styles.section} id="en-campo" aria-labelledby="customer-gallery-title"><div className="morgillo-container">
  <div className={styles.header}><div><p className={styles.eyebrow}>Junto a nuestros clientes</p><h2 id="customer-gallery-title">El trabajo habla.<br/><span>Nuestros clientes también.</span></h2></div><p>Experiencias publicadas en las redes de Morgillo. Escucha a quienes trabajan con nuestros equipos.</p></div>
  <div className={styles.gallery}>{stories.map(story=><figure key={story.id}>
   <video controls playsInline preload="none" poster={"/videos/"+story.id+".webp"} src={"/videos/"+story.id+".mp4"} aria-label={story.title}/>
   <figcaption><p>{story.zone}</p><h3>{story.title}</h3><span>{story.text}</span><a href={"https://www.youtube.com/watch?v="+story.source} target="_blank" rel="noopener noreferrer">Publicación de Morgillo ↗</a></figcaption>
  </figure>)}</div>
 </div></section>;
}
