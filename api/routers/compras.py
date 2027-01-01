"""api/routers/compras.py — endpoints de Compras en Línea (seguimiento de paquetes)."""
from fastapi import APIRouter, HTTPException, Depends, Query
from api import main as _m
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/token")

def get_connection():
    return _m.get_connection()

def get_current_user(token: str = Depends(oauth2_scheme)):
    return _m.get_current_user(token)

COLS = ("Id, Plataforma, Descripcion, FechaPedido, FechaEnviado, FechaEnReparto, "
        "FechaEntregado, FechaEstimada, Estado, IdCorreoPedido, IdCorreoEnviado, "
        "IdCorreoEnReparto, IdCorreoEntregado, Activo, FechaCreacion")

FECHAS = ("FechaPedido", "FechaEnviado", "FechaEnReparto", "FechaEntregado",
          "FechaEstimada", "FechaCreacion")

def _convertir_fechas(row):
    r = dict(row)
    for k in FECHAS:
        if r.get(k) is not None:
            r[k] = str(r[k])
    return r


@router.get("/api/compras")
def listar_compras(estado: Optional[str] = None, plataforma: Optional[str] = None,
                   busqueda: Optional[str] = None,
                   limit: int = Query(50, ge=1, le=200),
                   offset: int = Query(0, ge=0),
                   current_user: dict = Depends(get_current_user)):
    """Lista compras con filtros opcionales y paginación."""
    conn = get_connection()
    try:
        cur = conn.cursor(as_dict=True)
        where = ["Activo = 1"]
        params = []
        if estado:
            where.append("Estado = %s")
            params.append(estado)
        if plataforma:
            where.append("Plataforma = %s")
            params.append(plataforma)
        if busqueda:
            where.append("Descripcion LIKE %s")
            params.append(f"%{busqueda}%")
        w = " AND ".join(where)

        cur.execute(
            f"SELECT {COLS} FROM HUB_Compras WHERE {w} "
            "ORDER BY FechaPedido DESC OFFSET %s ROWS FETCH NEXT %s ROWS ONLY",
            tuple(params + [offset, limit]))
        rows = [_convertir_fechas(r) for r in cur.fetchall()]

        cur.execute(f"SELECT COUNT(*) AS total FROM HUB_Compras WHERE {w}", tuple(params))
        total = (cur.fetchone() or {}).get("total", 0) or 0
        return {"compras": rows, "total": total, "limit": limit, "offset": offset}
    finally:
        conn.close()


@router.get("/api/compras/resumen")
def resumen_compras(current_user: dict = Depends(get_current_user)):
    """KPIs de compras."""
    conn = get_connection()
    try:
        cur = conn.cursor(as_dict=True)
        cur.execute("""
            SELECT COUNT(*) AS total,
                SUM(CASE WHEN Estado = 'pedido' THEN 1 ELSE 0 END) AS pedidos,
                SUM(CASE WHEN Estado = 'enviado' THEN 1 ELSE 0 END) AS enviados,
                SUM(CASE WHEN Estado = 'en_reparto' THEN 1 ELSE 0 END) AS en_reparto,
                SUM(CASE WHEN Estado = 'entregado' THEN 1 ELSE 0 END) AS entregados
            FROM HUB_Compras WHERE Activo = 1
        """)
        row = cur.fetchone() or {}
        return {
            "total": row.get("total") or 0,
            "pedidos": row.get("pedidos") or 0,
            "enviados": row.get("enviados") or 0,
            "en_reparto": row.get("en_reparto") or 0,
            "entregados": row.get("entregados") or 0,
        }
    finally:
        conn.close()


@router.post("/api/compras/sync")
def sync_compras(current_user: dict = Depends(get_current_user)):
    """Fuerza sync manual (el worker lo hace automáticamente cada 5 min)."""
    return {"ok": True, "mensaje": "Sync programado. La TV lo toma en su próxima vuelta."}


@router.get("/api/compras/{compra_id:int}")
def obtener_compra(compra_id: int, current_user: dict = Depends(get_current_user)):
    """Obtiene una compra por ID."""
    conn = get_connection()
    try:
        cur = conn.cursor(as_dict=True)
        cur.execute(f"SELECT {COLS} FROM HUB_Compras WHERE Id = %s AND Activo = 1", (compra_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Compra no encontrada")
        return _convertir_fechas(row)
    finally:
        conn.close()
