"""api/routers/guardias.py - Rol de guardias de fin de semana."""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
from pydantic import BaseModel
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


class GuardiaIn(BaseModel):
    fecha_inicio: str
    fecha_fin: str
    id_usuario: int
    tipo: str = "fin_semana"
    notas: Optional[str] = None


@router.get("/api/guardias")
def listar_guardias(mes: Optional[int] = None, anio: Optional[int] = None,
                    current_user: dict = Depends(get_current_user)):
    conn = get_connection()
    try:
        cur = conn.cursor(as_dict=True)
        sql = """SELECT g.Id, g.FechaInicio, g.FechaFin, g.IdUsuario, g.Tipo, g.Notas,
                        g.Creado, u.Nombre AS NombreUsuario, u.Email
                 FROM HUB_Guardias g JOIN HUB_Users u ON u.Id = g.IdUsuario WHERE 1=1"""
        params = []
        if mes and anio:
            sql += " AND MONTH(g.FechaInicio) = %s AND YEAR(g.FechaInicio) = %s"
            params += [mes, anio]
        elif anio:
            sql += " AND YEAR(g.FechaInicio) = %s"
            params += [anio]
        sql += " ORDER BY g.FechaInicio ASC"
        cur.execute(sql, tuple(params))
        filas = cur.fetchall() or []
        cur.close()
        out = []
        for f in filas:
            out.append({
                "id": f["Id"],
                "fecha_inicio": f["FechaInicio"].strftime("%Y-%m-%d") if hasattr(f["FechaInicio"], "strftime") else str(f["FechaInicio"]),
                "fecha_fin": f["FechaFin"].strftime("%Y-%m-%d") if hasattr(f["FechaFin"], "strftime") else str(f["FechaFin"]),
                "id_usuario": f["IdUsuario"],
                "nombre": f["NombreUsuario"],
                "email": f["Email"],
                "tipo": f["Tipo"],
                "notas": f["Notas"],
            })
        return {"guardias": out}
    finally:
        conn.close()


@router.get("/api/guardias/hoy")
def guardia_hoy(current_user: dict = Depends(get_current_user)):
    conn = get_connection()
    try:
        cur = conn.cursor(as_dict=True)
        cur.execute("""SELECT g.Id, g.FechaInicio, g.FechaFin, g.IdUsuario, g.Tipo, g.Notas,
                              u.Nombre AS NombreUsuario
                       FROM HUB_Guardias g JOIN HUB_Users u ON u.Id = g.IdUsuario
                       WHERE GETDATE() BETWEEN g.FechaInicio AND g.FechaFin""")
        fila = cur.fetchone()
        cur.close()
        if not fila:
            return {"guardia": None}
        return {"guardia": {
            "id": fila["Id"],
            "fecha_inicio": fila["FechaInicio"].strftime("%Y-%m-%d"),
            "fecha_fin": fila["FechaFin"].strftime("%Y-%m-%d"),
            "id_usuario": fila["IdUsuario"],
            "nombre": fila["NombreUsuario"],
            "tipo": fila["Tipo"],
            "notas": fila["Notas"],
        }}
    finally:
        conn.close()


@router.get("/api/guardias/mias")
def mis_guardias(current_user: dict = Depends(get_current_user)):
    conn = get_connection()
    try:
        cur = conn.cursor(as_dict=True)
        cur.execute("""SELECT g.Id, g.FechaInicio, g.FechaFin, g.Tipo, g.Notas
                       FROM HUB_Guardias g WHERE g.IdUsuario = %s ORDER BY g.FechaInicio ASC""",
                    (current_user["id"],))
        filas = cur.fetchall() or []
        cur.close()
        out = []
        for f in filas:
            out.append({
                "id": f["Id"],
                "fecha_inicio": f["FechaInicio"].strftime("%Y-%m-%d"),
                "fecha_fin": f["FechaFin"].strftime("%Y-%m-%d"),
                "tipo": f["Tipo"],
                "notas": f["Notas"],
            })
        return {"guardias": out}
    finally:
        conn.close()


@router.post("/api/guardias")
def crear_guardia(body: GuardiaIn, current_user: dict = Depends(get_current_user)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("""INSERT INTO HUB_Guardias (FechaInicio, FechaFin, IdUsuario, Tipo, Notas, CreadoPor)
                       VALUES (%s, %s, %s, %s, %s, %s)""",
                    (body.fecha_inicio, body.fecha_fin, body.id_usuario, body.tipo, body.notas, current_user["id"]))
        conn.commit()
        cur.close()
        return {"ok": True}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@router.put("/api/guardias/{id_guardia}")
def editar_guardia(id_guardia: int, body: GuardiaIn, current_user: dict = Depends(get_current_user)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("""UPDATE HUB_Guardias SET FechaInicio=%s, FechaFin=%s, IdUsuario=%s, Tipo=%s,
                       Notas=%s, Modificado=GETDATE() WHERE Id=%s""",
                    (body.fecha_inicio, body.fecha_fin, body.id_usuario, body.tipo, body.notas, id_guardia))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Guardia no encontrada")
        conn.commit()
        cur.close()
        return {"ok": True}
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@router.delete("/api/guardias/{id_guardia}")
def eliminar_guardia(id_guardia: int, current_user: dict = Depends(get_current_user)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM HUB_Guardias WHERE Id = %s", (id_guardia,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Guardia no encontrada")
        conn.commit()
        cur.close()
        return {"ok": True}
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@router.post("/api/guardias/generar-rotacion")
def generar_rotacion(anio: int, mes_inicio: int, mes_fin: int,
                     ids_usuarios: str, current_user: dict = Depends(get_current_user)):
    """Genera rotación automática: asigna ingenieros a fines de semana en rotación."""
    import datetime
    ids = [int(x.strip()) for x in ids_usuarios.split(",") if x.strip()]
    if not ids:
        raise HTTPException(status_code=400, detail="Se requieren IDs de usuarios")
    conn = get_connection()
    try:
        cur = conn.cursor()
        # Obtener fines de semana del rango
        fecha = datetime.date(anio, mes_inicio, 1)
        # Avanzar al primer sábado
        while fecha.weekday() != 5:
            fecha += datetime.timedelta(days=1)
        idx = 0
        creados = 0
        while fecha.month <= mes_fin and fecha.year == anio:
            fin = fecha + datetime.timedelta(days=1)  # domingo
            if fecha.month > mes_fin:
                break
            cur.execute("""INSERT INTO HUB_Guardias (FechaInicio, FechaFin, IdUsuario, Tipo, CreadoPor)
                           VALUES (%s, %s, %s, 'fin_semana', %s)""",
                        (fecha.isoformat(), fin.isoformat(), ids[idx % len(ids)], current_user["id"]))
            creados += 1
            idx += 1
            fecha += datetime.timedelta(days=7)
        conn.commit()
        cur.close()
        return {"ok": True, "creados": creados}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()
