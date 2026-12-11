# Conteo de citas de B3

Generado con `python scripts/conteo_citas_b3.py`. No editar a mano.

## Resultado

| Cifra | Informado | Recalculado | ¿Coincide? |
|---|---|---|---|
| Trazabilidad de B3, lista `fuentes_utilizadas` | 94,4 % | **202/214 (94,4 %)** | Sí |
| Trazabilidad de B2, lista `fuentes_utilizadas` | 98,2 % | **162/165 (98,2 %)** | Sí |
| Nombres de agente en `fuentes_utilizadas` de B3 | 3/214 | **3/214 (1,4 %)** | Sí |
| Nombres de agente en las citas por afirmación de B3 | 85/313 | **289/641 (45,1 %)** | **No** |
| Informes de B3 con al menos un nombre de agente en sus citas por afirmación | 33/36 | **33/36 (91,7 %)** | Sí |

**Por qué cambia el 85/313.** Esa cifra contaba identificadores distintos por informe y juntaba la lista
`fuentes_utilizadas` con las citas por afirmación (con esa definición se reproduce: 85/313).
Una fuente citada en cinco afirmaciones contaba una sola vez. Para las citas por afirmación corresponde
**289/641 (45,1 %)**.

El 313 de esa cifra no es el 313 de citas trazables de la tabla siguiente: coinciden por casualidad.

## Citas por afirmación

| Versión y campo | Total | Trazables | Nombres de agente | Otras no trazables |
|---|---|---|---|---|
| B3 · `recomendaciones.fuentes` | 267 | 139 | 99 | 29 |
| B3 · `riesgos_identificados.evidencia` | 374 | 174 | 190 | 10 |
| **B3 · total** | **641** | **313/641 (48,8 %)** | **289/641 (45,1 %)** | **39/641 (6,1 %)** |
| B2 · total (referencia) | 552 | 543/552 (98,4 %) | 0/552 (0,0 %) | 9/552 (1,6 %) |

Los demás campos del informe (entre ellos `protocolos_bioseguridad`, `hipotesis_alternativas` e
`incertidumbres_y_limitaciones`) son textos sin lista de fuentes, así que no aportan citas.

## Entradas no trazables de `fuentes_utilizadas`

B3: 12 de 214.

- `SAG-2007-P-PP-VE-006`: 3
- `SAG-P-PP-VE-006`: 3
- `SAG 2007-P-PP-VE-006`: 2
- `diagnostico`: 2 (nombre de agente)
- `bioseguridad`: 1 (nombre de agente)
- `historial_brotes_zona`: 1

B2: 3 de 165.

- `SAG 2007`: 3

## Definiciones

- **Trazable:** la cita es idéntica al `doc_id` de un fragmento recuperado en esa misma corrida (columna
  `fragmentos` del registro). Un documento recuperado pero citado con otro nombre cuenta como no trazable.
- **Nombre de agente:** `climatico`, `diagnostico` o `bioseguridad`, sin distinguir tildes ni mayúsculas.
- **Cita por afirmación:** cada elemento de una lista `evidencia` (riesgos) o `fuentes` (recomendaciones).
  Si una fuente respalda dos afirmaciones, cuenta dos veces.

## Archivos

- Entrada: `resultados/registro_corridas.csv`, sha256 `5d5622bd7ed90fe9c460f58df0204dd2a07243a749807ee13ff14fb9755108dc`. Se usan los
  36 intentos válidos de B3 y los 36 de B2 (`intento_valido` = sí).
- Detalle: `resultados/conteo_citas_b3.csv`, 855 filas: 214 de `fuentes_utilizadas` y 641 por afirmación, solo de B3.
