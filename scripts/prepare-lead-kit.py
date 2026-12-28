"""Create local marketing material from the prepared CMS snapshot; never publish it."""
import csv
import html
import json
from pathlib import Path
from urllib.parse import urlencode, urlsplit

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'docs' / 'captacion'
DEST.mkdir(parents=True, exist_ok=True)
CMS = json.loads((ROOT / '.static/content.json').read_text(encoding='utf-8'))
ORIGIN = CMS['site']['url'].rstrip('/')
ALIASES = {'demo-tractor': 'kubota-m108s', 'demo-excavadora': 'kobelco-sk210', 'demo-bull': 'bull-hd100-pro', 'demo-implemento': 'maschio-b230'}
PRODUCTS = {p['model']: p for p in CMS['products'] if p['published']}

def write(name, text):
    (DEST / name).write_text(text.strip() + '\n', encoding='utf-8')

def csvfile(name, rows, fields=None):
    with (DEST / name).open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fields or list(rows[0]), delimiter=';')
        writer.writeheader()
        writer.writerows(rows)

def product_url(p):
    return f"{ORIGIN}/maquinaria/{ALIASES.get(p['slug'], p['slug'])}/"

def tracked(url, source, medium, campaign, content):
    return url + ('&' if '?' in url else '?') + urlencode(dict(utm_source=source, utm_medium=medium, utm_campaign=campaign, utm_content=content))

links = []
for source in ['facebook', 'instagram', 'linkedin', 'youtube', 'tiktok', 'whatsapp']:
    for model in ['M108S', 'SK210', 'HD100 PRO']:
        links.append({'canal': source, 'contenido': model.lower().replace(' ', '-'), 'destino': product_url(PRODUCTS[model]), 'enlace': tracked(product_url(PRODUCTS[model]), source, 'referral' if source == 'whatsapp' else 'organic_social', 'maquinaria_consultas', model.lower().replace(' ', '-'))})
    links.append({'canal': source, 'contenido': 'catalogo', 'destino': ORIGIN + '/maquinaria/', 'enlace': tracked(ORIGIN + '/maquinaria/', source, 'referral' if source == 'whatsapp' else 'organic_social', 'maquinaria_consultas', 'catalogo')})
branches = []
for branch in CMS['locations']:
    active = branch['tipo'] in ['principal', 'sucursal']
    target = ORIGIN + '/contacto/?sede=' + branch['id']
    link = tracked(target, 'google', 'organic', 'perfil_empresa', branch['id']) + '#sedes'
    if active:
        links.append({'canal': 'google_business_profile', 'contenido': branch['id'], 'destino': target + '#sedes', 'enlace': link})
    branches.append({'sede': branch['nombre'], 'tipo': branch['tipo'], 'direccion_CMS': branch.get('direccion', ''), 'telefono_local_CMS': branch.get('telefono', ''), 'horario_local_CMS': branch.get('horario', ''), 'enlace_sugerido': link if active else '', 'estado_perfil': 'Pendiente comprobar perfil existente y elegibilidad' if active else 'No crear perfil automáticamente', 'pendiente': 'Confirmar atención presencial, ubicación exacta, horario y teléfono propios; comprobar duplicados' if active else 'Almacén o sede en construcción: confirmar elegibilidad antes de cualquier alta'})
csvfile('enlaces-medibles.csv', links)
csvfile('sedes-para-verificar.csv', branches)

