import { productSlug, cardSpecifications } from "@/lib/product-display";
import Image from "next/image";
import Link from "next/link";

import {
  ArrowUpRight,
} from "lucide-react";

import type {
  Product,
} from "@/types/content";

import { whatsapp } from "@/data/site";
import { productInquiry, normalize } from "@/lib/catalog";

import CompareButton from "./CompareButton";
import QuoteButton from "./QuoteButton";
import styles from "./ProductCard.module.css";


const categoryLabels = {
  agricola:
    "Agricultura",

  construccion:
    "Construcción",

  implementos:
    "Implementos",
} as const;


export default function ProductCard({
  product,
  salesPhone,
}: {
  product: Product;
  salesPhone?: string;
}) {
  const image =
    product.images[0];


  const specifications = cardSpecifications(product);

  const brand =
    product.brandId?.trim()
      ? product.brandId.toUpperCase()
      : "MORGILLO";


  const category =
    categoryLabels[
      product.category
    ];


  return (
    <article
      className={
        styles.card
      }
      data-brand={
        product.brandId
          ?.toLowerCase()
      }
    >
      <Link
        href={`/maquinaria/${productSlug(product.slug)}`}
        className={
          styles.link
        }
        aria-label={`Ver detalles de ${product.name}`}
      >
        {/* =================================================
            IMAGE
        ================================================== */}

        <div
          className={
            styles.media
          }
        >
          <div
            className={
              styles.technicalGrid
            }
            aria-hidden="true"
          />

          <div
            className={
              styles.circle
            }
            aria-hidden="true"
          />


          {image ? (
            <Image
              src={
                image.url
              }
              alt={
                image.alt ||
                product.name
              }
              fill
              sizes="
                (max-width: 640px)
                  100vw,
                (max-width: 1024px)
                  50vw,
                33vw
              "
              className={
                styles.image
              }
            />
          ) : (
            <div
              className={
                styles.placeholder
              }
            >
              Imagen no disponible
            </div>
          )}


          {/* =============================================
              BRAND
          ============================================== */}

          <div
            className={
              styles.brand
            }
          >
            <span />

            <strong>
              {brand}
            </strong>
          </div>


          {/* =============================================
              ARROW
          ============================================== */}

          <div
            className={
              styles.floatingArrow
            }
            aria-hidden="true"
          >
            <ArrowUpRight
              size={20}
              strokeWidth={1.8}
            />
          </div>


          <div
            className={
              styles.mediaLine
            }
            aria-hidden="true"
          />
        </div>


        {/* =================================================
            BODY
        ================================================== */}

        <div
          className={
            styles.body
          }
        >
          <div
            className={
              styles.meta
            }
          >
            <span>
              {category}
            </span>

            {product.mock && (
              <span
                className={
                  styles.demo
                }
              >
                Demostración
              </span>
            )}
          </div>


          <h3
            className={
              styles.title
            }
          >
            {product.name}
          </h3>


          {product.model && !normalize(product.name).includes(normalize(product.model)) && (
            <p
              className={
                styles.model
              }
            >
              Modelo{" "}
              <strong>
                {product.model}
              </strong>
            </p>
          )}


          {/* =============================================
              SPECS
          ============================================== */}

          {specifications.length >
            0 && (
            <dl
              className={
                styles.specifications
              }
            >
              {specifications.map(
                (
                  specification,
                  index,
                ) => (
                  <div
                    key={`${specification.label}-${index}`}
                  >
                    <dt>
                      {
                        specification.label
                      }
                    </dt>

                    <dd>
                      {
                        specification.value
                      }

                      {specification.unit
                        ? ` ${specification.unit}`
                        : ""}
                    </dd>
                  </div>
                ),
              )}
            </dl>
          )}


          {/* =============================================
              FOOTER
          ============================================== */}

          <div
            className={
              styles.footer
            }
          >
            <div>
              <span>
                Ver detalles
              </span>

              <i />
            </div>

            <ArrowUpRight
              size={19}
              strokeWidth={1.8}
            />
          </div>
        </div>
      </Link>
      {salesPhone && (
        <a
          className={styles.consult}
          href={whatsapp(productInquiry(product), salesPhone)}
          aria-label={"Consultar por WhatsApp sobre " + product.name}
          target="_blank"
          rel="noopener noreferrer"
        >
          Consultar por WhatsApp <ArrowUpRight size={17} aria-hidden="true" />
        </a>
      )}
      <QuoteButton maquina={product.name} modelo={product.model || ""} />
      <CompareButton productId={product.id} productName={product.name} />
    </article>
  );
}