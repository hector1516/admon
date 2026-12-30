"""usage_bonus.py - Bonos ECCSA Legends por uso de Admon.

Corre en segundo plano y otorga puntos por:
  - actividad_diaria: cualquier uso real de Admon durante el dia.
  - uso_admon_diario: uso activo (15+ peticiones o 5+ minutos de separacion).
  - sesion_admon_larga: primera y ultima peticion separadas 30+ minutos.
  - uso_ia_diario: respaldo para mensajes enviados a ECCSA IA.

La fuente es HUB_ApiUsage (telemetria de requests) y HUB_JarvisMensajes.
"""

import logging
import threading
import time
from datetime import datetime, timedelta

logger = logging.getLogger("usage_bonus")

_INTERVAL_SEG = 3600
_Hilo = None
_Lock = threading.Lock()

MIN_PETICIONES_ACTIVIDAD = 5
MIN_MINUTOS_ACTIVIDAD = 5
MIN_PETICIONES_USO = 15
MIN_MINUTOS_USO = 5
MIN_MINUTOS_SESION_LARGA = 30


def _hoy_ref() -> int:
    from tz_mx import now_mx
    return int(now_mx().strftime("%Y%m%d"))


def _mapa_usuarios(cur) -> dict:
    cur.execute("SELECT Id, Nombre, Email FROM HUB_Users WHERE Activo = 1")
    por_nombre = {}
    por_email = {}
    for uid, nombre, email in cur.fetchall():
        if nombre:
            por_nombre[str(nombre).strip().lower()] = uid
        if email:
            por_email[str(email).strip().lower()] = uid
    return por_nombre, por_email


def _resolver_usuario(usuario, por_nombre, por_email):
    if not usuario:
        return None
    key = str(usuario).strip().lower()
    if key in por_nombre:
        return por_nombre[key]
    if key in por_email:
        return por_email[key]
    # Algunos tokens guardan "nombre@dominio"; intentar el local part.
    if "@" in key:
        local = key.split("@", 1)[0]
        if local in por_nombre:
            return por_nombre[local]
    return None


def _run_once():
    try:
        from api import main as _m
        conn = _m.get_connection()
    except Exception as e:
        logger.warning("usage_bonus: sin conexion: %s", e)
        return

    try:
        cursor = conn.cursor()
        por_nombre, por_email = _mapa_usuarios(cursor)

        # --- Uso de Admon por usuario y dia ---
        cursor.execute("""
            SELECT Usuario, COUNT(*) AS Total,
                   MIN(Fecha) AS Primera, MAX(Fecha) AS Ultima
            FROM HUB_ApiUsage
            WHERE CAST(Fecha AS date) = CAST(GETDATE() AS date)
              AND Usuario IS NOT NULL
            GROUP BY Usuario
        """)
        for usuario, total, primera, ultima in cursor.fetchall():
            uid = _resolver_usuario(usuario, por_nombre, por_email)
            if not uid:
                continue
            span_min = 0.0
            if primera and ultima:
                span_min = (ultima - primera).total_seconds() / 60.0

            ref = _hoy_ref()
            try:
                from api.routers.passkeys import legends_registrar_metrica
                if total >= MIN_PETICIONES_ACTIVIDAD or span_min >= MIN_MINUTOS_ACTIVIDAD:
                    legends_registrar_metrica(uid, "actividad_diaria", referencia_id=ref)
                if total >= MIN_PETICIONES_USO or span_min >= MIN_MINUTOS_USO:
                    legends_registrar_metrica(uid, "uso_admon_diario", referencia_id=ref)
                if span_min >= MIN_MINUTOS_SESION_LARGA:
                    legends_registrar_metrica(uid, "sesion_admon_larga", referencia_id=ref)
            except Exception as e:
                logger.debug("usage_bonus admon %s: %s", uid, e)

        # --- Uso de ECCSA IA por usuario y dia (respaldo) ---
        cursor.execute("""
            SELECT c.IdUsuario, COUNT(*) AS Total
            FROM HUB_JarvisMensajes m
            JOIN HUB_JarvisConversaciones c ON c.Id = m.IdConversacion
            WHERE m.[Role] = 'user'
              AND CAST(m.FechaRegistro AS date) = CAST(GETDATE() AS date)
            GROUP BY c.IdUsuario
        """)
        for uid, total in cursor.fetchall():
            if not uid or (total or 0) < 1:
                continue
            try:
                from api.routers.passkeys import legends_registrar_metrica
                legends_registrar_metrica(uid, "uso_ia_diario", referencia_id=_hoy_ref())
            except Exception as e:
                logger.debug("usage_bonus ia %s: %s", uid, e)

        try:
            conn.close()
        except Exception:
            pass
    except Exception as e:
        logger.warning("usage_bonus: error en ciclo: %s", e)
        try:
            conn.close()
        except Exception:
            pass


def _loop():
    # Primera corrida diferida para no competir con el arranque.
    time.sleep(120)
    while True:
        _run_once()
        time.sleep(_INTERVAL_SEG)


def start():
    global _Hilo
    with _Lock:
        if _Hilo is not None and _Hilo.is_alive():
            return
        hilo = threading.Thread(target=_loop, daemon=True, name="usage-bonus")
        hilo.start()
        _Hilo = hilo
        logger.info("usage_bonus iniciado")
