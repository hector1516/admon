"""PDFs de asistencia (semanal general y mensual por usuario) con estilo ECCSA.

Reutiliza el lenguaje visual de los reportes de servicio: encabezado con logo
ECCSA, título, periodo, barras de sección oscuras, tablas limpias y pie de
página numerado. Los datos llegan ya calculados por `asistencia_semanal.py`.
"""

import io
import os
from datetime import date, datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

try:
    from api.pdf_reporte import _PDF_FONT, _PDF_FONT_BOLD, _normalize_image_for_pdf
except Exception:  # pragma: no cover - fallback si cambia la estructura
    _PDF_FONT = "Helvetica"
    _PDF_FONT_BOLD = "Helvetica-Bold"
    _normalize_image_for_pdf = None

PAGE_W, PAGE_H = letter
MARGIN_X = 28
CONTENT_W = PAGE_W - MARGIN_X * 2

C_ORANGE = colors.HexColor("#FF6B00")
C_ORANGE_SOFT = colors.HexColor("#FFF7ED")
C_ORANGE_BORDER = colors.HexColor("#FDBA74")
C_DARK = colors.HexColor("#1E293B")
C_TEXT = colors.HexColor("#334155")
C_MUTED = colors.HexColor("#64748B")
C_LIGHT = colors.HexColor("#F8FAFC")
C_BORDER = colors.HexColor("#E2E8F0")
C_GREEN = colors.HexColor("#15803D")
C_GREEN_BG = colors.HexColor("#F0FDF4")

DIAS_SEMANA = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]


def _esc(valor):
    return escape(str(valor if valor is not None else ""))


def _fecha_corta_es(valor):
    """'2026-12-22' -> '22 dic 2026'."""
    if not valor:
        return ""
    try:
        d = date.fromisoformat(str(valor)[:10])
    except Exception:
        return str(valor)
    return f"{d.day:02d} {MESES[d.month - 1][:3]} {d.year}"


def _fecha_ddmmyyyy(valor):
    if not valor:
        return ""
    try:
        d = date.fromisoformat(str(valor)[:10])
    except Exception:
        return str(valor)
    return d.strftime("%d/%m/%Y")


def _fmt_horas(valor):
    try:
        horas = float(valor or 0)
    except (TypeError, ValueError):
        horas = 0.0
    texto = f"{horas:.2f}".rstrip("0").rstrip(".")
    return f"{texto or '0'} h"


def _logo_path():
    here = os.path.dirname(os.path.abspath(__file__))
    for candidato in (
        "/eccsa_logo.png",
        os.path.join(here, "..", "eccsa_logo.png"),
        os.path.join(os.getcwd(), "eccsa_logo.png"),
        "eccsa_logo.png",
    ):
        if candidato and os.path.exists(candidato):
            return candidato
    return None


def _logo_flowable(width=126, height=45):
    ruta = _logo_path()
    if ruta:
        try:
            with open(ruta, "rb") as f:
                raw = f.read()
            if _normalize_image_for_pdf is not None:
                data = _normalize_image_for_pdf(raw, max_dim=360, quality=80)
            else:
                data = io.BytesIO(raw)
            return RLImage(data, width=width, height=height)
        except Exception:
            try:
                return RLImage(ruta, width=width, height=height)
            except Exception:
                pass
    return Paragraph(
        "<b>ECCSA</b>",
        ParagraphStyle(
            "LogoFallback",
            fontName=_PDF_FONT_BOLD,
            fontSize=18,
            leading=21,
            textColor=C_DARK,
        ),
    )


