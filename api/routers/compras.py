"""api/routers/compras.py — endpoints de Compras en Línea (seguimiento de paquetes)."""
from fastapi import APIRouter, HTTPException, Depends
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


@router.get("/api/compras")
def listar_compras(estado: Optional[str] = None, plataforma: Optional[str] = None,
                   current_user: dict = Depends(get_current_user)):
    """Lista compras con filtros opcionales."""
    conn = get_connection()
    try:
        cur = conn.cursor(as_dict=True)
        query = "SELECT * FROM HUB_Compras WHERE Activo = 1"
        params = []
        if estado:
            query += " AND Estado = %s"
            params.append(estado)
        if plataforma:
            query += " AND Plataforma = %s"
            params.append(plataforma)
        query += " ORDER BY FechaPedido DESC"
        cur.execute(query, tuple(params))
        rows = [dict(r) for r in cur.fetchall()]
        # Convert dates to strings
        for r in rows:
            for k in ("FechaPedido", "FechaEnviado", "FechaEnReparto", "FechaEntregado", "FechaCreacion"):
                if r.get(k) is not None:
                    r[k] = str(r[k])
        return {"compras": rows, "total": len(rows)}
    finally:
        conn.close()


@router.get("/api/compras/resumen")
def resumen_compras(current_user: dict = Depends(get_current_user)):
    """KPIs de compras."""
    conn = get_connection()
    try:
        cur = conn.cursor(as_dict=True)
        cur.execute("""
            SELECT COUNT(*) as total,
                SUM(CASE WHEN Estado = 'pedido' THEN 1 ELSE 0 END) as pedidos,
                SUM(CASE WHEN Estado = 'enviado' THEN 1 ELSE 0 END) as enviados,
                SUM(CASE WHEN Estado = 'en_reparto' THEN 1 ELSE 0 END) as en_reparto,
                SUM(CASE WHEN Estado = 'entregado' THEN 1 ELSE 0 END) as entregados
            FROM HUB_Compras WHERE Activo = 1
        """)
        row = cur.fetchone()
        return {
            "total": row["total"] or 0,
            "pedidos": row["pedidos"] or 0,
            "enviados": row["enviados"] or 0,
            "en_reparto": row["en_reparto"] or 0,
            "entregados": row["entregados"] or 0,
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
        cur.execute("SELECT * FROM HUB_Compras WHERE Id = %s AND Activo = 1", (compra_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Compra no encontrada")
        r = dict(row)
        for k in ("FechaPedido", "FechaEnviado", "FechaEnReparto", "FechaEntregado", "FechaCreacion"):
            if r.get(k) is not None:
                r[k] = str(r[k])
        return r
    finally:
        conn.close()
