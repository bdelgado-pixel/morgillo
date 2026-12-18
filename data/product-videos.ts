// Video propio de cada modelo. La clave es el slug del producto.
// Si un modelo NO esta aqui, la ficha muestra solo fotos (nunca un video de otro modelo).
export type ProductVideo = { src: string; poster?: string };

const v = (base: string): ProductVideo => ({
  src: `/videos/modelos/${base}.mp4`,
  poster: `/videos/modelos/${base}.webp`,
});

export const productVideos: Record<string, ProductVideo> = {
  // --- Tractores Kubota (modelo normal, toldo abierto) ---
  "kubota-b2401d": v("kubota-b2401d"),
  "kubota-l4508": v("kubota-l4508"),
  "kubota-m7040d": v("kubota-m7040d"),
  "kubota-m8540n": v("kubota-m8540n"),
  "kubota-m9540d": v("kubota-m9540d"),
  "kubota-m108s": v("kubota-m108s"),
  "demo-tractor": v("kubota-m108s"), // M108S normal

  // --- Excavadoras Kobelco (accion real en terreno/roca) ---
  "demo-excavadora": v("kobelco-sk210"), // SK210LC
  "kobelco-sk210": v("kobelco-sk210"),
  "kobelco-sk260": v("kobelco-sk260"),
  "kobelco-sk350": v("kobelco-sk350"),

  // --- Bull construccion ---
  "bull-hd100-pro": v("bull-hd100-pro"), // retro (showroom, modelo correcto)
  "bull-av490": v("bull-av490"),         // minicargador (showroom, modelo correcto)

  // ===== FALTA video propio (muestran solo fotos) =====
  // Cabina/variantes: kubota-m8540n-cabinado, kubota-m8540n-power-crawler,
  //   kubota-m9540d-cabinado, kubota-m108s-cabinado, minicargador-bull-av740-cabinado
  // Sin clip del modelo: kubota-mx5100d, kubota-m135x, kobelco-sk35sr, bull-hd96,
  //   motoniveladora-luigong-4180d, kubota-dc70 (DC70G), kubota-dc105 (DC105X)
  // Implementos (ninguno tiene clip): abonadora-gamberini-std-600,
  //   ahoyador-shaktiman-post-hole-digger-sphd-1f, arado-de-discos-shaktiman-ar3,
  //   arado-de-discos-shaktiman-ar4, cargador-frontal-tenias-te10-m7040d,
  //   cargador-frontal-tenias-te10-m8540d-m9540d, cargador-frontal-tenias-te20-m108s,
  //   cosechadora-de-forraje-nogueira-ftn1000-70-hp, rastra-integral-morgillo-ri-32x22,
  //   demo-implemento (Maschio B230), maschio-c230, gaspardo-mtr4,
  //   inroda-super-premium-270
};
