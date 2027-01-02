"""api/routers/horas_extras.py - Modulo de horas extras en Admon (vista admin)."""
from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import Response
from api import main as _m
from fastapi.security import OAuth2PasswordBearer
from typing import Optional, List
from pydantic import BaseModel
from datetime import datetime, date, timedelta
import sys, os, io

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/token")

def get_connection():
    return _m.get_connection()

def get_current_user(token: str = Depends(oauth2_scheme)):
    return _m.get_current_user(token)

router = APIRouter()

class FilaHoras(BaseModel):
    fecha: str
    hora_entrada: Optional[str] = None
    hora_salida: Optional[str] = None
    horas_comida: Optional[float] = 0.0
    horas_traslado: Optional[float] = 0.0
    hora_extra: Optional[float] = 0.0
    descripcion: Optional[str] = ""
    cliente: Optional[str] = ""
    calificacion: Optional[int] = None
    nota: Optional[str] = None
    origen: Optional[str] = "MANUAL"

class CerrarReq(BaseModel):
    user_id: int
    filas: List[FilaHoras]
    notas: Optional[str] = None

def _check_permiso(user):
    """Verifica que el usuario tenga permiso para ver horas extras de otros."""
    if not (user.get("AccesoReportes") or user.get("AccesoUsuarios") or user.get("AccesoConfiguracion")):
        raise HTTPException(status_code=403, detail="Sin permiso para ver horas extras")


@router.get("/usuarios")
def listar_usuarios(current_user: dict = Depends(get_current_user)):
    """Lista usuarios activos para el filtro."""
    _check_permiso(current_user)
    conn = get_connection()
    cur = conn.cursor(as_dict=True)
    try:
        cur.execute("SELECT Id, Nombre FROM HUB_Users WHERE Activo = 1 ORDER BY Nombre")
        rows = cur.fetchall()
        return {"usuarios": [{"id": r["Id"], "nombre": r["Nombre"]} for r in (rows or [])]}
    finally:
        cur.close()
        conn.close()


@router.get("/borrador")
def get_borrador(user_id: int = Query(...), current_user: dict = Depends(get_current_user)):
    """Obtiene horas extras pendientes de un usuario."""
    _check_permiso(current_user)
    conn = get_connection()
    cur = conn.cursor(as_dict=True)
    try:
        cur.execute("""
            SELECT Id, Fecha, HoraEntrada, HoraSalida, HorasComida, HorasTraslado,
                   HorasExtrasCalculadas, Descripcion, Cliente, Calificacion, Nota, Origen
            FROM HUB_HorasExtrasRegistros
            WHERE IdUsuario = %s AND Estatus = 'Pendiente'
            ORDER BY Fecha ASC
        """, (user_id,))
        rows = cur.fetchall()
        filas = []
        acc = 0.0
        for r in (rows or []):
            he = float(r.get("HorasExtrasCalculadas") or 0)
            acc += he
            filas.append({
                "fecha": r["Fecha"].strftime("%Y-%m-%d") if hasattr(r["Fecha"], "strftime") else str(r["Fecha"])[:10],
                "hora_entrada": r["HoraEntrada"].strftime("%H:%M") if r.get("HoraEntrada") and hasattr(r["HoraEntrada"], "strftime") else (str(r["HoraEntrada"])[:5] if r.get("HoraEntrada") else None),
                "hora_salida": r["HoraSalida"].strftime("%H:%M") if r.get("HoraSalida") and hasattr(r["HoraSalida"], "strftime") else (str(r["HoraSalida"])[:5] if r.get("HoraSalida") else None),
                "horas_comida": float(r.get("HorasComida") or 0),
                "horas_traslado": float(r.get("HorasTraslado") or 0),
                "hora_extra": he,
                "descripcion": r.get("Descripcion") or "",
                "cliente": r.get("Cliente") or "",
                "calificacion": r.get("Calificacion"),
                "nota": r.get("Nota") or "",
                "origen": r.get("Origen") or "MANUAL",
                "hora_acc": round(acc, 2),
            })
        total = sum(f["hora_extra"] for f in filas)
        return {"filas": filas, "total_horas": round(total, 2), "total_registros": len(filas)}
    finally:
        cur.close()
        conn.close()