topics = [
 ('M108S', 'Tractor Kubota M108S: datos para preparar tu cotización', 'Revisa la ficha del Kubota M108S y prepara los datos de tu trabajo agrícola para consultar configuración, precio y disponibilidad.', [
 ('Parte del trabajo que necesitas realizar', 'Antes de elegir un tractor, anota qué labores vas a realizar y con qué implementos. Incluye tu ciudad y las condiciones habituales del terreno. Esa información permite explicar tu necesidad al asesor y revisar la configuración del equipo. La potencia por sí sola no confirma la compatibilidad con un implemento.'),
 ('Lo que publica la ficha del M108S', 'La ficha de Morgillo identifica el motor V3800-DI-TIE2, potencia neta de 108 HP y cilindrada de 3769 cm³. También registra una transmisión de 16 marchas adelante y 16 en reversa, con un tanque de combustible de 175 L. Estos datos describen el modelo publicado; solicita la confirmación de la configuración incluida en tu oferta.'),
 ('Comprueba la combinación con tu implemento', 'Indica la marca y el modelo del implemento que usarás, además del trabajo previsto. Pide al asesor que contraste sus requisitos con la ficha técnica del tractor. Si todavía estás eligiendo el implemento, explica la labor que quieres mecanizar. Evita tomar una decisión únicamente por una fotografía o por un número de HP.'),
 ('Consulta la versión que necesitas', 'En el catálogo también aparece un M108S cabinado, identificado como M108SDC. Si te interesa esa configuración, menciónala expresamente al solicitar atención. Una cotización debe dejar claro el modelo y los accesorios incluidos para que puedas comparar propuestas equivalentes.'),
 ('Prepara tu solicitud', 'Abre la ficha del M108S y utiliza Solicitar cotización. El formulario distingue persona y empresa. Ten a mano tus datos de contacto, ciudad y dirección; para empresa, también razón social, RUC y cargo. Consulta precio vigente, disponibilidad y condiciones de entrega directamente con Morgillo. Conserva la propuesta recibida para revisar qué equipo y configuración incluye.')]),
 ('SK210', 'Excavadora Kobelco SK210: qué revisar antes de cotizar', 'Consulta los datos publicados de la Kobelco SK210 y prepara la información de tu obra para solicitar una cotización a Morgillo.', [
 ('Describe la tarea y las condiciones de la obra', 'Para consultar una excavadora, explica qué material vas a mover y qué trabajo realizarás. Indica la ubicación del proyecto y las restricciones de acceso que conoces. Añade los requisitos que te hayan pedido en la obra. Esta información ayuda a que el asesor revise contigo el equipo publicado y la configuración que necesitas.'),
 ('Datos publicados de la SK210', 'Morgillo presenta la SK210 como una excavadora hidráulica sobre orugas. Su ficha registra una pluma estándar de 5,65 m y un brazo estándar de 2,94 m. La profundidad de excavación publicada con brazo estándar es de 6,7 m. Consulta la documentación del modelo y confirma que la configuración ofertada corresponda a esos datos.'),
 ('Revisa el alcance de cada especificación', 'Una medida de profundidad no describe por sí sola todas las condiciones de una excavación. Explica al asesor las dimensiones que necesitas alcanzar y el material de trabajo. Pide revisar la documentación aplicable al equipo ofrecido. Evita asumir capacidades de elevación o producción a partir de la profundidad publicada.'),
 ('Solicita una propuesta que puedas comparar', 'Pide que la oferta identifique el modelo y los accesorios incluidos. Consulta disponibilidad, precio vigente y condiciones de entrega. Si necesitas orientación sobre repuestos o atención técnica, explica dónde trabajará el equipo y qué apoyo requieres. Las condiciones comerciales deben quedar confirmadas en la propuesta, porque la ficha de catálogo no las sustituye.'),
 ('Envía la consulta desde la ficha', 'Entra a la ficha de Kobelco SK210 y pulsa Solicitar cotización. Elige persona o empresa y completa tus datos de contacto. También puedes consultar por WhatsApp desde esa misma página. Conserva el nombre del modelo al continuar la conversación y comparte el detalle de la obra para que el equipo comercial pueda atender tu solicitud.')]),
 ('HD100 PRO', '', '', []),
]
articles = []
for model, title, excerpt, sections in topics:
    p = PRODUCTS[model]
    article = next(a.copy() for a in CMS['articles'] if a['slug'] == f"{model.lower().replace(' ', '-')}-datos-para-cotizar")
    articles.append(article)
    write(article['slug'] + '.md', f"# {article['title']}\n\nEstado: publicado en Django; requiere recompilar y desplegar para actualizar el sitio estático.\n\n{article['excerpt']}\n\n{article['body']}\n\nFuente: contenido actual del CMS.")
write('articulos-cms-publicados.json', json.dumps(articles, ensure_ascii=False, indent=2))

