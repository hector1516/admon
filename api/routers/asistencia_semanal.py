"""api/routers/asistencia_semanal.py - Reporte semanal y mensual de asistencia por red."""
import calendar
from datetime import date, datetime, timedelta
from typing import Optional
import sys, os

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import Response
from fastapi.security import OAuth2PasswordBearer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/token")

MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]


def get_connection():
    from api import main as _m
    return _m.get_connection()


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


def _fecha_texto(valor):
    if hasattr(valor, "strftime"):
        return valor.strftime("%Y-%m-%d")
    return str(valor or "")[:10]


def _parse_semana(semana):
    if semana:
        try:
            fecha = datetime.strptime(semana, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Formato de fecha invalido (YYYY-MM-DD)")
        lunes = fecha - timedelta(days=fecha.weekday())
    else:
        hoy = date.today()
        lunes = hoy - timedelta(days=hoy.weekday())
    return lunes, lunes + timedelta(days=6)


def _consultar_rango(conn, inicio, fin, id_usuario=None):
    """Devuelve usuarios activos y eventos de red por día para un rango inclusivo."""
    cur = conn.cursor(as_dict=True)
    try:
        usuarios_base = []
        sql_usuarios = (
            "SELECT Id AS id_usuario, ISNULL(Nombre, '(sin usuario)') AS nombre "
            "FROM HUB_Users WHERE Activo = 1"
        )
        params_usuarios = []
        if id_usuario:
            sql_usuarios += " AND Id = %s"
            params_usuarios.append(int(id_usuario))
        sql_usuarios += " ORDER BY Nombre"
        cur.execute(sql_usuarios, tuple(params_usuarios))
        for r in cur.fetchall() or []:
            uid = int(r["id_usuario"])
            usuarios_base.append({"id_usuario": uid, "nombre": r.get("nombre") or "(sin usuario)"})

        macs_por_usuario = {}
        sql_macs = """
            SELECT IdUsuario, MACAddress
            FROM HUB_NetworkDevices
            WHERE IdUsuario IS NOT NULL
              AND Activo = 1
              AND LTRIM(RTRIM(ISNULL(MACAddress, ''))) <> ''
        """
        params_macs = []
        if id_usuario:
            sql_macs += " AND IdUsuario = %s"
            params_macs.append(int(id_usuario))
        sql_macs += " ORDER BY Id DESC"
        cur.execute(sql_macs, tuple(params_macs))
        for r in cur.fetchall() or []:
            uid = int(r["IdUsuario"])
            mac = str(r.get("MACAddress") or "").strip()
            if mac and mac not in macs_por_usuario.setdefault(uid, []):
                macs_por_usuario[uid].append(mac)

        inicio_txt = inicio.strftime("%Y-%m-%d")
        fin_exclusivo_txt = (fin + timedelta(days=1)).strftime("%Y-%m-%d")
        filtro = """
            FROM HUB_NetworkPresence p
            JOIN HUB_NetworkDevices d ON d.Id = p.IdDispositivo AND d.Activo = 1
            JOIN HUB_Users u ON u.Id = d.IdUsuario AND u.Activo = 1
            WHERE COALESCE(p.FechaDeteccion, p.FechaHora) >= %s
              AND COALESCE(p.FechaDeteccion, p.FechaHora) < %s
        """
        params = [inicio_txt, fin_exclusivo_txt]
        extra = ""
        if id_usuario:
            extra = " AND d.IdUsuario = %s"
            params.append(int(id_usuario))

        sql = """
            SELECT
                d.IdUsuario AS id_usuario,
                ISNULL(u.Nombre, '(sin usuario)') AS nombre,
                CAST(COALESCE(p.FechaDeteccion, p.FechaHora) AS DATE) AS fecha,
                MIN(CASE WHEN p.TipoEvento = 'ENTRADA' THEN COALESCE(p.FechaDeteccion, p.FechaHora) END) AS primera_entrada,
                MAX(CASE WHEN p.TipoEvento = 'SALIDA' THEN COALESCE(p.FechaDeteccion, p.FechaHora) END) AS ultima_salida,
                COUNT(*) AS eventos
        """ + filtro + extra + """
            GROUP BY d.IdUsuario, u.Nombre, CAST(COALESCE(p.FechaDeteccion, p.FechaHora) AS DATE)
        """
        cur.execute(sql, tuple(params))
        eventos_por_dia = {}
        for f in cur.fetchall() or []:
            uid = int(f["id_usuario"])
            fecha_txt = _fecha_texto(f.get("fecha"))
            eventos_por_dia[(uid, fecha_txt)] = {
                "primera_entrada": _fmt_hora(f.get("primera_entrada")),
                "ultima_salida": _fmt_hora(f.get("ultima_salida")),
                "eventos": int(f.get("eventos") or 0),
            }

        # Último evento de cada usuario/día para saber si hoy sigue en sitio.
        sql_ultimo = """
            SELECT x.id_usuario, x.fecha, x.TipoEvento
            FROM (
                SELECT
                    d.IdUsuario AS id_usuario,
                    CAST(COALESCE(p.FechaDeteccion, p.FechaHora) AS DATE) AS fecha,
                    p.TipoEvento,
                    ROW_NUMBER() OVER (
                        PARTITION BY d.IdUsuario, CAST(COALESCE(p.FechaDeteccion, p.FechaHora) AS DATE)
                        ORDER BY p.Id DESC
                    ) AS rn
        """ + filtro + extra + """
            ) x
            WHERE x.rn = 1
        """
        cur.execute(sql_ultimo, tuple(params))
        ultimo_por_dia = {}
        for r in cur.fetchall() or []:
            uid = int(r["id_usuario"])
            fecha_txt = _fecha_texto(r.get("fecha"))
            ultimo_por_dia[(uid, fecha_txt)] = str(r.get("TipoEvento") or "").upper()
    finally:
        cur.close()

    return usuarios_base, eventos_por_dia, ultimo_por_dia, macs_por_usuario


def _armar_dia(uid, fecha, eventos_por_dia, ultimo_por_dia, hoy):
    fecha_txt = fecha.isoformat()
    ev = eventos_por_dia.get((uid, fecha_txt)) or {}
    entrada = ev.get("primera_entrada") or ""
    salida = ev.get("ultima_salida") or ""
    eventos = int(ev.get("eventos") or 0)
    estado = "SIN_REGISTRO"
    salida_mostrar = salida
    if eventos:
        ultimo = ultimo_por_dia.get((uid, fecha_txt))
        if fecha == hoy and ultimo == "ENTRADA":
            estado = "EN_SITIO"
            salida_mostrar = ""
        else:
            estado = "CON_REGISTRO"
    return {
        "fecha": fecha_txt,
        "entrada": entrada,
        "salida": salida_mostrar,
        "primera_entrada": entrada,
        "ultima_salida": salida_mostrar,
        "eventos": eventos,
        "estado": estado,
    }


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
    lunes, domingo = _parse_semana(semana)
    hoy = date.today()

    conn = get_connection()
    try:
        usuarios_base, eventos_por_dia, ultimo_por_dia, macs_por_usuario = _consultar_rango(
            conn, lunes, domingo, id_usuario
        )
    finally:
        conn.close()

    usuarios = []
    for u in usuarios_base:
        uid = u["id_usuario"]
        dias = []
        dias_con_registro = 0
        for i in range(7):
            dia = _armar_dia(uid, lunes + timedelta(days=i), eventos_por_dia, ultimo_por_dia, hoy)
            if dia["eventos"]:
                dias_con_registro += 1
            dias.append(dia)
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


def _respuesta_pdf_semanal(data):
    from api.pdf_asistencia import build_asistencia_semanal_pdf
    pdf = build_asistencia_semanal_pdf(data)
    filename = f"asistencia_semanal_{data['semana']}_{data['semana_fin']}.pdf"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/api/asistencia/semanal/exportar")
def exportar_semanal(
    semana: Optional[str] = None,
    id_usuario: Optional[int] = None,
    formato: str = "json",
    current_user: dict = Depends(get_current_user),
):
    """Exporta el reporte semanal en JSON o PDF."""
    data = asistencia_semanal(semana=semana, id_usuario=id_usuario, current_user=current_user)
    if str(formato or "").lower() == "pdf":
        return _respuesta_pdf_semanal(data)
    return data


@router.get("/api/asistencia/semanal/pdf")
def exportar_semanal_pdf(
    semana: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
):
    """PDF semanal de todos los usuarios activos (misma semana visible en pantalla)."""
    data = asistencia_semanal(semana=semana, current_user=current_user)
    return _respuesta_pdf_semanal(data)


def _parse_mes(mes):
    hoy = date.today()
    if mes:
        try:
            inicio = datetime.strptime(mes, "%Y-%m").date().replace(day=1)
        except ValueError:
            raise HTTPException(status_code=400, detail="Formato de mes invalido (YYYY-MM)")
    else:
        inicio = hoy.replace(day=1)
    if inicio > hoy:
        raise HTTPException(status_code=400, detail="El mes seleccionado aun no comienza")
    ultimo_dia = calendar.monthrange(inicio.year, inicio.month)[1]
    fin_mes = date(inicio.year, inicio.month, ultimo_dia)
    return inicio, min(fin_mes, hoy)


def datos_asistencia_mensual(mes=None, id_usuario=None):
    """Datos de asistencia de un usuario para un mes calendario (hasta hoy si es el actual)."""
    if not id_usuario:
        raise HTTPException(status_code=400, detail="Selecciona un usuario")
    inicio, fin = _parse_mes(mes)
    hoy = date.today()

    conn = get_connection()
    try:
        usuarios_base, eventos_por_dia, ultimo_por_dia, macs_por_usuario = _consultar_rango(
            conn, inicio, fin, int(id_usuario)
        )
    finally:
        conn.close()

    if not usuarios_base:
        raise HTTPException(status_code=404, detail="Usuario no encontrado o inactivo")

    u = usuarios_base[0]
    uid = int(u["id_usuario"])
    dias = []
    for i in range((fin - inicio).days + 1):
        dias.append(_armar_dia(uid, inicio + timedelta(days=i), eventos_por_dia, ultimo_por_dia, hoy))
    macs = macs_por_usuario.get(uid, [])
    return {
        "mes": inicio.strftime("%Y-%m"),
        "mes_nombre": f"{MESES[inicio.month - 1].capitalize()} {inicio.year}",
        "desde": inicio.isoformat(),
        "hasta": fin.isoformat(),
        "hoy": hoy.isoformat(),
        "usuario": {
            "id_usuario": uid,
            "nombre": u["nombre"],
            "macs": macs,
            "mac": (macs or [""])[0],
        },
        "dias": dias,
        "dias_con_registro": sum(1 for d in dias if d["eventos"] > 0),
        "total_eventos": sum(d["eventos"] for d in dias),
    }


@router.get("/api/asistencia/mensual/pdf")
def exportar_mensual_pdf(
    mes: Optional[str] = None,
    id_usuario: Optional[int] = None,
    current_user: dict = Depends(get_current_user),
):
    """PDF mensual de asistencia de un usuario."""
    if not current_user.get("acceso_usuarios"):
        raise HTTPException(status_code=403, detail="No access")
    data = datos_asistencia_mensual(mes=mes, id_usuario=id_usuario)
    from api.pdf_asistencia import build_asistencia_mensual_pdf
    pdf = build_asistencia_mensual_pdf(data)
    filename = f"asistencia_mensual_{data['mes']}_u{data['usuario']['id_usuario']}.pdf"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
