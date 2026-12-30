"""Cálculo de horas trabajadas por día: red de oficina + reportes de servicio.

Reglas confirmadas:
- Reporte firmado y no eliminado: (Fin - Inicio) + TiempoTraslado - comida.
- La comida se descuenta una sola vez por día (horario o reporte).
- Se unen los intervalos de presencia de red y de reportes para no duplicar
  tiempo cuando el reporte cae dentro de la jornada detectada por la red.
- Los traslados se suman como tiempo adicional.
"""

from datetime import date, datetime, time, timedelta


def _minutos(a, b):
    if not a or not b or b <= a:
        return 0.0
    return (b - a).total_seconds() / 60.0


def unir_intervalos(intervalos):
    """Une intervalos que se traslapan o se tocan."""
    validos = [(a, b) for a, b in (intervalos or []) if a and b and b > a]
    if not validos:
        return []
    validos.sort(key=lambda x: x[0])
    unidos = [validos[0]]
    for a, b in validos[1:]:
        prev_a, prev_b = unidos[-1]
        if a <= prev_b:
            if b > prev_b:
                unidos[-1] = (prev_a, b)
        else:
            unidos.append((a, b))
    return unidos


def minutos_union(intervalos):
    return sum(_minutos(a, b) for a, b in unir_intervalos(intervalos))


def calcular_dia(
    fecha,
    red_inicio=None,
    red_fin=None,
    bloques_reporte=None,
    traslado_min=0.0,
    comida_reporte=False,
    comida_horario_min=0,
    ahora=None,
):
    """Calcula los minutos trabajados de un usuario en un día.

    `bloques_reporte` son intervalos (inicio, fin) ya recortados al día.
    `red_inicio`/`red_fin` son el primer ENTRADA y último SALIDA del día.
    Devuelve un dict con el total y el desglose para auditoría.
    """
    dia_inicio = datetime.combine(fecha, time.min)
    dia_fin = dia_inicio + timedelta(days=1)
    intervalos = []

    if red_inicio and red_fin:
        a = max(red_inicio, dia_inicio)
        b = min(red_fin, dia_fin)
        if b > a:
            intervalos.append((a, b))

    for a, b in (bloques_reporte or []):
        if not a or not b:
            continue
        ini = max(a, dia_inicio)
        fin = min(b, dia_fin)
        if fin > ini:
            intervalos.append((ini, fin))

    servicio_min = minutos_union(intervalos)
    traslado = max(0.0, float(traslado_min or 0.0))
    if servicio_min <= 0:
        return {
            "minutos": 0,
            "minutos_servicio": 0,
            "minutos_traslado": 0,
            "minutos_comida": 0,
        }

    bruto = servicio_min + traslado
    # La comida del horario solo aplica en jornadas completas; en un día
    # parcial (por ejemplo, una entrada reciente) restarla dejaría casi cero.
    comida_horario = int(comida_horario_min or 0) if bruto >= 6 * 60 else 0
    comida_reporte_min = 60 if comida_reporte else 0
    comida = max(comida_horario, comida_reporte_min)
    total = max(0, round(bruto - comida))
    return {
        "minutos": int(total),
        "minutos_servicio": int(round(servicio_min)),
        "minutos_traslado": int(round(traslado)),
        "minutos_comida": int(comida),
        "minutos_red": int(round(_minutos(red_inicio, red_fin))) if red_inicio and red_fin else 0,
    }


def minutos_desde_horas(valor):
    try:
        return max(0.0, float(valor or 0) * 60.0)
    except (TypeError, ValueError):
        return 0.0