posts = [
 ('M108S','Elige el tractor con tu trabajo en mente.','El Kubota M108S publicado en Morgillo registra 108 HP de potencia neta y transmisión de 16 marchas adelante y 16 en reversa. Revisa su ficha y solicita tu cotización indicando tu ciudad.','Ficha y botón Solicitar cotización'),
 ('SK210','Revisa la Kobelco SK210 para tu próxima obra.','Consulta la ficha de esta excavadora hidráulica sobre orugas. Cuéntanos el trabajo que necesitas realizar y la ubicación del proyecto para preparar tu consulta comercial.','Cotizar la SK210'),
 ('HD100 PRO','¿Estás evaluando una BULL HD100 Pro?','Su ficha 2026 publica una profundidad máxima de excavación estándar de 4,77 m. La extensión hasta 5,83 m y el cucharón 6 en 1 son opciones que debes confirmar en tu propuesta. Revisa la configuración y consulta precio y disponibilidad con Morgillo.','Solicitar cotización'),
 ('M108S','Antes de cotizar, identifica tu implemento.','Si consultas por un Kubota M108S, indica qué implemento utilizarás y qué labor realizarás. Así podemos revisar contigo la configuración y compatibilidad.','Ver ficha del M108S'),
 ('SK210','La configuración también cuenta.','La SK210 publicada por Morgillo registra pluma estándar de 5,65 m y brazo estándar de 2,94 m. Revisa su documentación y confirma con el asesor la configuración de la propuesta.','Consultar por la SK210'),
 ('HD100 PRO','Compara la propuesta completa de tu retroexcavadora.','Consulta qué configuración y accesorios incluye la BULL HD100 Pro ofrecida, además del precio vigente y la disponibilidad. Puedes iniciar tu solicitud desde su ficha.','Abrir el cotizador'),
 ('M108S','Cotiza desde el campo o desde tu oficina.','En la ficha del Kubota M108S puedes solicitar cotización como persona o empresa. Prepara tus datos de contacto y ciudad para continuar con el equipo comercial.','Cotizar en la web'),
 ('SK210','Lleva los datos de tu obra a la consulta.','Indica ubicación, material de trabajo y restricciones de acceso al evaluar una Kobelco SK210. Revisa la ficha y comparte tus requisitos con Morgillo.','Ver ficha y cotizar'),
 ('HD100 PRO','Revisa la documentación de la BULL HD100 Pro.','En la web de Morgillo encontrarás su ficha, fotografías y la opción para solicitar cotización. Consulta con el asesor las condiciones de la oferta para tu proyecto.','Consultar HD100'),
 ('M108S','Ten lista la información para comparar tractores.','Además del modelo, pide confirmar configuración, implementos compatibles y condiciones de entrega. Empieza revisando el Kubota M108S en el catálogo de Morgillo.','Ver M108S'),
 ('SK210','Una ficha para revisar con tu equipo.','Comparte la página de la Kobelco SK210 con quien evalúa la compra. Allí pueden consultar la documentación y enviar la solicitud de cotización.','Revisar SK210'),
 ('HD100 PRO','Cuéntanos dónde trabajará tu equipo.','Al consultar por una BULL HD100 Pro, indica la ciudad y las tareas del proyecto. Revisa su ficha y solicita atención comercial desde la web de Morgillo.','Cotizar HD100'),
]
rows=[]
for i,(model,title,body,cta) in enumerate(posts):
    source=['facebook','linkedin','facebook'][i%3]
    p=PRODUCTS[model]
    url=tracked(product_url(p),source,'organic_social','maquinaria_consultas',f'pieza_{i+1:02d}_{model.lower().replace(' ', '-')}')
    rows.append({'semana':i//3+1,'orden':i+1,'canal':source,'titulo':title,'texto':body,'cta':cta,'enlace':url,'recurso_existente':p['images'][0]['url'],'estado':'Preparado; no publicado'})
csvfile('publicaciones-4-semanas.csv', rows)
write('publicaciones.md', '# 12 publicaciones listas para adaptar al canal\n\nUsar fotos existentes del modelo indicado. No se programó ni publicó contenido. En Instagram/TikTok, utilizar el enlace en la ubicación que permita el canal; un enlace en el pie de foto puede no ser pulsable.\n\n'+'\n\n'.join(f"## Semana {r['semana']} · Pieza {r['orden']} · {r['canal']}\n\n{r['titulo']}\n\n{r['texto']}\n\n{r['cta']}: {r['enlace']}\n\nRecurso: {r['recurso_existente']}" for r in rows))
csvfile('seguimiento-comercial-plantilla.csv', [], ['id_lead_CRM','fecha_ingreso','canal_declarado','campana_si_se_conoce','modelo','ciudad','asesor','estado','fecha_primera_respuesta','fecha_cotizacion','proximo_contacto','fecha_cierre','resultado','motivo_perdida'])
write('index.html', '<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Kit comercial Morgillo</title><style>body{font:17px/1.6 system-ui;max-width:950px;margin:40px auto;padding:20px;color:#17243a}a{color:#ad1020}li{margin:12px 0}table{border-collapse:collapse;width:100%;font-size:14px}td,th{padding:12px;border:1px solid #ddd;text-align:left;overflow-wrap:anywhere}h1{color:#ad1020}</style><h1>Kit de captación Morgillo</h1><p>Material local preparado a partir del CMS y Search Console. No publica cambios en la web ni en redes.</p><ul>'+''.join(f'<li><a href="{html.escape(p.name)}">{html.escape(p.name)}</a></li>' for p in sorted(DEST.iterdir()) if p.suffix in ['.md','.csv','.json'])+'</ul><h2>Enlaces medibles para copiar</h2><table><tr><th>Canal</th><th>Contenido</th><th>Enlace</th></tr>'+''.join('<tr><td>'+html.escape(r['canal'])+'</td><td>'+html.escape(r['contenido'])+'</td><td><a href="'+html.escape(r['enlace'])+'">'+html.escape(r['enlace'])+'</a></td></tr>' for r in links)+'</table></html>')
assert len(links) == 33
assert len(rows) == 12 and len(articles) == 3
for row in links:
    url = urlsplit(row['enlace'])
    assert url.hostname == 'morgillo.pe' and 'utm_source=' in url.query and 'utm_campaign=' in url.query
    assert (ROOT / 'out' / url.path.lstrip('/') / 'index.html').is_file(), row
for article in articles:
    assert set(article) == {'slug','title','excerpt','body','image','publishedAt','published'}
    assert (ROOT / 'public' / article['image'].lstrip('/')).is_file()
print(json.dumps({'trackedLinks':len(links),'branchRecords':len(branches),'posts':len(rows),'articles':len(articles),'validation':'OK; exported destinations and existing images verified'},ensure_ascii=False))
