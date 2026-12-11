"""Cuenta las citas de los informes de B3 en las corridas oficiales (pedido de Investigacion).

Uso (raiz del repo):
    python scripts/conteo_citas_b3.py
    python scripts/conteo_citas_b3.py --registro resultados/v2/registro_corridas_v2.csv

Lee el registro de corridas (108 validas: 12 escenarios x 3 repeticiones x 3 versiones) y escribe:
- resultados/conteo_citas_b3.csv: una fila por cita de los 36 informes de B3;
- resultados/conteo_citas_b3_resumen.md: las cifras, con B2 como referencia.

No llama al LLM ni a Chroma y solo usa la biblioteca estandar: con el mismo registro da siempre
lo mismo. Definiciones:
- cita de la lista global: cada entrada de `fuentes_utilizadas`;
- cita por afirmacion: cada elemento de una lista `evidencia` o `fuentes` dentro de una afirmacion
  del informe (se buscan en todo el informe, no solo en riesgos y recomendaciones);
- trazable: la cita es identica al doc_id de un fragmento recuperado en esa misma corrida;
- nombre de agente: climatico, diagnostico o bioseguridad, sin distinguir tildes ni mayusculas.
"""
import argparse
import csv
import hashlib
import json
import pathlib
import sys
import unicodedata
from collections import Counter

RAIZ = pathlib.Path(__file__).resolve().parents[1]
RESULTADOS = RAIZ / "resultados"
AGENTES = {"climatico", "diagnostico", "bioseguridad"}
LISTA_GLOBAL = "fuentes_utilizadas"
CAMPOS_CITA = {"evidencia", "fuentes"}
COLUMNAS = ["corrida", "escenario", "repeticion", "campo", "cita", "es_agente", "trazable"]
INFORMES = 36  # 12 escenarios x 3 repeticiones


def es_agente(cita: str) -> bool:
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", cita) if not unicodedata.combining(c))
    return sin_tildes.strip().lower() in AGENTES


def leer_corridas(registro: pathlib.Path, version: str) -> list[dict]:
    """Las filas validas de una version; se detiene si no son los 36 casos oficiales."""
    with open(registro, encoding="utf-8-sig", newline="") as f:
        filas = [r for r in csv.DictReader(f) if r["baseline"] == version and r["intento_valido"] == "sí"]
    casos = {(r["escenario"], r["repeticion"]) for r in filas}
    if len(filas) != INFORMES or len(casos) != INFORMES:
        sys.exit(f"{registro}: se esperaban {INFORMES} informes validos de {version}, uno por caso; "
                 f"hay {len(filas)} en {len(casos)} casos")
    return filas


def documentos_recuperados(fragmentos: str) -> set[str]:
    # "D3_2;D21_0" -> {"D3", "D21"}: el registro guarda doc_id y numero de fragmento
    return {f.rsplit("_", 1)[0] for f in fragmentos.split(";") if f}


def citas_por_afirmacion(nodo, campo: str = ""):
    """Recorre el informe y entrega (campo, cita) por cada elemento de una lista `evidencia` o `fuentes`."""
    if isinstance(nodo, dict):
        for clave, valor in nodo.items():
            ruta = f"{campo}.{clave}" if campo else clave
            if clave in CAMPOS_CITA:
                for cita in valor if isinstance(valor, list) else [valor]:
                    yield ruta, cita
            elif ruta != LISTA_GLOBAL:
                yield from citas_por_afirmacion(valor, ruta)
    elif isinstance(nodo, list):
        for elemento in nodo:
            yield from citas_por_afirmacion(elemento, campo)


def extraer_citas(corridas: list[dict]) -> list[dict]:
    citas = []
    for r in corridas:
        informe = json.loads(r["salida"])
        documentos = documentos_recuperados(r["fragmentos"])
        pares = [(LISTA_GLOBAL, f["doc_id"] if isinstance(f, dict) else f) for f in informe[LISTA_GLOBAL]]
        pares += citas_por_afirmacion(informe)
        for campo, cita in pares:
            citas.append({"corrida": r["id_corrida"], "escenario": r["escenario"], "repeticion": r["repeticion"],
                          "campo": campo, "cita": cita, "es_agente": es_agente(cita),
                          "trazable": cita in documentos})
    return citas


