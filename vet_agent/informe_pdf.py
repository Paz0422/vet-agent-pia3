"""Informe en PDF para descargar desde la demo (despues de que el veterinario lo aprueba).

Se arma con fpdf2 desde los datos del informe, en el mismo orden que la pantalla: el caso,
el nivel de riesgo con su por que, el aviso, que hacer ahora, los riesgos One Health, lo que
falta para decidir mejor, las fuentes y la firma de aprobacion.

Usa DejaVu Sans (vet_agent/fuentes, licencia libre en LICENSE-DejaVu.txt) para que salgan
bien los tildes, la ñ y simbolos como "·". El texto del modelo se escribe tal cual, sin
interpretar formato: un "**" o un "--" que devuelva el modelo no cambia el PDF.
"""
import pathlib
import re

from fpdf import FPDF
from fpdf.enums import MethodReturnValue, XPos, YPos

from vet_agent import vista_demo as vista

FUENTES = pathlib.Path(__file__).resolve().parent / "fuentes"
OSCURO = (11, 61, 58)        # el verde azulado oscuro del encabezado de la demo
ACENTO = (15, 118, 110)
TINTA = (11, 18, 32)
GRIS = (75, 85, 99)
GRIS_CLARO = (241, 243, 245)
SUAVE = (238, 245, 244)

# DejaVu no trae emojis ni caracteres fuera del plano basico: se quitan para que no salgan cuadros
_FUERA_DE_FUENTE = re.compile(r"[\U00010000-\U0010FFFF‍️]")
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


def _limpio(texto) -> str:
    texto = "" if texto is None else str(texto)
    return _CONTROL.sub("", _FUERA_DE_FUENTE.sub("", texto)).strip()


def _rgb(hexa: str) -> tuple[int, int, int]:
    hexa = hexa.lstrip("#")
    return tuple(int(hexa[i:i + 2], 16) for i in (0, 2, 4))


def _citas(ids, numeros: dict[str, int]) -> str:
    ns = sorted({numeros[i] for i in ids or [] if isinstance(i, str) and i in numeros})
    return f" [{', '.join(map(str, ns))}]" if ns else ""


