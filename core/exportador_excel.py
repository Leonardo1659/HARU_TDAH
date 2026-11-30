"""
Exportador Profesional Nativo a Excel (.xlsx) sin Dependencias Externas — Asistente TDAH "Haru"
Universidad Salesiana de Bolivia - Ingeniería de Sistemas

Genera libros `.xlsx` (OOXML estándar) en Python puro usando `zipfile`, completamente
compatibles con Microsoft Excel (Bolivia/Latam/EE.UU.), LibreOffice Calc y Google Sheets,
con 3 hojas ordenadas por columnas, encabezados estilizados, filas alternadas, anchos
autoajustados y protección OWASP contra Formula Injection.
"""

from __future__ import annotations

import os
import re
import zipfile
from typing import Any, Dict, List, Optional, Tuple
from xml.sax.saxutils import escape as _xml_escape


def _sanitizar_celda_excel(valor: Any) -> Any:
    """Previene Formula Injection (OWASP) en Excel/Calc sin alterar números."""
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return valor
    txt = re.sub(r"[\r\n]+", " ", str(valor if valor is not None else "")).strip()
    if txt and txt[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{txt}"
    return txt


def _formatear_duracion_excel(segundos: int) -> str:
    seg = max(0, int(segundos or 0))
    if seg < 60:
        return f"{seg}s"
    minutos, resto = divmod(seg, 60)
    if minutos < 60:
        return f"{minutos}m {resto:02d}s"
    horas, min_r = divmod(minutos, 60)
    return f"{horas}h {min_r:02d}m"


def _col_letra(indice_1: int) -> str:
    """Convierte índice 1-based de columna a letra Excel (1->A, 13->M, 27->AA)."""
    n = int(indice_1)
    letras = []
    while n > 0:
        n, rem = divmod(n - 1, 26)
        letras.append(chr(65 + rem))
    return "".join(reversed(letras))


# Índices de estilo definidos en `_STYLES_XML`:
# 0: General normal
# 1: Banner título (fondo #1D5250, texto blanco negrita 13pt, centrado vertical)
# 2: Sub-banner KPIs (fondo #DAF4F6, texto #113635 negrita 10pt, borde fino)
# 3: Encabezado tabla (fondo #2E7D7B, texto blanco negrita 11pt, centrado, borde fino)
# 4: Celda texto par (fondo #FFFFFF, borde fino, alineación izquierda)
# 5: Celda texto impar/zebra (fondo #EEF9F8, borde fino, alineación izquierda)
# 6: Celda numérica par (fondo #FFFFFF, borde fino, alineación derecha)
# 7: Celda numérica impar/zebra (fondo #EEF9F8, borde fino, alineación derecha)
# 8: Estado COMPLETADA (fondo #DCFCE7, texto #166534 negrita, centrado, borde fino)
# 9: Estado PARCIAL / aviso (fondo #FEF3C7, texto #92400E negrita, centrado, borde fino)

_CONTENT_TYPES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/worksheets/sheet3.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
</Types>"""

_RELS_ROOT_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>"""

_WORKBOOK_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
          xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets>
    <sheet name="Sesiones y Resumen" sheetId="1" r:id="rId1"/>
    <sheet name="Descansos" sheetId="2" r:id="rId2"/>
    <sheet name="Premios Canjeados" sheetId="3" r:id="rId3"/>
  </sheets>
</workbook>"""

_WORKBOOK_RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet3.xml"/>
  <Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"""

_STYLES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <fonts count="6">
    <font><sz val="10"/><name val="Segoe UI"/><color rgb="FF111827"/></font>
    <font><b/><sz val="13"/><name val="Segoe UI"/><color rgb="FFFFFFFF"/></font>
    <font><b/><sz val="10"/><name val="Segoe UI"/><color rgb="FF113635"/></font>
    <font><b/><sz val="10"/><name val="Segoe UI"/><color rgb="FFFFFFFF"/></font>
    <font><b/><sz val="10"/><name val="Segoe UI"/><color rgb="FF166534"/></font>
    <font><b/><sz val="10"/><name val="Segoe UI"/><color rgb="FF92400E"/></font>
  </fonts>
  <fills count="8">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF1D5250"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFDAF4F6"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF2E7D7B"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFEEF9F8"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFDCFCE7"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFFEF3C7"/></patternFill></fill>
  </fills>
  <borders count="2">
    <border><left/><right/><top/><bottom/><diagonal/></border>
    <border>
      <left style="thin"><color rgb="FF8FD3CE"/></left>
      <right style="thin"><color rgb="FF8FD3CE"/></right>
      <top style="thin"><color rgb="FF8FD3CE"/></top>
      <bottom style="thin"><color rgb="FF8FD3CE"/></bottom>
      <diagonal/>
    </border>
  </borders>
  <cellStyleXfs count="1">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0"/>
  </cellStyleXfs>
  <cellXfs count="10">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
    <xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1" applyAlignment="1">
      <alignment horizontal="left" vertical="center" wrapText="1"/>
    </xf>
    <xf numFmtId="0" fontId="2" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">
      <alignment horizontal="left" vertical="center" wrapText="1"/>
    </xf>
    <xf numFmtId="0" fontId="3" fillId="4" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">
      <alignment horizontal="center" vertical="center" wrapText="1"/>
    </xf>
    <xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyFont="1" applyBorder="1" applyAlignment="1">
      <alignment horizontal="left" vertical="center"/>
    </xf>
    <xf numFmtId="0" fontId="0" fillId="5" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">
      <alignment horizontal="left" vertical="center"/>
    </xf>
    <xf numFmtId="1" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyFont="1" applyBorder="1" applyAlignment="1">
      <alignment horizontal="right" vertical="center"/>
    </xf>
    <xf numFmtId="1" fontId="0" fillId="5" borderId="1" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">
      <alignment horizontal="right" vertical="center"/>
    </xf>
    <xf numFmtId="0" fontId="4" fillId="6" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">
      <alignment horizontal="center" vertical="center"/>
    </xf>
    <xf numFmtId="0" fontId="5" fillId="7" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">
      <alignment horizontal="center" vertical="center"/>
    </xf>
  </cellXfs>
</styleSheet>"""


def _celda_xml(ref: str, valor: Any, estilo: int) -> str:
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return f'<c r="{ref}" s="{estilo}" t="n"><v>{valor}</v></c>'
    limpio = _sanitizar_celda_excel(valor)
    return f'<c r="{ref}" s="{estilo}" t="inlineStr"><is><t>{_xml_escape(str(limpio))}</t></is></c>'


def _construir_hoja_xml(
    titulo_banner: str,
    fila_kpi: Optional[List[Tuple[str, Any]]],
    encabezados: List[str],
    filas_datos: List[List[Any]],
    columna_estado_idx: Optional[int] = None,
) -> str:
    num_cols = max(len(encabezados), 1)
    ultima_col = _col_letra(num_cols)

    # Anchos automáticos generosos para evitar ### o texto cortado en Excel
    anchos = [max(len(str(h)) + 4, 12) for h in encabezados]
    for fila in filas_datos:
        for i, val in enumerate(fila[:num_cols]):
            anchos[i] = max(anchos[i], min(48, len(str(val or "")) + 4))

    cols_xml = "\n".join(
        f'    <col min="{i}" max="{i}" width="{w}" customWidth="1"/>'
        for i, w in enumerate(anchos, start=1)
    )

    rows_xml: List[str] = []
    merges: List[str] = [f"A1:{ultima_col}1"]

    # Fila 1: Banner institucional Haru
    celdas_r1 = [_celda_xml("A1", titulo_banner, 1)] + [
        _celda_xml(f"{_col_letra(c)}1", "", 1) for c in range(2, num_cols + 1)
    ]
    rows_xml.append(f'    <row r="1" ht="28" customHeight="1">{"".join(celdas_r1)}</row>')

    fila_actual = 2
    if fila_kpi:
        # Fila 2: Resumen KPI en celdas separadas (etiqueta: valor)
        celdas_kpi = []
        for c in range(1, num_cols + 1):
            if c - 1 < len(fila_kpi):
                etq, val = fila_kpi[c - 1]
                txt_kpi = f"{etq}: {val}"
            else:
                txt_kpi = ""
            celdas_kpi.append(_celda_xml(f"{_col_letra(c)}{fila_actual}", txt_kpi, 2))
        rows_xml.append(f'    <row r="{fila_actual}" ht="22" customHeight="1">{"".join(celdas_kpi)}</row>')
        fila_actual += 2  # dejar una fila en blanco respirable
    else:
        fila_actual += 1

    fila_encabezado = fila_actual
    celdas_hdr = [
        _celda_xml(f"{_col_letra(c)}{fila_encabezado}", h, 3)
        for c, h in enumerate(encabezados, start=1)
    ]
    rows_xml.append(f'    <row r="{fila_encabezado}" ht="24" customHeight="1">{"".join(celdas_hdr)}</row>')

    for idx_f, fila in enumerate(filas_datos):
        r_num = fila_encabezado + 1 + idx_f
        es_par = (idx_f % 2 == 0)
        celdas_f = []
        for c in range(1, num_cols + 1):
            val = fila[c - 1] if (c - 1) < len(fila) else ""
            ref = f"{_col_letra(c)}{r_num}"
            if columna_estado_idx is not None and (c - 1) == columna_estado_idx:
                val_up = str(val or "").upper()
                estilo = 8 if "COMPLET" in val_up or "EXITO" in val_up else 9
            elif isinstance(val, (int, float)) and not isinstance(val, bool):
                estilo = 6 if es_par else 7
            else:
                estilo = 4 if es_par else 5
            celdas_f.append(_celda_xml(ref, val, estilo))
        rows_xml.append(f'    <row r="{r_num}" ht="20" customHeight="1">{"".join(celdas_f)}</row>')

    ultima_fila = max(fila_encabezado, fila_encabezado + len(filas_datos))
    merges_xml = "\n".join(f'    <mergeCell ref="{m}"/>' for m in merges)

    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <sheetViews>
    <sheetView workbookViewId="0">
      <pane ySplit="{fila_encabezado}" topLeftCell="A{fila_encabezado + 1}" activePane="bottomLeft" state="frozen"/>
    </sheetView>
  </sheetViews>
  <sheetFormatPr defaultRowHeight="20"/>
  <cols>
{cols_xml}
  </cols>
  <sheetData>
{chr(10).join(rows_xml)}
  </sheetData>
  <autoFilter ref="A{fila_encabezado}:{ultima_col}{ultima_fila}"/>
  <mergeCells count="{len(merges)}">
{merges_xml}
  </mergeCells>
</worksheet>"""


def generar_reporte_xlsx(
    ruta_destino: str,
    resumen: Dict[str, Any],
    sesiones: List[Dict[str, Any]],
    descansos: List[Dict[str, Any]],
    canjes: List[Dict[str, Any]],
) -> str:
    """Genera el reporte psicopedagógico completo en Excel `.xlsx` con 3 hojas estilizadas."""
    dir_padre = os.path.dirname(os.path.abspath(ruta_destino))
    if dir_padre:
        os.makedirs(dir_padre, exist_ok=True)

    foco_total = _formatear_duracion_excel(int(resumen.get("total_segundos_foco", 0) or 0))
    kpi_s1 = [
        ("Estudiante", resumen.get("nombre_estudiante") or "Estudiante"),
        ("Grado", resumen.get("grado_primaria") or "Primaria"),
        ("Misiones Completadas", int(resumen.get("tareas_completadas", 0) or 0)),
        ("Pasos Logrados", int(resumen.get("total_pasos_logrados", 0) or 0)),
        ("Foco Total", foco_total),
        ("Descansos Alumno", int(resumen.get("total_pausas_alumno", 0) or 0)),
        ("Estrellas Totales", int(resumen.get("estrellas_totales", 0) or 0)),
        ("Estrellas Disponibles", int(resumen.get("estrellas_disponibles", 0) or 0)),
    ]

    enc_s1 = [
        "ID",
        "Fecha y Hora",
        "Tarea Escolar",
        "Pasos Logrados",
        "Total Pasos",
        "Tiempo Foco",
        "Tiempo Foco (seg)",
        "Pausas Pomodoro",
        "Descansos Alumno",
        "Cada Cuánto Descansa (seg)",
        "Pistas Solicitadas",
        "Estrellas Ganadas",
        "Estado",
    ]
    filas_s1: List[List[Any]] = []
    for s in sesiones:
        seg_foco = int(s.get("segundos_concentracion", 0) or 0)
        filas_s1.append([
            int(s.get("id", 0) or 0),
            str(s.get("fecha_hora", "")),
            str(s.get("nombre_tarea", "")),
            int(s.get("pasos_completados", 0) or 0),
            int(s.get("total_pasos", 0) or 0),
            _formatear_duracion_excel(seg_foco),
            seg_foco,
            int(s.get("pausas_activas", 0) or 0),
            int(s.get("pausas_manuales", 0) or 0),
            int(s.get("intervalo_promedio_descanso_seg", 0) or 0),
            int(s.get("pistas_usadas", 0) or 0),
            int(s.get("estrellas_ganadas", 0) or 0),
            str(s.get("estado_final", "COMPLETADA")),
        ])

    enc_s2 = ["Fecha y Hora", "Misión Escolar", "Paso Actual", "Momento", "Motivo del Descanso"]
    filas_s2: List[List[Any]] = [
        [
            str(d.get("fecha_hora", "")),
            str(d.get("nombre_tarea", "")),
            int(d.get("paso_actual", 0) or 0),
            _formatear_duracion_excel(int(d.get("segundos_transcurridos", 0) or 0)),
            str(d.get("motivo", "")),
        ]
        for d in descansos
    ]

    enc_s3 = ["Fecha y Hora", "Premio Pactado", "Estrellas Usadas"]
    filas_s3: List[List[Any]] = [
        [
            str(c.get("fecha_hora", "")),
            str(c.get("titulo_premio", "")),
            int(c.get("costo_estrellas", 0) or 0),
        ]
        for c in canjes
    ]

    sheet1_xml = _construir_hoja_xml(
        "REPORTE PSICOPEDAGÓGICO HARU (TDAH) — SESIONES Y RESUMEN • UNIVERSIDAD SALESIANA DE BOLIVIA",
        kpi_s1,
        enc_s1,
        filas_s1,
        columna_estado_idx=12,
    )
    sheet2_xml = _construir_hoja_xml(
        "REPORTE PSICOPEDAGÓGICO HARU (TDAH) — BITÁCORA DE DESCANSOS",
        None,
        enc_s2,
        filas_s2,
    )
    sheet3_xml = _construir_hoja_xml(
        "REPORTE PSICOPEDAGÓGICO HARU (TDAH) — PREMIOS CANJEADOS",
        None,
        enc_s3,
        filas_s3,
    )

    with zipfile.ZipFile(ruta_destino, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", _CONTENT_TYPES_XML.encode("utf-8"))
        zf.writestr("_rels/.rels", _RELS_ROOT_XML.encode("utf-8"))
        zf.writestr("xl/workbook.xml", _WORKBOOK_XML.encode("utf-8"))
        zf.writestr("xl/_rels/workbook.xml.rels", _WORKBOOK_RELS_XML.encode("utf-8"))
        zf.writestr("xl/styles.xml", _STYLES_XML.encode("utf-8"))
        zf.writestr("xl/worksheets/sheet1.xml", sheet1_xml.encode("utf-8"))
        zf.writestr("xl/worksheets/sheet2.xml", sheet2_xml.encode("utf-8"))
        zf.writestr("xl/worksheets/sheet3.xml", sheet3_xml.encode("utf-8"))

    return ruta_destino
