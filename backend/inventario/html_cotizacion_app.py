"""HTML imprimible de proformas, tomando las clases/CSS de la app antigua.

El HTML siempre se genera en servidor a partir de precios verificados.
La plantilla exacta (logos, marcas, bancos y condiciones) debe validarse
visualmente contra PDFs de referencia antes de pasar a producción.
"""
from decimal import Decimal
from html import escape
from pathlib import Path

CSS_PATH = Path(__file__).with_name('quote_app.css')


def e(v):
    return escape(str(v if v is not None else ''), quote=True)


def precio(valor):
    return 'USD {:,.2f}'.format(Decimal(str(valor)))


def _hoja(contenido, marca, empresa, tipo):
    return (
        '<article class="sheet '+e(tipo)+'" style="--accent:#B60D20;--dark:#12354C">'
        '<header><div class="brand-wordmark">'+e(marca)+'</div>'
        '<div class="importer">MORGILLO · DESDE 1980</div></header>'
        +contenido+
        '<footer><div class="footer-brand">'+e(marca)+' · '+e(empresa)+'</div></footer></article>'
    )


def _cover(linea, snapshot, numero):
    empresa = snapshot['emisor']; cliente = snapshot['cliente']; fecha = snapshot['fecha_emision'][:10]
    filas = [
        ('Señor(a)', cliente['nombre']), ('DNI / RUC', cliente['documento']),
        ('Dirección', cliente['direccion']), ('Atención', cliente['atencion']),
        ('Celular', cliente['telefono']),
    ]
    cliente_html = ''.join('<div>'+e(k)+': <span>'+e(v or '________________')+'</span></div>' for k,v in filas)
    taxe = {
        'excluded': 'IGV no incluido (sin sumar)', 'included': 'IGV incluido en precio',
        'added': 'IGV agregado 18 %', 'exempt': 'Exonerado de IGV',
    }[linea['tax_mode']]
    texto = (
        '<div class="company"><b>'+e(empresa['razon_social'])+'</b><div>R.U.C. '+e(empresa['ruc'])+'</div></div>'
        '<div class="customer"><div class="customer-head"><b>DATOS DEL CLIENTE</b><b>FECHA / REFERENCIA</b></div>'
        '<div class="customer-body"><div>'+cliente_html+'</div><div>Perú<br><br>'
        +e(fecha)+'<br><b>'+e(numero)+'</b></div></div></div>'
        '<div class="hero"><div class="photo-panel"><div style="padding:10mm;text-align:center">'
        '<h2>'+e(linea['marca'])+'</h2><p>'+e(linea['modelo'])+'</p>'
        '</div></div><div class="price-panel"><h1>'+e(linea['nombre']).upper()+'</h1>'
        '<h2>MODELO '+e(linea['modelo'])+'</h2><div class="price-label">IMPORTE DEL EQUIPO</div>'
        '<div class="price">'+precio(linea['total'])+'</div><p class="tax-note">'+e(taxe)+'</p></div></div>'
        '<div class="proposal"><div class="bar"><b>RESUMEN DE LA PROPUESTA</b></div>'
        '<div class="summary"><div><em>MARCA</em><b>'+e(linea['marca'])+'</b></div>'
        '<div><em>MODELO</em><b>'+e(linea['modelo'])+'</b></div>'
        '<div><em>CANTIDAD</em><b>'+e(linea['cantidad'])+'</b></div></div></div>'
        '<p class="delivery">Cotización comercial sujeta a disponibilidad y condiciones acordadas.</p>'
    )
    return _hoja(texto, linea['marca'], empresa['razon_social'], 'cover')


def _tecnico(linea, empresa):
    specs = linea.get('especificaciones') or []
    desc = linea.get('descripcion') or ''
    if not specs and not desc:
        return ''
    cards = []
    if desc:
        cards.append('<div class="spec-card"><h3>DESCRIPCIÓN</h3><div class="spec-body">'+e(desc)+'</div></div>')
    for spec in specs:
        cards.append('<div class="spec-card"><h3>'+e(spec['label'])+'</h3><div class="spec-body">'+e(spec['value'])+' '+e(spec['unit'])+'</div></div>')
    cols = '<div>'+''.join(cards[::2])+'</div><div>'+''.join(cards[1::2])+'</div>'
    body = ('<div class="page-heading"><h2>FICHA TÉCNICA</h2><p>Especificaciones del equipo cotizado.</p></div>'
            '<div class="spec-grid">'+cols+'</div>'
            '<div class="identification"><div class="bar"><b>IDENTIFICACIÓN DEL PRODUCTO</b></div>'
            '<div class="identity-row">'
            '<div><em>MARCA</em><b>'+e(linea['marca'])+'</b></div>'
            '<div><em>MODELO</em><b>'+e(linea['modelo'])+'</b></div></div></div>')
    return _hoja(body, linea['marca'], empresa, 'technical')


