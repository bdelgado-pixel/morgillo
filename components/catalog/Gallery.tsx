"use client";

import Image from "next/image";
import { useState } from "react";
import { Play } from "lucide-react";

import type { MediaAsset } from "@/types/content";

import styles from "./Gallery.module.css";

type VideoAsset = { src: string; poster?: string };

export default function Gallery({
  images,
  video,
}: {
  images: MediaAsset[];
  video?: VideoAsset;
}) {
  const validImages = images.filter((image) => image.kind === "image");

  type Slot =
    | { type: "image"; asset: MediaAsset }
    | { type: "video"; asset: VideoAsset };

  const slots: Slot[] = [
    ...validImages.map((asset) => ({ type: "image" as const, asset })),
    ...(video ? [{ type: "video" as const, asset: video }] : []),
  ];

  const [selected, setSelected] = useState(0);
  const safeSelected = slots.length ? Math.min(selected, slots.length - 1) : 0;
  const current = slots[safeSelected];

  if (!current) {
    return (
      <div className={styles.empty}>
        <span>Imagen pendiente</span>
        <p>Solicita fotografías de este equipo a nuestro equipo comercial.</p>
      </div>
    );
  }

  return (
    <div className={styles.gallery}>
      <div className={styles.stage}>
        <div className={styles.grid} aria-hidden="true" />
        <div className={styles.circle} aria-hidden="true" />

        {current.type === "image" ? (
          <Image
            key={current.asset.id}
            src={current.asset.url}
            alt={current.asset.alt}
            fill
            sizes="(max-width: 1024px) 100vw, 56vw"
            className={styles.image}
            preload={safeSelected === 0}
          />
        ) : (
          <video
            key={current.asset.src}
            src={current.asset.src}
            poster={current.asset.poster}
            controls
            playsInline
            preload="none"
            style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "contain", background: "#0c1b3c", zIndex: 1 }}
          />
        )}

        <div className={styles.top}>
          <div>
            <span />
            <strong>{current.type === "video" ? "En acción" : "Vista del equipo"}</strong>
          </div>

          <span>
            {String(safeSelected + 1).padStart(2, "0")}
            {" / "}
            {String(slots.length).padStart(2, "0")}
          </span>
        </div>

        <div className={styles.bottom}>
          <span>{current.type === "video" ? "Video del equipo" : "Imagen de producto"}</span>
          <span>Morgillo</span>
        </div>
      </div>

      {slots.length > 1 && (
        <div
          className={styles.thumbnails}
          role="group"
          aria-label="Imágenes y video del producto"
        >
          {slots.map((slot, index) => {
            const active = index === safeSelected;

            return (
              <button
                key={slot.type === "image" ? slot.asset.id : "video"}
                type="button"
                aria-label={slot.type === "video" ? "Ver el equipo en acción" : `Ver imagen ${index + 1}`}
                aria-pressed={active}
                className={active ? styles.activeThumbnail : styles.thumbnail}
                onClick={() => setSelected(index)}
              >
                <Image
                  src={slot.type === "image" ? slot.asset.url : (slot.asset.poster || "/videos/kubota-poster.webp")}
                  alt=""
                  fill
                  sizes="110px"
                  className={styles.thumbnailImage}
                />

                {slot.type === "video" ? (
                  <span style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", background: "rgba(19,42,92,.35)", color: "#fff", zIndex: 2 }}>
                    <Play size={20} fill="#fff" />
                  </span>
                ) : (
                  <span>{String(index + 1).padStart(2, "0")}</span>
                )}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