class AsistenciaNumberedCanvas(canvas.Canvas):
    """Canvas con pie de página ECCSA y numeración."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_footer(num_pages)
            super().showPage()
        super().save()

    def draw_footer(self, page_count):
        self.saveState()
        self.setStrokeColor(C_BORDER)
        self.setLineWidth(0.5)
        self.line(MARGIN_X, 29, PAGE_W - MARGIN_X, 29)
        self.setFont(_PDF_FONT, 6.6)
        self.setFillColor(C_MUTED)
        self.drawString(
            MARGIN_X,
            19,
            "ECCSA Automation · Soluciones en automatización y control · "
            "Fray Luis de León 1713, Jardín Español, Monterrey, N.L., C.P. 64820 · www.ecc-sa.com.mx",
        )
        self.drawRightString(
            PAGE_W - MARGIN_X,
            19,
            f"Página {self._pageNumber} de {page_count}",
        )
        self.restoreState()


def _base_styles():
    return {
        "title": ParagraphStyle(
            "AsisTitle",
            fontName=_PDF_FONT_BOLD,
            fontSize=12.8,
            leading=15.2,
            textColor=C_DARK,
        ),
        "subtitle": ParagraphStyle(
            "AsisSubtitle",
            fontName=_PDF_FONT_BOLD,
            fontSize=8.5,
            leading=11,
            textColor=C_MUTED,
        ),
        "right": ParagraphStyle(
            "AsisRight",
            fontName=_PDF_FONT,
            fontSize=8,
            leading=11,
            textColor=C_MUTED,
            alignment=2,
        ),
        "owner": ParagraphStyle(
            "AsisOwner",
            fontName=_PDF_FONT_BOLD,
            fontSize=5.8,
            leading=7.0,
            textColor=C_DARK,
        ),
        "section": ParagraphStyle(
            "AsisSection",
            fontName=_PDF_FONT_BOLD,
            fontSize=10,
            leading=12.5,
            textColor=colors.white,
        ),
        "body": ParagraphStyle(
            "AsisBody",
            fontName=_PDF_FONT,
            fontSize=8.5,
            leading=11,
            textColor=C_TEXT,
        ),
        "body_bold": ParagraphStyle(
            "AsisBodyBold",
            fontName=_PDF_FONT_BOLD,
            fontSize=8.5,
            leading=11,
            textColor=C_TEXT,
        ),
        "small": ParagraphStyle(
            "AsisSmall",
            fontName=_PDF_FONT,
            fontSize=7.2,
            leading=9,
            textColor=C_MUTED,
        ),
        "note": ParagraphStyle(
            "AsisNote",
            fontName=_PDF_FONT,
            fontSize=7.2,
            leading=9.5,
            textColor=C_MUTED,
        ),
        "th": ParagraphStyle(
            "AsisTH",
            fontName=_PDF_FONT_BOLD,
            fontSize=7.2,
            leading=8.8,
            textColor=colors.white,
            alignment=1,
        ),
        "th_left": ParagraphStyle(
            "AsisTHLeft",
            fontName=_PDF_FONT_BOLD,
            fontSize=7.2,
            leading=8.8,
            textColor=colors.white,
            alignment=0,
        ),
        "cell": ParagraphStyle(
            "AsisCell",
            fontName=_PDF_FONT,
            fontSize=7.4,
            leading=9,
            textColor=C_TEXT,
            alignment=1,
        ),
        "cell_left": ParagraphStyle(
            "AsisCellLeft",
            fontName=_PDF_FONT,
            fontSize=7.6,
            leading=9,
            textColor=C_TEXT,
            alignment=0,
        ),
    }


def _header(titulo, subtitulo, etiqueta, valor, meta, st):
    left = [
        _logo_flowable(),
        Spacer(1, 2),
        Paragraph("Oscar Noe Castillo Zavala · RFC: CAZO670914BK8", st["owner"]),
    ]
    title_cell = [
        Paragraph(titulo, st["title"]),
        Spacer(1, 2),
        Paragraph(subtitulo, st["subtitle"]),
    ]
    right_html = (
        f"<font size='7' color='#64748B'>{_esc(etiqueta)}</font><br/>"
        f"<font size='12.5' color='#FF6B00'><b>{_esc(valor)}</b></font>"
    )
    if meta:
        right_html += f"<br/><font size='7' color='#64748B'>{_esc(meta)}</font>"
    header_table = Table(
        [[left, title_cell, Paragraph(right_html, st["right"])]],
        colWidths=[134, 262, CONTENT_W - 396],
    )
    header_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (2, 0), (2, 0), "RIGHT"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    divider = Table([[""]], colWidths=[CONTENT_W])
    divider.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, -1), 1.5, C_ORANGE),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return [header_table, Spacer(1, 5), divider, Spacer(1, 10)]


def _section_bar(texto, st):
    bar = Table([[Paragraph(texto, st["section"])]], colWidths=[CONTENT_W])
    bar.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_DARK),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return bar


def _metricas(items, st):
    """items: lista de (etiqueta, valor)."""
    celdas = []
    for etiqueta, valor in items:
        html = (
            f"<font size='6.8' color='#64748B'>{_esc(str(etiqueta).upper())}</font><br/>"
            f"<font size='15' color='#1E293B'><b>{_esc(valor)}</b></font>"
        )
        celdas.append(Paragraph(html, st["body"]))
    tabla = Table([celdas], colWidths=[CONTENT_W / len(celdas)] * len(celdas))
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_ORANGE_SOFT),
        ("BOX", (0, 0), (-1, -1), 0.75, C_ORANGE_BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, C_ORANGE_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return tabla


def _doc(buffer, title):
    return SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=MARGIN_X,
        rightMargin=MARGIN_X,
        topMargin=26,
        bottomMargin=40,
        title=title,
        author="ECCSA Automation",
        subject="Reporte de asistencia",
        creator="Admon · ECCSA Automation",
    )


def build_asistencia_semanal_pdf(data):
    """PDF de la semana visible: todos los usuarios activos."""
    st = _base_styles()
    semana_ini = data.get("semana") or ""
    semana_fin = data.get("semana_fin") or ""
    usuarios = data.get("usuarios") or []
    dias_semana = data.get("dias") or []
    total_usuarios = int(data.get("total_usuarios") or len(usuarios))
    con_registro = int(data.get("con_registro") or 0)
    horas_equipo = sum(float(u.get("horas_totales") or 0) for u in usuarios)

    iso = None
    try:
        iso = date.fromisoformat(str(semana_ini)[:10]).isocalendar()
    except Exception:
        pass
    etiqueta_semana = f"Semana {iso.week}" if iso else "Semana"

    buffer = io.BytesIO()
    doc = _doc(buffer, f"Asistencia semanal {semana_ini} al {semana_fin}")
    story = []

    story += _header(
        "REPORTE DE ASISTENCIA SEMANAL",
        "CONTROL DE ASISTENCIA POR RED · TODOS LOS USUARIOS",
        "PERIODO",
        etiqueta_semana,
        f"{_fecha_corta_es(semana_ini)} – {_fecha_corta_es(semana_fin)}",
        st,
    )

    story.append(_section_bar("RESUMEN DEL PERIODO", st))
    story.append(Spacer(1, 5))
    story.append(_metricas([
        ("Usuarios activos", total_usuarios),
        ("Con registro", con_registro),
        ("Sin registro", max(0, total_usuarios - con_registro)),
        ("Horas totales", _fmt_horas(horas_equipo)),
    ], st))
    story.append(Spacer(1, 10))

    story.append(_section_bar("DETALLE DE ASISTENCIA", st))
    story.append(Spacer(1, 5))

    encabezado = [Paragraph("Usuario", st["th_left"])]
    for fecha_txt in dias_semana:
        try:
            d = date.fromisoformat(str(fecha_txt)[:10])
            dia_nombre = DIAS_SEMANA[d.weekday()][:3].upper()
            dia_fecha = d.strftime("%d/%m")
        except Exception:
            dia_nombre = "DÍA"
            dia_fecha = str(fecha_txt)[-5:]
        encabezado.append(Paragraph(
            f"{dia_nombre}<br/><font size='6.2' color='#CBD5E1'>{dia_fecha}</font>",
            st["th"],
        ))
    encabezado.append(Paragraph("Días", st["th"]))
    encabezado.append(Paragraph("Horas", st["th"]))

    filas = [encabezado]
    estilos_filas = []
    for idx, u in enumerate(usuarios, start=1):
        macs = u.get("macs") or []
        mac_txt = macs[0] if macs else "Sin dispositivo asignado"
        usuario_html = (
            f"<b>{_esc(u.get('nombre') or '(sin usuario)')}</b><br/>"
            f"<font size='6.4' color='#64748B'>{_esc(mac_txt)}</font>"
        )
        fila = [Paragraph(usuario_html, st["cell_left"])]
        dias_u = u.get("dias") or []
        for col_idx, d in enumerate(dias_u, start=1):
            eventos = int(d.get("eventos") or 0)
            if eventos:
                entrada = d.get("entrada") or "—"
                if d.get("salida"):
                    segunda = d.get("salida")
                    segundo_color = "#64748B"
                elif d.get("estado") == "EN_SITIO":
                    segunda = "En sitio"
                    segundo_color = "#15803D"
                else:
                    segunda = "Sin salida"
                    segundo_color = "#B45309"
                celda_html = (
                    f"<b>{_esc(entrada)}</b><br/>"
                    f"<font size='6.6' color='{segundo_color}'>{_esc(segunda)}</font>"
                )
                if d.get("tiene_reporte"):
                    celda_html += "<br/><font size='5.8' color='#C2410C'><b>Reporte</b></font>"
                estilos_filas.append(("BACKGROUND", (col_idx, idx), (col_idx, idx), C_GREEN_BG))
            elif float(d.get("horas") or 0) > 0:
                celda_html = (
                    f"<b>Reporte</b><br/>"
                    f"<font size='6.6' color='#9A3412'>{_esc(_fmt_horas(d.get('horas')))}</font>"
                )
                estilos_filas.append(("BACKGROUND", (col_idx, idx), (col_idx, idx), C_ORANGE_SOFT))
            else:
                celda_html = "<font color='#94A3B8'>—</font>"
            fila.append(Paragraph(celda_html, st["cell"]))
        fila.append(Paragraph(f"<b>{u.get('dias_con_registro', 0)}/7</b>", st["cell"]))
        fila.append(Paragraph(f"<b>{_esc(_fmt_horas(u.get('horas_totales')))}</b>", st["cell"]))
        filas.append(fila)

    anchos = [118] + [48] * 7 + [42] + [60]
    tabla = Table(filas, colWidths=anchos, repeatRows=1)
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), C_DARK),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.35, C_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, C_LIGHT]),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        *estilos_filas,
    ]))
    story.append(tabla)
    story.append(Spacer(1, 9))
    story.append(Paragraph(
        "<b>Nota:</b> las horas salen de la presencia detectada por la red de la oficina "
        "más los reportes de servicio firmados, considerando sus traslados y descontando "
        "una comida por día cuando aplica. Una raya (—) significa que ese día no hubo "
        "registro. Esta información es orientativa y no sustituye un registro oficial de asistencia.",
        st["note"],
    ))
    story.append(Spacer(1, 5))
    story.append(Paragraph(
        f"Generado el {datetime.now().strftime('%d/%m/%Y %H:%M')} desde Admon · ECCSA Automation.",
        st["note"],
    ))

    doc.build(story, canvasmaker=AsistenciaNumberedCanvas)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes


def build_asistencia_mensual_pdf(data):
    """PDF mensual de un solo usuario."""
    st = _base_styles()
    usuario = data.get("usuario") or {}
    nombre = usuario.get("nombre") or "(sin usuario)"
    macs = usuario.get("macs") or []
    mac_txt = ", ".join(macs) if macs else "Sin dispositivo asignado"
    dias = data.get("dias") or []
    inicio = data.get("desde") or ""
    fin = data.get("hasta") or ""
    mes_nombre = data.get("mes_nombre") or ""

    con_registro = sum(
        1 for d in dias
        if int(d.get("eventos") or 0) > 0 or float(d.get("horas") or 0) > 0
    )
    sin_registro = max(0, len(dias) - con_registro)
    horas_totales = data.get("horas_totales")
    if horas_totales is None:
        horas_totales = sum(float(d.get("horas") or 0) for d in dias)

    buffer = io.BytesIO()
    doc = _doc(buffer, f"Asistencia mensual · {nombre} · {mes_nombre}")
    story = []

    story += _header(
        "REPORTE DE ASISTENCIA MENSUAL",
        "CONTROL DE ASISTENCIA POR RED · REPORTE POR USUARIO",
        "MES",
        mes_nombre or data.get("mes") or "",
        f"{_fecha_corta_es(inicio)} – {_fecha_corta_es(fin)}",
        st,
    )

    story.append(_section_bar("DATOS DEL COLABORADOR", st))
    story.append(Spacer(1, 5))
    datos_colab = Table(
        [
            [Paragraph("<b>Colaborador:</b>", st["body_bold"]), Paragraph(_esc(nombre), st["body"])],
            [Paragraph("<b>Dispositivo(s) de red:</b>", st["body_bold"]), Paragraph(_esc(mac_txt), st["body"])],
            [Paragraph("<b>Periodo:</b>", st["body_bold"]),
             Paragraph(f"{_fecha_ddmmyyyy(inicio)} al {_fecha_ddmmyyyy(fin)}", st["body"])],
            [Paragraph("<b>Generado:</b>", st["body_bold"]),
             Paragraph(datetime.now().strftime("%d/%m/%Y %H:%M"), st["body"])],
        ],
        colWidths=[132, CONTENT_W - 132],
    )
    datos_colab.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_LIGHT),
        ("BOX", (0, 0), (-1, -1), 0.5, C_BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.35, C_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(datos_colab)
    story.append(Spacer(1, 10))

    story.append(_section_bar("RESUMEN DEL PERIODO", st))
    story.append(Spacer(1, 5))
    story.append(_metricas([
        ("Días con registro", con_registro),
        ("Días sin registro", sin_registro),
        ("Horas totales", _fmt_horas(horas_totales)),
        ("Días del periodo", len(dias)),
    ], st))
    story.append(Spacer(1, 10))

    story.append(_section_bar("DETALLE DIARIO", st))
    story.append(Spacer(1, 5))

    encabezado = [
        Paragraph("Fecha", st["th_left"]),
        Paragraph("Entrada", st["th"]),
        Paragraph("Salida", st["th"]),
        Paragraph("Horas", st["th"]),
        Paragraph("Estado", st["th"]),
    ]
    filas = [encabezado]
    for idx, d in enumerate(dias, start=1):
        fecha_txt = d.get("fecha") or ""
        try:
            fecha_d = date.fromisoformat(str(fecha_txt)[:10])
            dia_nombre = DIAS_SEMANA[fecha_d.weekday()]
            fecha_html = (
                f"<b>{fecha_d.strftime('%d/%m/%Y')}</b><br/>"
                f"<font size='6.5' color='#64748B'>{dia_nombre}</font>"
            )
        except Exception:
            fecha_html = f"<b>{_esc(fecha_txt)}</b>"
        eventos = int(d.get("eventos") or 0)
        horas_txt = _fmt_horas(d.get("horas"))
        tiene_reporte = bool(d.get("tiene_reporte"))
        if eventos:
            entrada = d.get("entrada") or "—"
            salida = d.get("salida") or "—"
            estado = d.get("estado") or "CON_REGISTRO"
            if tiene_reporte:
                estado_txt = "Con registro + reporte"
                estado_color = "#C2410C"
            elif estado == "EN_SITIO":
                estado_txt = "En sitio"
                estado_color = "#15803D"
            else:
                estado_txt = "Con registro"
                estado_color = "#15803D"
        elif tiene_reporte or float(d.get("horas") or 0) > 0:
            entrada = "—"
            salida = "—"
            estado_txt = "Reporte"
            estado_color = "#C2410C"
        else:
            entrada = "—"
            salida = "—"
            estado_txt = "Sin registro"
            estado_color = "#94A3B8"
        filas.append([
            Paragraph(fecha_html, st["cell_left"]),
            Paragraph(_esc(entrada), st["cell"]),
            Paragraph(_esc(salida), st["cell"]),
            Paragraph(_esc(horas_txt), st["cell"]),
            Paragraph(f"<font color='{estado_color}'><b>{_esc(estado_txt)}</b></font>", st["cell"]),
        ])

    tabla = Table(filas, colWidths=[110, 78, 78, 64, CONTENT_W - 330], repeatRows=1)
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), C_DARK),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.35, C_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, C_LIGHT]),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]))
    story.append(tabla)
    story.append(Spacer(1, 9))
    story.append(Paragraph(
        "<b>Nota:</b> las horas salen de la presencia detectada por la red de la oficina "
        "más los reportes de servicio firmados, considerando sus traslados y descontando "
        "una comida por día cuando aplica. La información es orientativa y no sustituye "
        "un registro oficial de asistencia.",
        st["note"],
    ))
    story.append(Spacer(1, 5))
    story.append(Paragraph(
        f"Generado el {datetime.now().strftime('%d/%m/%Y %H:%M')} desde Admon · ECCSA Automation.",
        st["note"],
    ))

    doc.build(story, canvasmaker=AsistenciaNumberedCanvas)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
