"""Historial de casos aprobados en la demo (app_demo.py).

Cada informe que el veterinario aprueba queda en historial/<id>.json, con el caso, el informe,
el Markdown que se descarga y cuanto tardo el analisis. Solo se guardan los aprobados: los
borradores y los rechazos no. La carpeta historial/ esta en .gitignore (son datos locales).

Las funciones leen CARPETA en cada llamada: las pruebas la cambian por una carpeta temporal.
"""
import datetime
import json
import pathlib
import re
import uuid

CARPETA = pathlib.Path(__file__).resolve().parents[1] / "historial"

# AAAAMMDD-HHMMSS-8hex: ordena por fecha y no deja armar rutas como "../algo"
FORMATO_ID = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{8}$")


def guardar(caso: dict, informe: dict, markdown: str, segundos: float | None = None) -> str:
    """Guarda un caso aprobado y devuelve su id."""
    ahora = datetime.datetime.now()
    id_caso = f"{ahora:%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:8]}"
    registro = {
        "id": id_caso,
        "fecha": ahora.isoformat(timespec="seconds"),
        "caso": caso,
        "nivel_riesgo": (informe or {}).get("nivel_riesgo_global"),
        "informe": informe,
        "markdown": markdown,
        "segundos_analisis": segundos,
    }
    CARPETA.mkdir(parents=True, exist_ok=True)
    (CARPETA / f"{id_caso}.json").write_text(json.dumps(registro, ensure_ascii=False, indent=2),
                                             encoding="utf-8")
    return id_caso


def leer(id_caso: str) -> dict | None:
    """El caso guardado con ese id, o None si el id no es valido o no existe."""
    if not isinstance(id_caso, str) or not FORMATO_ID.match(id_caso):
        return None
    try:
        return json.loads((CARPETA / f"{id_caso}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def listar() -> list[dict]:
    """Los casos guardados, del mas reciente al mas antiguo. Omite archivos dañados o ajenos."""
    if not CARPETA.is_dir():
        return []
    casos = []
    # el id empieza con la fecha: ordenar por nombre es ordenar por fecha
    for archivo in sorted(CARPETA.glob("*.json"), reverse=True):
        caso = leer(archivo.stem)
        if isinstance(caso, dict):
            casos.append(caso)
    return casos