def _comercial(linea, snapshot, numero):
    empresa = snapshot['emisor']; name = empresa['razon_social']
    filas = [
        ('Empresa emisora', name), ('RUC', empresa['ruc']),
        ('Zona', 'Selva' if snapshot['zona']=='S' else 'Costa'),
        ('Moneda', 'USD'), ('Numeración', numero),
        ('Tratamiento IGV', linea['tax_mode']),
    ]
    # MORGILLO_ONE_FLUJOS_PDF_CONDICIONES_V1
    condiciones = snapshot.get('condiciones_comerciales') or {}
    if condiciones.get('vigencia_dias'):
        filas.append(('Vigencia de la oferta', str(condiciones['vigencia_dias']) + ' dias'))
    if condiciones.get('garantia'):
        filas.append(('Garantia', condiciones['garantia']))
    if condiciones.get('entrega'):
        filas.append(('Entrega', condiciones['entrega']))
    offer = ''.join('<tr><th>'+e(k)+'</th><td>'+e(v)+'</td></tr>' for k,v in filas)
    totals = '<tr><td>Precio unitario configurado × '+e(linea['cantidad'])+'</td><td>'+precio(Decimal(linea['precio_unitario_configurado'])*linea['cantidad'])+'</td></tr>'
    for option in linea['opciones']:
        totals += '<tr><td>Incluye '+e(option['nombre'])+'</td><td>'+precio(option['precio'])+' / unidad</td></tr>'
    descuento = linea.get('descuento_aprobado')
    if descuento:
        totals += ('<tr><td>Descuento aprobado ('+e(descuento['porcentaje'])+' %)</td><td>-'+precio(descuento['monto_total'])+'</td></tr>')
    totals += ('<tr><td>Base</td><td>'+precio(linea['base'])+'</td></tr>'
               '<tr><td>IGV</td><td>'+precio(linea['igv'])+'</td></tr>'
               '<tr><td><b>TOTAL</b></td><td><b>'+precio(linea['total'])+'</b></td></tr>')
    bank = e(empresa.get('datos_bancarios', '')).replace('\n','<br>')
    notes = e(snapshot.get('notas', '')).replace('\n','<br>')
    body = ('<div class="page-heading"><h2>CONDICIONES COMERCIALES</h2></div>'
            '<div class="offer"><div class="bar"><b>CONDICIONES DE LA OFERTA</b></div>'
            '<table class="offer-table">'+offer+'</table>'
            '<table class="financial">'+totals+'</table></div>'
            '<div class="bank-section"><div class="bar"><b>CUENTAS BANCARIAS</b></div><p>'+bank+'</p></div>'
            '<p class="extra">'+notes+'</p>'
            '<div class="thanks"><b>Gracias por considerar a '+e(name)+'</b><div>'+e(empresa.get('pie_documento', ''))+'</div></div>')
    return _hoja(body, linea['marca'], name, 'commercial')


def generar_html_cotizacion(snapshot, *, numero):
    style = CSS_PATH.read_text(encoding='utf-8')
    # El CSS original inserta estos tokens desde Node; Django hace lo mismo.
    style = style.replace('ACCENT_COLOR','var(--accent)').replace('DARK_COLOR','var(--dark)')
    hojas=[]
    for linea in snapshot['lineas']:
        hojas.append(_cover(linea,snapshot,numero))
        detalle = _tecnico(linea,snapshot['emisor']['razon_social'])
        if detalle:
            hojas.append(detalle)
        hojas.append(_comercial(linea,snapshot,numero))
    return ('<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Proforma '
            +e(numero)+'</title><style>'+style+'</style></head><body>'+''.join(hojas)+'</body></html>')