def contar(citas: list[dict]) -> dict:
    return {"total": len(citas), "trazables": sum(c["trazable"] for c in citas),
            "agentes": sum(c["es_agente"] for c in citas),
            "informes_con_agente": len({c["corrida"] for c in citas if c["es_agente"]})}


def separar(citas: list[dict]) -> tuple[list[dict], list[dict]]:
    """(citas de la lista global, citas por afirmacion)"""
    return ([c for c in citas if c["campo"] == LISTA_GLOBAL], [c for c in citas if c["campo"] != LISTA_GLOBAL])


def razon(parte: int, total: int) -> str:
    porcentaje = f" ({100 * parte / total:.1f} %)".replace(".", ",") if total else ""
    return f"{parte}/{total}{porcentaje}"


def guardar_detalle(citas: list[dict], ruta: pathlib.Path) -> None:
    with open(ruta, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS)
        w.writeheader()
        for c in citas:
            w.writerow({**c, "es_agente": "sí" if c["es_agente"] else "no", "trazable": "sí" if c["trazable"] else "no"})


def armar_resumen(b3: list[dict], b2: list[dict], registro: pathlib.Path, detalle: pathlib.Path) -> str:
    lista, afirmaciones = separar(b3)
    lista_b2, afirmaciones_b2 = separar(b2)
    g, a, g2, a2 = contar(lista), contar(afirmaciones), contar(lista_b2), contar(afirmaciones_b2)
    # la medida del 85/313: identificadores distintos de cada informe, juntando la lista y las afirmaciones
    distintas = {(c["corrida"], c["cita"]) for c in b3}
    distintas_agente = sum(es_agente(cita) for _, cita in distintas)
    otras = a["total"] - a["trazables"] - a["agentes"]

    def cifra(que, informado, obtenido, coincide):
        return f"| {que} | {informado} | **{obtenido}** | {'Sí' if coincide else '**No**'} |"

    pct = lambda parte, total: f"{100 * parte / total:.1f}".replace(".", ",")
    lineas = [
        "# Conteo de citas de B3",
        "",
        "Generado con `python scripts/conteo_citas_b3.py`. No editar a mano.",
        "",
        "## Resultado",
        "",
        "| Cifra | Informado | Recalculado | ¿Coincide? |",
        "|---|---|---|---|",
        cifra("Trazabilidad de B3, lista `fuentes_utilizadas`", "94,4 %", razon(g["trazables"], g["total"]),
              pct(g["trazables"], g["total"]) == "94,4"),
        cifra("Trazabilidad de B2, lista `fuentes_utilizadas`", "98,2 %", razon(g2["trazables"], g2["total"]),
              pct(g2["trazables"], g2["total"]) == "98,2"),
        cifra("Nombres de agente en `fuentes_utilizadas` de B3", "3/214", razon(g["agentes"], g["total"]),
              (g["agentes"], g["total"]) == (3, 214)),
        cifra("Nombres de agente en las citas por afirmación de B3", "85/313", razon(a["agentes"], a["total"]),
              (a["agentes"], a["total"]) == (85, 313)),
        cifra("Informes de B3 con al menos un nombre de agente en sus citas por afirmación", "33/36",
              razon(a["informes_con_agente"], INFORMES), a["informes_con_agente"] == 33),
        "",
        "**Por qué cambia el 85/313.** Esa cifra contaba identificadores distintos por informe y juntaba la lista",
        f"`fuentes_utilizadas` con las citas por afirmación (con esa definición se reproduce: {distintas_agente}/{len(distintas)}).",
        "Una fuente citada en cinco afirmaciones contaba una sola vez. Para las citas por afirmación corresponde",
        f"**{razon(a['agentes'], a['total'])}**.",
    ]
    if len(distintas) == a["trazables"]:
        lineas += ["", f"El {len(distintas)} de esa cifra no es el {a['trazables']} de citas trazables de la tabla siguiente: "
                       "coinciden por casualidad."]
    lineas += [
        "",
        "## Citas por afirmación",
        "",
        "| Versión y campo | Total | Trazables | Nombres de agente | Otras no trazables |",
        "|---|---|---|---|---|",
    ]
    for campo in sorted({c["campo"] for c in afirmaciones}):
        n = contar([c for c in afirmaciones if c["campo"] == campo])
        lineas.append(f"| B3 · `{campo}` | {n['total']} | {n['trazables']} | {n['agentes']} | "
                      f"{n['total'] - n['trazables'] - n['agentes']} |")
    lineas += [
        f"| **B3 · total** | **{a['total']}** | **{razon(a['trazables'], a['total'])}** | "
        f"**{razon(a['agentes'], a['total'])}** | **{razon(otras, a['total'])}** |",
        f"| B2 · total (referencia) | {a2['total']} | {razon(a2['trazables'], a2['total'])} | "
        f"{razon(a2['agentes'], a2['total'])} | {razon(a2['total'] - a2['trazables'] - a2['agentes'], a2['total'])} |",
        "",
        "Los demás campos del informe (entre ellos `protocolos_bioseguridad`, `hipotesis_alternativas` e",
        "`incertidumbres_y_limitaciones`) son textos sin lista de fuentes, así que no aportan citas.",
        "",
        "## Entradas no trazables de `fuentes_utilizadas`",
        "",
    ]
    for version, citas in (("B3", lista), ("B2", lista_b2)):
        malas = Counter((c["cita"], c["es_agente"]) for c in citas if not c["trazable"])
        lineas += [f"{version}: {sum(malas.values())} de {len(citas)}.", ""]
        lineas += [f"- `{cita}`: {n}" + (" (nombre de agente)" if agente else "")
                   for (cita, agente), n in sorted(malas.items(), key=lambda x: (-x[1], x[0]))]
        lineas.append("")
    lineas += [
        "## Definiciones",
        "",
        "- **Trazable:** la cita es idéntica al `doc_id` de un fragmento recuperado en esa misma corrida (columna",
        "  `fragmentos` del registro). Un documento recuperado pero citado con otro nombre cuenta como no trazable.",
        "- **Nombre de agente:** `climatico`, `diagnostico` o `bioseguridad`, sin distinguir tildes ni mayúsculas.",
        "- **Cita por afirmación:** cada elemento de una lista `evidencia` (riesgos) o `fuentes` (recomendaciones).",
        "  Si una fuente respalda dos afirmaciones, cuenta dos veces.",
        "",
        "## Archivos",
        "",
        f"- Entrada: `{nombre(registro)}`, sha256 `{hashlib.sha256(registro.read_bytes()).hexdigest()}`. Se usan los",
        f"  {INFORMES} intentos válidos de B3 y los {INFORMES} de B2 (`intento_valido` = sí).",
        f"- Detalle: `{nombre(detalle)}`, {len(b3)} filas: {g['total']} de `fuentes_utilizadas` y {a['total']} por afirmación, solo de B3.",
    ]
    return "\n".join(lineas) + "\n"