class _Informe(FPDF):
    def __init__(self):
        super().__init__(format="Letter")
        # sin justificar: con negrita, el texto justificado deja espacios raros entre palabras
        self.set_margins(18, 16, 18)
        self.set_auto_page_break(True, margin=18)
        self.add_font("dejavu", "", str(FUENTES / "DejaVuSans.ttf"))
        self.add_font("dejavu", "B", str(FUENTES / "DejaVuSans-Bold.ttf"))
        self.set_title("Informe epidemiológico")
        self.set_author("VET·AGENT")

    def footer(self):
        self.set_y(-12)
        self.set_font("dejavu", "", 7.5)
        self.set_text_color(*GRIS)
        self.cell(0, 5, "Informe de apoyo a la decisión · VET·AGENT", align="L")
        self.set_x(self.l_margin)
        self.cell(0, 5, f"Página {self.page_no()} de {{nb}}", align="R")

    # ---------- piezas ----------

    def multi_cell(self, *args, **kwargs):
        kwargs.setdefault("align", "L")
        return super().multi_cell(*args, **kwargs)

    def queda_espacio(self, mm: float):
        # si no caben `mm` milimetros antes del pie de pagina, sigue en una pagina nueva
        if self.get_y() + mm > self.h - self.b_margin:
            self.add_page()

    @property
    def ancho(self) -> float:
        return self.w - self.l_margin - self.r_margin

    def texto(self, contenido, tamano=10, negrita=False, color=TINTA, alto=5.2, sangria=0.0):
        self.set_font("dejavu", "B" if negrita else "", tamano)
        self.set_text_color(*color)
        self.set_x(self.l_margin + sangria)
        self.multi_cell(self.ancho - sangria, alto, _limpio(contenido), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def etiqueta_y_texto(self, etiqueta: str, contenido, tamano=9.5):
        # "Etiqueta: texto" con la etiqueta en negrita, en un mismo parrafo
        self.set_x(self.l_margin)
        self.set_text_color(*TINTA)
        self.set_font("dejavu", "B", tamano)
        self.write(5, f"{etiqueta}: ")
        self.set_font("dejavu", "", tamano)
        self.write(5, _limpio(contenido) or "—")
        self.ln(5.6)

    def titulo(self, texto: str, sub: str = ""):
        if self.get_y() > self.h - 45:  # que un titulo no quede solo al final de la pagina
            self.add_page()
        self.ln(3)
        self.set_fill_color(*ACENTO)
        self.rect(self.l_margin, self.get_y() + .6, 1.6, 6.2, style="F")
        self.set_x(self.l_margin + 4)
        self.set_font("dejavu", "B", 13)
        self.set_text_color(*TINTA)
        self.cell(0, 7.5, texto, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        if sub:
            self.set_x(self.l_margin + 4)
            self.set_font("dejavu", "", 8.5)
            self.set_text_color(*GRIS)
            self.cell(0, 4.5, sub, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(1.5)

    def subtitulo(self, texto: str, color=OSCURO):
        self.queda_espacio(20)  # el subtitulo y al menos una linea de su lista
        self.ln(1)
        self.set_font("dejavu", "B", 8.5)
        self.set_text_color(*color)
        self.cell(0, 5, texto.upper(), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(*color)
        self.set_line_width(.5)
        self.line(self.l_margin, self.get_y(), self.l_margin + self.ancho, self.get_y())
        self.ln(1.6)

    def vinetas(self, items: list[str], vacio: str = ""):
        if not items:
            if vacio:
                self.texto(vacio, 9, color=GRIS)
            return
        for item in items:
            self.queda_espacio(10)
            y = self.get_y()
            self.set_fill_color(*ACENTO)
            self.ellipse(self.l_margin + 1.2, y + 1.9, 1.4, 1.4, style="F")
            self.texto(item, 9.5, sangria=5)
            self.ln(.6)

    def caja_aviso(self, texto: str):
        self.ln(2)
        self.set_font("dejavu", "B", 9.5)
        alto = self.multi_cell(self.ancho - 9, 5, _limpio(texto), dry_run=True, output=MethodReturnValue.HEIGHT) + 5
        y = self.get_y()
        self.set_fill_color(*GRIS_CLARO)
        self.rect(self.l_margin, y, self.ancho, alto, style="F")
        self.set_fill_color(*OSCURO)
        self.rect(self.l_margin, y, 1.8, alto, style="F")
        self.set_xy(self.l_margin + 6, y + 2.5)
        self.set_text_color(*TINTA)
        self.multi_cell(self.ancho - 9, 5, _limpio(texto), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_y(y + alto + 1)


def _encabezado(pdf: _Informe, caso: dict, aprobacion: dict):
    pdf.set_fill_color(*OSCURO)
    pdf.rect(0, 0, pdf.w, 30, style="F")
    pdf.set_xy(pdf.l_margin, 8)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("dejavu", "B", 17)
    pdf.cell(0, 8, "Informe epidemiológico", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("dejavu", "", 9)
    pdf.cell(0, 5, "VET·AGENT · Apoyo a la decisión epidemiológica · One Health", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    if aprobacion.get("fecha"):
        pdf.set_xy(pdf.l_margin, 9)
        pdf.set_font("dejavu", "B", 9)
        pdf.cell(0, 5, f"Aprobado el {aprobacion['fecha']}", align="R")
    pdf.set_y(36)

    # el caso que ingreso el veterinario
    pdf.subtitulo("Caso analizado")
    ubicacion = ", ".join(_limpio(x) for x in (caso.get("comuna"), caso.get("region")) if x)
    animales = caso.get("n_animales")
    animales = f"{animales:,}".replace(",", " ") if isinstance(animales, int) else animales
    datos = [("Especie", " · ".join(_limpio(x) for x in (caso.get("especie"), caso.get("sistema_productivo")) if x)),
             ("Ubicación", ubicacion), ("Fecha del evento", caso.get("fecha_evento")),
             ("Animales", animales)]
    tasas = [f"mortalidad {caso['mortalidad_pct']} %" if caso.get("mortalidad_pct") is not None else "",
             f"morbilidad {caso['morbilidad_pct']} %" if caso.get("morbilidad_pct") is not None else ""]
    if any(tasas):
        datos.append(("Tasas", ", ".join(t for t in tasas if t)))
    if caso.get("signos_clinicos"):
        datos.append(("Signos clínicos", "; ".join(_limpio(s) for s in caso["signos_clinicos"])))
    if caso.get("resultados_laboratorio"):
        datos.append(("Laboratorio", vista.lab_a_texto(caso["resultados_laboratorio"]).replace("\n", "; ")))
    for etiqueta, valor in datos:
        if valor not in (None, ""):
            pdf.etiqueta_y_texto(etiqueta, valor)


def _bloque_riesgo(pdf: _Informe, informe: dict, confianza: str | None, ayuda_confianza: str):
    pdf.ln(3)
    nivel = str(informe.get("nivel_riesgo_global") or "").lower()
    color = _rgb(vista.COLOR_RIESGO.get(nivel, "#4b5563"))
    ancho_nivel, x0, y0 = 54, pdf.l_margin, pdf.get_y()
    x_texto, ancho_texto = x0 + ancho_nivel + 6, pdf.ancho - ancho_nivel - 6
    por_que = _limpio(informe.get("justificacion_riesgo") or informe.get("resumen_ejecutivo")) or "Sin justificación en el informe."
    resumen = _limpio(informe.get("resumen_ejecutivo"))
    if resumen == por_que:
        resumen = ""

    # alto del bloque: lo que ocupe el texto de la derecha (minimo 34 mm)
    pdf.set_font("dejavu", "B", 10.5)
    alto = 7 + pdf.multi_cell(ancho_texto, 5.4, por_que, dry_run=True, output=MethodReturnValue.HEIGHT)
    if resumen:
        pdf.set_font("dejavu", "", 9)
        alto += 2 + pdf.multi_cell(ancho_texto, 4.6, resumen, dry_run=True, output=MethodReturnValue.HEIGHT)
    alto = max(34, alto + 12)
    if y0 + alto > pdf.h - 20:
        pdf.add_page()
        y0 = pdf.get_y()

    # izquierda: el nivel en su color
    pdf.set_fill_color(*color)
    pdf.rect(x0, y0, ancho_nivel, alto, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(x0 + 5, y0 + 5)
    pdf.set_font("dejavu", "B", 7.5)
    pdf.cell(ancho_nivel - 10, 4, "NIVEL DE RIESGO")
    pdf.set_xy(x0 + 5, y0 + 11)
    nombre_nivel = _limpio(nivel.replace("_", " ").upper()) or "SIN NIVEL"
    pdf.set_font("dejavu", "B", 20 if len(nombre_nivel) <= 8 else 15)
    pdf.cell(ancho_nivel - 10, 10, nombre_nivel)
    # escala con los 4 niveles; el del informe en blanco pleno, los demas en el color aclarado
    seg = (ancho_nivel - 10 - 3 * 1.5) / 4
    aclarado = tuple(int(c + (255 - c) * .45) for c in color)
    for i, n in enumerate(vista.NIVELES):
        pdf.set_fill_color(*((255, 255, 255) if n == nivel else aclarado))
        pdf.rect(x0 + 5 + i * (seg + 1.5), y0 + 24, seg, 1.8, style="F")

    # derecha: por que, resumen y confianza estimada
    pdf.set_fill_color(*SUAVE)
    pdf.rect(x0 + ancho_nivel, y0, pdf.ancho - ancho_nivel, alto, style="F")
    pdf.set_xy(x_texto, y0 + 4)
    pdf.set_font("dejavu", "B", 7.5)
    pdf.set_text_color(*OSCURO)
    pdf.cell(ancho_texto, 4, "POR QUÉ", new_x=XPos.LEFT, new_y=YPos.NEXT)
    pdf.set_x(x_texto)
    pdf.set_font("dejavu", "B", 10.5)
    pdf.set_text_color(*TINTA)
    pdf.multi_cell(ancho_texto - 4, 5.4, por_que, new_x=XPos.LEFT, new_y=YPos.NEXT)
    if resumen:
        pdf.ln(1.5)
        pdf.set_x(x_texto)
        pdf.set_font("dejavu", "", 9)
        pdf.set_text_color(*GRIS)
        pdf.multi_cell(ancho_texto - 4, 4.6, resumen, new_x=XPos.LEFT, new_y=YPos.NEXT)
    if confianza:
        pdf.set_xy(x_texto, y0 + alto - 7.5)
        pdf.set_font("dejavu", "B", 8.5)
        pdf.set_text_color(*OSCURO)
        pdf.cell(ancho_texto, 4.5, f"Confianza estimada: {confianza}")
    pdf.set_y(y0 + alto)
    if confianza:
        # en el PDF no hay "?" que abrir: la explicacion va como nota
        pdf.ln(1)
        pdf.texto(f"Confianza estimada: {ayuda_confianza}", 7.5, color=GRIS, alto=3.8)


def _que_hacer_ahora(pdf: _Informe, informe: dict, resultados: dict, numeros: dict[str, int], sin_dato: str):
    pdf.titulo("Qué hacer ahora", "acciones de prioridad inmediata")
    noti = vista.notificacion(resultados)
    if noti["estado"]:
        quien = ", ".join(noti["autoridades"]) or "la autoridad competente"
        textos = {"si": f"Notificación obligatoria: avisar a {quien}.",
                  "no": f"Según la evidencia, no es de notificación obligatoria. Ante la duda, consulta a {quien}."}
        texto = textos.get(noti["estado"], f"Notificación obligatoria: no determinable con la evidencia. Consulta a {quien}.")
        pdf.set_font("dejavu", "B", 10)
        alto = pdf.multi_cell(pdf.ancho - 10, 5.2, _limpio(texto), dry_run=True, output=MethodReturnValue.HEIGHT) + 5
        y = pdf.get_y()
        pdf.set_fill_color(*OSCURO)
        pdf.rect(pdf.l_margin, y, pdf.ancho, alto, style="F")
        pdf.set_xy(pdf.l_margin + 5, y + 2.5)
        pdf.set_text_color(255, 255, 255)
        pdf.multi_cell(pdf.ancho - 10, 5.2, _limpio(texto), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_y(y + alto + 2)

    recomendaciones = informe.get("recomendaciones") or []
    grupos = vista.recomendaciones_por_prioridad(recomendaciones)
    if not grupos["inmediata"]:
        pdf.texto("El informe no marca acciones de prioridad inmediata." if recomendaciones else sin_dato, 9.5, color=GRIS)
    for n, r in enumerate(grupos["inmediata"], 1):
        if pdf.get_y() > pdf.h - 32:
            pdf.add_page()
        y = pdf.get_y()
        pdf.set_fill_color(*ACENTO)
        pdf.ellipse(pdf.l_margin, y + .3, 6, 6, style="F")
        pdf.set_xy(pdf.l_margin, y + .9)
        pdf.set_font("dejavu", "B", 9)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(6, 4.8, str(n), align="C")
        pdf.set_y(y)
        pdf.texto(_limpio(r.get("accion")) + _citas(r.get("fuentes"), numeros), 10.5, negrita=True, sangria=9)
        detalle = [f"Responsable: {_limpio(r['responsable_sugerido'])}" if r.get("responsable_sugerido") else "",
                   "requiere autorización o ejecución de la autoridad sanitaria" if r.get("requiere_autoridad") else ""]
        detalle = " · ".join(d for d in detalle if d)
        if detalle:
            pdf.texto(detalle, 8.5, color=GRIS, alto=4.4, sangria=9)
        pdf.ln(2)

    def items(recs):
        return [_limpio(r.get("accion")) + _citas(r.get("fuentes"), numeros)
                + (" (requiere autoridad)" if r.get("requiere_autoridad") else "") for r in recs]

    for titulo, clave, vacio in (("Corto plazo", "corto_plazo", "Sin acciones de corto plazo."),
                                 ("Preventivas", "preventiva", "Sin acciones preventivas."),
                                 ("Sin prioridad indicada", "otra", "")):
        if grupos[clave] or vacio:
            pdf.subtitulo(titulo)
            pdf.vinetas(items(grupos[clave]), vacio)
    pdf.subtitulo("Protocolos de bioseguridad")
    pdf.vinetas([_limpio(p) for p in informe.get("protocolos_bioseguridad") or []], sin_dato)


def _riesgos(pdf: _Informe, informe: dict, numeros: dict[str, int]):
    pdf.titulo("Riesgos por dimensión One Health")
    todos = [vista.como_dict(r, "riesgo") for r in informe.get("riesgos_identificados") or []]
    colores = {"animal": (67, 56, 202), "humana": (124, 58, 237), "ambiental": (14, 116, 144)}
    dimensiones = {d for d, _, _ in vista.DIMENSIONES}
    for dim, nombre, _ in vista.DIMENSIONES:
        propios = [r for r in todos if str(r.get("dimension_one_health", "")).lower() == dim]
        pdf.subtitulo(f"{nombre} · {len(propios)}", colores[dim])
        pdf.vinetas([_limpio(r.get("riesgo")) + _citas(r.get("evidencia"), numeros)
                     + (f" (confianza {_limpio(r['confianza'])})" if r.get("confianza") else "") for r in propios],
                    "Sin riesgos en esta dimensión.")
    otros = [r for r in todos if str(r.get("dimension_one_health", "")).lower() not in dimensiones]
    if otros:
        pdf.subtitulo(f"Otros · {len(otros)}")
        pdf.vinetas([_limpio(r.get("riesgo")) for r in otros])


def _para_decidir_mejor(pdf: _Informe, informe: dict, sin_dato: str):
    pdf.titulo("Para decidir mejor", "lo que falta o no es seguro")
    for titulo, clave in (("Falta información", "informacion_faltante"),
                          ("Diagnósticos a descartar", "hipotesis_alternativas"),
                          ("Incertidumbres", "incertidumbres_y_limitaciones")):
        pdf.subtitulo(titulo)
        pdf.vinetas([_limpio(i) for i in informe.get(clave) or []], sin_dato)


def _fuentes(pdf: _Informe, numeros: dict[str, int], indice: dict[str, dict]):
    pdf.titulo("Fuentes citadas", "los números entre corchetes del informe remiten a esta lista")
    if not numeros:
        pdf.texto("El informe no cita fuentes.", 9.5, color=GRIS)
        return
    for doc_id, n in numeros.items():
        doc = indice.get(doc_id)
        if doc is None:
            linea = f"[{n}] {doc_id} — no aparece en la evidencia recuperada por los agentes (posible cita inventada)."
        else:
            datos = ", ".join(_limpio(x) for x in (doc.get("institucion"), doc.get("anio")) if x)
            linea = f"[{n}] {doc_id} — {_limpio(doc.get('titulo')) or 'sin título'}" + (f" ({datos})" if datos else "")
        pdf.texto(linea, 8.8, alto=4.6)
        pdf.ln(.6)


def _firma(pdf: _Informe, aprobacion: dict):
    pdf.queda_espacio(28)
    pdf.ln(5)
    pdf.set_draw_color(*OSCURO)
    pdf.set_line_width(.6)
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.l_margin + pdf.ancho, pdf.get_y())
    pdf.ln(3)
    revisiones = aprobacion.get("rechazos") or 0
    pdf.texto("Aprobado por el médico veterinario revisor"
              + (f" el {aprobacion['fecha']}" if aprobacion.get("fecha") else "") + ".", 10, negrita=True)
    if revisiones:
        pdf.texto(f"El borrador se corrigió {revisiones} {'vez' if revisiones == 1 else 'veces'} "
                  "con comentarios del revisor antes de aprobarlo.", 8.8, color=GRIS)
    detalle = [f"Redacción: {aprobacion['modelo']}" if aprobacion.get("modelo") else "",
               f"versión de prompts: {aprobacion['version_prompts']}" if aprobacion.get("version_prompts") else ""]
    detalle = " · ".join(d for d in detalle if d)
    if detalle:
        pdf.texto(detalle, 8.5, color=GRIS)


def informe_a_pdf(informe: dict, resultados: dict, caso: dict, aprobacion: dict, sin_dato: str = "Sin datos.") -> bytes:
    """El informe aprobado como PDF (bytes), listo para st.download_button.

    aprobacion: {"fecha", "modelo", "version_prompts", "rechazos"} (todos opcionales).
    """
    informe = informe or {}
    resultados = resultados or {}
    numeros = vista.numerar_citas(informe)
    indice = vista.indice_evidencia(resultados)
    confianza = vista.confianza_global(informe, resultados)
    ayuda = vista.AYUDA_CONFIANZA if vista._confianzas_de_riesgos(informe) else vista.AYUDA_CONFIANZA_AGENTES

    pdf = _Informe()
    pdf.add_page()
    _encabezado(pdf, caso or {}, aprobacion or {})
    _bloque_riesgo(pdf, informe, confianza, ayuda)
    pdf.caja_aviso(informe.get("aviso") or "Informe de apoyo a la decisión. Requiere validación de un médico "
                                             "veterinario y de la autoridad sanitaria competente.")
    _que_hacer_ahora(pdf, informe, resultados, numeros, sin_dato)
    _riesgos(pdf, informe, numeros)
    _para_decidir_mejor(pdf, informe, sin_dato)
    _fuentes(pdf, numeros, indice)
    _firma(pdf, aprobacion or {})
    return bytes(pdf.output())
