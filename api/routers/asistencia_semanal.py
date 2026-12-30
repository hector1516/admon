"""api/routers/asistencia_semanal.py - Reporte semanal de asistencia por MAC."""
from fastapi import APIRouter, HTTPException, Depends, Query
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


@router.get("/api/asistencia/semanal")
def asistencia_semanal(
    semana: Optional[str] = None,  # YYYY-MM-DD (lunes)
    id_usuario: Optional[int] = None,
    current_user: dict = Depends(get_current_user),
):
    """Reporte semanal de asistencia automatica (MAC address).

    Si no se pasa semana, usa la semana actual (lunes a viernes).
    Si se pasa id_usuario, filtra por ese usuario.
    """
    if semana:
        try:
            lunes = datetime.strptime(semana, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Formato de fecha invalido (YYYY-MM-DD)")
    else:
        hoy = date.today()
        lunes = hoy - timedelta(days=hoy.weekday())

    viernes = lunes + timedelta(days=4)

    conn = get_connection()
    cur = conn.cursor(as_dict=True)
    try:
        sql = """
            SELECT
                d.IdUsuario AS id_usuario,
                ISNULL(u.Nombre, '(sin usuario)') AS nombre,
                CAST(COALESCE(p.FechaDeteccion, p.FechaHora) AS DATE) AS fecha,
                MIN(CASE WHEN p.TipoEvento = 'ENTRADA' THEN COALESCE(p.FechaDeteccion, p.FechaHora) END) AS primera_entrada,
                MAX(CASE WHEN p.TipoEvento = 'SALIDA' THEN COALESCE(p.FechaDeteccion, p.FechaHora) END) AS ultima_salida,
                COUNT(*) AS eventos
            FROM HUB_NetworkPresence p
            JOIN HUB_NetworkDevices d ON d.Id = p.IdDispositivo
            LEFT JOIN HUB_Users u ON u.Id = d.IdUsuario
            WHERE COALESCE(p.FechaDeteccion, p.FechaHora) >= %s
              AND COALESCE(p.FechaDeteccion, p.FechaHora) < %s
              AND d.IdUsuario IS NOT NULL
        """
        params = [lunes.strftime("%Y-%m-%d"), (viernes + timedelta(days=1)).strftime("%Y-%m-%d")]

        if id_usuario:
            sql += " AND d.IdUsuario = %s"
            params.append(id_usuario)

        sql += " GROUP BY d.IdUsuario, u.Nombre, CAST(COALESCE(p.FechaDeteccion, p.FechaHora) AS DATE)"
        sql += " ORDER BY u.Nombre, fecha"

        cur.execute(sql, tuple(params))
        filas = cur.fetchall() or []

        # Agrupar por usuario
        por_usuario = {}
        for f in filas:
            uid = f["id_usuario"]
            if uid not in por_usuario:
                por_usuario[uid] = {
                    "id_usuario": uid,
                    "nombre": f["nombre"],
                    "dias": [],
                }
            entrada = f.get("primera_entrada")
            salida = f.get("ultima_salida")
            por_usuario[uid]["dias"].append({
                "fecha": f["fecha"].strftime("%Y-%m-%d") if hasattr(f["fecha"], "strftime") else str(f["fecha"]),
                "primera_entrada": entrada.strftime("%H:%M") if hasattr(entrada, "strftime") else str(entrada) if entrada else None,
                "ultima_salida": salida.strftime("%H:%M") if hasattr(salida, "strftime") else str(salida) if salida else None,
                "eventos": f.get("eventos", 0),
            })

        usuarios = list(por_usuario.values())
        return {
            "semana": lunes.strftime("%Y-%m-%d"),
            "semana_fin": viernes.strftime("%Y-%m-%d"),
            "usuarios": usuarios,
            "total_usuarios": len(usuarios),
        }
    finally:
        cur.close()
        conn.close()


@router.get("/api/asistencia/semanal/exportar")
def exportar_semanal(
    semana: Optional[str] = None,
    id_usuario: Optional[int] = None,
    formato: str = "json",
    current_user: dict = Depends(get_current_user),
):
    """Exporta el reporte semanal. Por ahora devuelve JSON; PDF/Excel se agregan después."""
    return asistencia_semanal(semana=semana, id_usuario=id_usuario, current_user=current_user)