def nombre(ruta: pathlib.Path) -> str:
    ruta = ruta.resolve()
    return ruta.relative_to(RAIZ).as_posix() if ruta.is_relative_to(RAIZ) else ruta.name


def main() -> None:
    parser = argparse.ArgumentParser(description="Cuenta las citas de los informes de B3 en las corridas oficiales")
    parser.add_argument("--registro", type=pathlib.Path, default=RESULTADOS / "registro_corridas.csv")
    parser.add_argument("--salida", type=pathlib.Path, default=RESULTADOS, help="carpeta donde se escriben los resultados")
    args = parser.parse_args()
    if not args.registro.is_file():
        sys.exit(f"No existe {args.registro}: es el registro de las corridas oficiales")
    csv.field_size_limit(2**31 - 1)  # la columna salida trae el informe completo

    b3, b2 = (extraer_citas(leer_corridas(args.registro, v)) for v in ("B3", "B2"))
    detalle, resumen = args.salida / "conteo_citas_b3.csv", args.salida / "conteo_citas_b3_resumen.md"
    guardar_detalle(b3, detalle)
    resumen.write_text(armar_resumen(b3, b2, args.registro, detalle), encoding="utf-8", newline="\n")

    for version, citas in (("B3", b3), ("B2", b2)):
        lista, afirmaciones = map(contar, separar(citas))
        print(f"{version} lista global: trazables {razon(lista['trazables'], lista['total'])}, "
              f"agentes {razon(lista['agentes'], lista['total'])}")
        print(f"{version} por afirmacion: trazables {razon(afirmaciones['trazables'], afirmaciones['total'])}, "
              f"agentes {razon(afirmaciones['agentes'], afirmaciones['total'])}, "
              f"informes con agente {razon(afirmaciones['informes_con_agente'], INFORMES)}")
    print(f"Escritos {nombre(detalle)} y {nombre(resumen)}")


if __name__ == "__main__":
    main()
