import { getContent } from "@/lib/content";
import { getContactNumbers } from "@/lib/contact";
import CompareTable from "@/components/catalog/CompareTable";

export const metadata = { title: "Comparar equipos | Morgillo", alternates: { canonical: "/comparar/" }, robots: { index: false } };

export default async function ComparePage() {
  const data = await getContent();
  return (
    <main>
      <header className="mg-band">
        <div className="morgillo-container">
          <h1 className="mg-title">Comparar equipos</h1>
          <p>Revisa lado a lado las especificaciones de hasta 3 equipos.</p>
        </div>
      </header>
      <div className="morgillo-container">
        <CompareTable products={data.products} salesPhone={getContactNumbers(data.site).ventas} />
      </div>
    </main>
  );
}
