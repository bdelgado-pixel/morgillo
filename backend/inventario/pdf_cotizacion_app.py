"""Render de proformas A4 a partir del HTML inmutable del backend."""

class RenderizadorPDFNoDisponible(Exception):
    pass


def generar_pdf_cotizacion(html):
    try:
        from weasyprint import HTML
    except (ImportError, OSError) as exc:
        raise RenderizadorPDFNoDisponible(
            'No está disponible el motor WeasyPrint en el entorno Django.'
        ) from exc

    def rechazar_recursos_externos(url, *args, **kwargs):
        raise ValueError('No se permiten recursos externos en las proformas.')

    try:
        pdf = HTML(string=html, url_fetcher=rechazar_recursos_externos).write_pdf()
    except Exception as exc:
        raise RenderizadorPDFNoDisponible('Falló el renderizado PDF de la proforma.') from exc
    if not pdf.startswith(b'%PDF-') or len(pdf) < 1000:
        raise RenderizadorPDFNoDisponible('El PDF generado no es válido.')
    return pdf
