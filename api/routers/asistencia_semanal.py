"""api/routers/asistencia_semanal.py - Reporte semanal de asistencia por red."""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
from datetime import date, datetime, timedelta
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

router = APIRouter()

def get_connection():
    from api import main as _m
    return _m.get_connection()

from fastapi.security import OAuth2PasswordBearer
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/token")

def get_current_user(token: str = Depends(oauth2_scheme)):
    from api import main as _m
    return _m.get_current_user(token)


def _fmt_hora(valor):
    if valor is None:
        return ""
    if hasattr(valor, "strftime"):
        return valor.strftime("%H:%M")
    texto = str(valor).strip()
    return texto[:5] if texto else ""


@router.get("/api/asistencia/semanal")
def asistencia_semanal(
    semana: Optional[str] = None,
    id_usuario: Optional[int] = None,
    current_user: dict = Depends(get_current_user),
):
    """Asistencia semanal de todos los usuarios activos según la red.

    La semana corre de lunes a domingo. Incluye a todos los usuarios activos
    aunque algún día no tengan registro; así se distingue "sin registro" de
    "sin dispositivo asignado".
    """
    if not current_user.get("acceso_usuarios"):
        raise HTTPException(status_code=403, detail="No access")
    if semana:
        try:
            fecha = datetime.strptime(semana, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Formato de fecha invalido (YYYY-MM-DD)")
        lunes = fecha - timedelta(days=fecha.weekday())
    else:
        hoy = date.today()
        lunes = hoy - timedelta(days=hoy.weekday())
    domingo = lunes + timedelta(days=6)
    hoy = date.today()

    conn = get_connection()
    cur = conn.cursor(as_dict=True)
    try:
        usuarios_base = []
        cur.execute(
            "SELECT Id AS id_usuario, ISNULL(Nombre, '(sin usuario)') AS nombre "
            "FROM HUB_Users WHERE Activo = 1 ORDER BY Nombre"
        )
        for r in cur.fetchall() or []:
            uid = int(r["id_usuario"])
            if id_usuario and uid != int(id_usuario):
                continue
            usuarios_base.append({"id_usuario": uid, "nombre": r.get("nombre") or "(sin usuario)"})

        macs_por_usuario = {}
        cur.execute("""
            SELECT IdUsuario, MACAddress
            FROM HUB_NetworkDevices
            WHERE IdUsuario IS NOT NULL
              AND Activo = 1
              AND LTRIM(RTRIM(ISNULL(MACAddress, ''))) <> ''
            ORDER BY Id DESC
        """)
        for r in cur.fetchall() or []:
            uid = int(r["IdUsuario"])
            mac = str(r.get("MACAddress") or "").strip()
            if mac and mac not in macs_por_usuario.setdefault(uid, []):
                macs_por_usuario[uid].append(mac)

        sql = """
            SELECT
                d.IdUsuario AS id_usuario,
                ISNULL(u.Nombre, '(sin usuario)') AS nombre,
                CAST(COALESCE(p.FechaDeteccion, p.FechaHora) AS DATE) AS fecha,
                MIN(CASE WHEN p.TipoEvento = 'ENTRADA' THEN COALESCE(p.FechaDeteccion, p.FechaHora) END) AS primera_entrada,
                MAX(CASE WHEN p.TipoEvento = 'SALIDA' THEN COALESCE(p.FechaDeteccion, p.FechaHora) END) AS ultima_salida,
                COUNT(*) AS eventos
            FROM HUB_NetworkPresence p
            JOIN HUB_NetworkDevices d ON d.Id = p.IdDispositivo AND d.Activo = 1
            JOIN HUB_Users u ON u.Id = d.IdUsuario AND u.Activo = 1
            WHERE COALESCE(p.FechaDeteccion, p.FechaHora) >= %s
              AND COALESCE(p.FechaDeteccion, p.FechaHora) < %s
        """
        params = [lunes.strftime("%Y-%m-%d"), (domingo + timedelta(days=1)).strftime("%Y-%m-%d")]
        if id_usuario:
            sql += " AND d.IdUsuario = %s"
            params.append(int(id_usuario))
        sql += " GROUP BY d.IdUsuario, u.Nombre, CAST(COALESCE(p.FechaDeteccion, p.FechaHora) AS DATE)"
        cur.execute(sql, tuple(params))
        eventos_por_dia = {}
        for f in cur.fetchall() or []:
            uid = int(f["id_usuario"])
            fecha = f.get("fecha")
            fecha_txt = fecha.strftime("%Y-%m-%d") if hasattr(fecha, "strftime") else str(fecha)[:10]
            eventos_por_dia[(uid, fecha_txt)] = {
                "primera_entrada": _fmt_hora(f.get("primera_entrada")),
                "ultima_salida": _fmt_hora(f.get("ultima_salida")),
                "eventos": int(f.get("eventos") or 0),
            }

        # Último evento de cada usuario/día para saber si hoy sigue en sitio.
        cur.execute("""
            SELECT x.id_usuario, x.fecha, x.TipoEvento
            FROM (
                SELECT d.IdUsuario AS id_usuario,
                       CAST(COALESCE(p.FechaDeteccion, p.FechaHora) AS DATE) AS fecha,
                       p.TipoEvento,
                       ROW_NUMBER() OVER (
                           PARTITION BY d.IdUsuario, CAST(COALESCE(p.FechaDeteccion, p.FechaHora) AS DATE)
                           ORDER BY p.Id DESC
                       ) AS rn
                FROM HUB_NetworkPresence p
                JOIN HUB_NetworkDevices d ON d.Id = p.IdDispositivo AND d.Activo = 1
                JOIN HUB_Users u ON u.Id = d.IdUsuario AND u.Activo = 1
                WHERE COALESCE(p.FechaDeteccion, p.FechaHora) >= %s
                  AND COALESCE(p.FechaDeteccion, p.FechaHora) < %s
            ) x
            WHERE x.rn = 1
        """, tuple(params[:2]))
        ultimo_por_dia = {}
        for r in cur.fetchall() or []:
            uid = int(r["id_usuario"])
            fecha = r.get("fecha")
            fecha_txt = fecha.strftime("%Y-%m-%d") if hasattr(fecha, "strftime") else str(fecha)[:10]
            ultimo_por_dia[(uid, fecha_txt)] = str(r.get("TipoEvento") or "").upper()
    finally:
        cur.close()
        conn.close()

    usuarios = []
    for u in usuarios_base:
        uid = u["id_usuario"]
        dias = []
        dias_con_registro = 0
        for i in range(7):
            fecha = lunes + timedelta(days=i)
            fecha_txt = fecha.isoformat()
            ev = eventos_por_dia.get((uid, fecha_txt)) or {}
            entrada = ev.get("primera_entrada") or ""
            salida = ev.get("ultima_salida") or ""
            eventos = int(ev.get("eventos") or 0)
            if eventos:
                dias_con_registro += 1
            estado = "SIN_REGISTRO"
            salida_mostrar = salida
            if eventos:
                ultimo = ultimo_por_dia.get((uid, fecha_txt))
                if fecha == hoy and ultimo == "ENTRADA":
                    estado = "EN_SITIO"
                    # Salió y volvió: la salida anterior ya no aplica.
                    salida_mostrar = ""
                else:
                    estado = "CON_REGISTRO"
            dias.append({
                "fecha": fecha_txt,
                "entrada": entrada,
                "salida": salida_mostrar,
                "primera_entrada": entrada,
                "ultima_salida": salida_mostrar,
                "eventos": eventos,
                "estado": estado,
            })
        macs = macs_por_usuario.get(uid, [])
        usuarios.append({
            "id_usuario": uid,
            "nombre": u["nombre"],
            "macs": macs,
            "mac": (macs or [""])[0],
            "sin_dispositivo": len(macs) == 0,
            "dias_con_registro": dias_con_registro,
            "dias": dias,
        })

    return {
        "semana": lunes.isoformat(),
        "semana_fin": domingo.isoformat(),
        "hoy": hoy.isoformat(),
        "dias": [(lunes + timedelta(days=i)).isoformat() for i in range(7)],
        "usuarios": usuarios,
        "total_usuarios": len(usuarios),
        "con_registro": sum(1 for u in usuarios if u["dias_con_registro"] > 0),
    }


@router.get("/api/asistencia/semanal/exportar")
def exportar_semanal(
    semana: Optional[str] = None,
    id_usuario: Optional[int] = None,
    formato: str = "json",
    current_user: dict = Depends(get_current_user),
):
    """Exporta el reporte semanal (JSON por ahora)."""
    return asistencia_semanal(semana=semana, id_usuario=id_usuario, current_user=current_user)