@router.get("/reportes")
def listar_reportes(user_id: int = Query(...), current_user: dict = Depends(get_current_user)):
    """Lista reportes cerrados de un usuario."""
    _check_permiso(current_user)
    conn = get_connection()
    cur = conn.cursor(as_dict=True)
    try:
        cur.execute("""
            SELECT Id, Folio, FechaGeneracion, PeriodoInicio, PeriodoFin,
                   TotalHorasExtras, TotalMonto, Estatus, Notas
            FROM HUB_HorasExtrasReportes
            WHERE IdUsuario = %s
            ORDER BY FechaGeneracion DESC
        """, (user_id,))
        rows = cur.fetchall()
        for r in (rows or []):
            for k in ('FechaGeneracion', 'PeriodoInicio', 'PeriodoFin'):
                if r.get(k) is not None and hasattr(r[k], 'strftime'):
                    r[k] = r[k].strftime('%Y-%m-%d') if 'Periodo' in k or 'Fecha' in k else r[k].strftime('%Y-%m-%d %H:%M:%S')
        return {"reportes": rows, "total": len(rows)}
    finally:
        cur.close()
        conn.close()


@router.get("/reporte/{id_reporte}/pdf")
def pdf_reporte(id_reporte: int, current_user: dict = Depends(get_current_user)):
    """Descarga PDF de un reporte cerrado."""
    _check_permiso(current_user)
    conn = get_connection()
    cur = conn.cursor(as_dict=True)
    try:
        cur.execute("""
            SELECT r.Id, r.IdUsuario, r.Folio, r.FechaGeneracion, r.PeriodoInicio, r.PeriodoFin,
                   r.TotalHorasExtras, r.TotalMonto, r.SueldoSemana, r.Estatus, r.Notas,
                   u.Nombre
            FROM HUB_HorasExtrasReportes r
            LEFT JOIN HUB_Users u ON u.Id = r.IdUsuario
            WHERE r.Id = %s
        """, (id_reporte,))
        reporte = cur.fetchone()
        if not reporte:
            raise HTTPException(status_code=404, detail="Reporte no encontrado")
        cur2 = conn.cursor(as_dict=True)
        cur2.execute("""
            SELECT Fecha, HoraEntrada, HoraSalida, HorasComida, HorasTraslado,
                   HorasExtrasCalculadas, Descripcion, Cliente, Calificacion, Nota
            FROM HUB_HorasExtrasRegistros
            WHERE IdReporte = %s
            ORDER BY Fecha ASC
        """, (id_reporte,))
        rows = cur2.fetchall()
        registros = []
        for r in (rows or []):
            registros.append({
                'Fecha': r.get('Fecha'), 'HoraEntrada': r.get('HoraEntrada'),
                'HoraSalida': r.get('HoraSalida'), 'HorasComida': r.get('HorasComida'),
                'HorasTraslado': r.get('HorasTraslado'),
                'HorasExtrasCalculadas': r.get('HorasExtrasCalculadas'),
                'Descripcion': r.get('Descripcion'), 'Cliente': r.get('Cliente'),
                'Calificacion': r.get('Calificacion'), 'Nota': r.get('Nota'),
            })
        from api.pdf_reporte import generate_horas_extras_reporte_pdf
        nombre = reporte.get("Nombre") or "Empleado"
        total_horas = float(reporte.get("TotalHorasExtras") or 0)
        sueldo = float(reporte.get("SueldoSemana") or 0)
        pi = reporte.get("PeriodoInicio")
        pf = reporte.get("PeriodoFin")
        notas = reporte.get("Notas")
        folio = reporte.get("Folio")
        pdf_bytes = generate_horas_extras_reporte_pdf(
            nombre=nombre, registros=registros, total_horas=total_horas,
            sueldo_semana=sueldo, periodo_inicio=pi, periodo_fin=pf,
            notas=notas, folio=folio,
        )
        if not pdf_bytes:
            raise HTTPException(status_code=500, detail="Error generando PDF")
        return Response(content=pdf_bytes, media_type="application/pdf",
                        headers={"Content-Disposition": f"inline; filename={folio or 'reporte'}.pdf"})
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cur.close()
        conn.close()
