"""api/routers/asistencia_semanal.py - Reporte semanal y mensual de asistencia por red."""
import calendar
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from typing import Optional
import sys, os
import unicodedata

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import Response
from fastapi.security import OAuth2PasswordBearer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from api.asistencia_horas import calcular_dia, minutos_desde_horas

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


def _norm_nombre(valor):
    texto = unicodedata.normalize("NFKC", str(valor or ""))
    return " ".join(texto.split()).casefold()


def _consultar_reportes_firmados(conn, inicio, fin):
    """Reportes firmados/no eliminados que se traslapan con el rango.

    Devuelve dicts con intervalos crudos, traslado en minutos, bandera de
    comida y los IDs de los participantes activos (principal + adicionales).
    """
    cur = conn.cursor(as_dict=True)
    try:
        cur.execute("SELECT Id, Nombre FROM HUB_Users WHERE Activo = 1 AND Nombre NOT IN ('Oscar Castillo', 'IT Support')")
        ids_por_nombre = {}
        usuarios_activos = set()
        for u in cur.fetchall() or []:
            uid = int(u["Id"])
            usuarios_activos.add(uid)
            ids_por_nombre[_norm_nombre(u.get("Nombre"))] = uid

        filtro = """
            WHERE ISNULL(r.Eliminado, 0) = 0
              AND r.Estatus = 'Firmado'
              AND r.FechaHoraInicio IS NOT NULL
              AND r.FechaHoraFin IS NOT NULL
              AND r.FechaHoraInicio < %s
              AND r.FechaHoraFin > %s
        """
        inicio_txt = datetime.combine(inicio, time.min).strftime("%Y-%m-%d %H:%M:%S")
        fin_ex_txt = datetime.combine(fin + timedelta(days=1), time.min).strftime("%Y-%m-%d %H:%M:%S")
        params = (fin_ex_txt, inicio_txt)

        cur.execute(
            "SELECT r.IdReporte, r.Fecha, r.Tecnico, r.FechaHoraInicio, r.FechaHoraFin, "
            "r.TiempoTraslado, r.TiempoComida FROM ReportesServicio r " + filtro,
            params,
        )
        filas = cur.fetchall() or []

        adicionales = defaultdict(set)
        cur.execute(
            "SELECT t.IdReporte, t.IdUsuario FROM ReportesServicioTecnicos t "
            "JOIN ReportesServicio r ON r.IdReporte = t.IdReporte " + filtro,
            params,
        )
        for r in cur.fetchall() or []:
            uid = int(r["IdUsuario"])
            if uid in usuarios_activos:
                adicionales[int(r["IdReporte"])].add(uid)

        reportes = []
        for r in filas:
            inicio_r = r.get("FechaHoraInicio")
            fin_r = r.get("FechaHoraFin")
            if not isinstance(inicio_r, datetime) or not isinstance(fin_r, datetime):
                continue
            if fin_r <= inicio_r:
                continue
            participantes = set(adicionales.get(int(r["IdReporte"]), set()))
            uid_principal = ids_por_nombre.get(_norm_nombre(r.get("Tecnico")))
            if uid_principal:
                participantes.add(uid_principal)
            if not participantes:
                continue
            fecha_reporte = r.get("Fecha") or inicio_r.date()
            if isinstance(fecha_reporte, datetime):
                fecha_reporte = fecha_reporte.date()
            reportes.append({
                "id_reporte": int(r["IdReporte"]),
                "fecha": fecha_reporte,
                "inicio": inicio_r,
                "fin": fin_r,
                "traslado_min": minutos_desde_horas(r.get("TiempoTraslado")),
                "comida": bool(r.get("TiempoComida")),
                "participantes": participantes,
            })
        return reportes
    finally:
        cur.close()


def _cargar_horarios_comida(conn):
    """Comida programada por usuario/día según HUB_AsistenciaHorarioDias."""
    cur = conn.cursor(as_dict=True)
    try:
        cur.execute("""
            SELECT uh.IdUsuario, uh.VigenteDesde, hd.DiaSemana, hd.ComidaMin, hd.Descanso
            FROM HUB_AsistenciaUsuarioHorario uh
            JOIN HUB_AsistenciaHorarioDias hd ON hd.IdHorario = uh.IdHorario
        """)
        horarios = {}
        for r in cur.fetchall() or []:
            uid = int(r["IdUsuario"])
            vigente = r.get("VigenteDesde")
            if isinstance(vigente, datetime):
                vigente = vigente.date()
            item = horarios.setdefault(uid, {"vigente": vigente, "dias": {}})
            item["dias"][int(r["DiaSemana"])] = {
                "comida_min": int(r.get("ComidaMin") or 0),
                "descanso": bool(r.get("Descanso")),
            }
        return horarios
    finally:
        cur.close()


def _comida_programada(horarios, uid, fecha):
    """Minutos de comida del horario vigente; respaldo L-V 60 si no hay horario."""
    info = horarios.get(int(uid))
    if info and info.get("vigente") and fecha >= info["vigente"]:
        dia = info["dias"].get(fecha.isoweekday())
        if not dia or dia["descanso"]:
            return 0
        return int(dia["comida_min"] or 0)
    # Antes de que existiera el catálogo de horarios, el estándar era 1 h L-V.
    return 60 if fecha.isoweekday() <= 5 else 0


def _calcular_detalle_horas(conn, inicio, fin, usuarios_base, eventos_por_dia):
    """Calcula minutos por usuario/día uniendo red + reportes firmados."""
    usuarios_ids = {int(u["id_usuario"]) for u in usuarios_base}
    reportes = _consultar_reportes_firmados(conn, inicio, fin)
    horarios = _cargar_horarios_comida(conn)

    bloques = defaultdict(list)
    traslado = defaultdict(float)
    comida_reporte = defaultdict(bool)
    reporte_presente = defaultdict(bool)
    for rep in reportes:
        for uid in rep["participantes"]:
            if uid not in usuarios_ids:
                continue
            inicio_r = rep["inicio"]
            fin_r = rep["fin"]
            dia = inicio_r.date()
            while dia <= fin_r.date():
                dia_inicio = datetime.combine(dia, time.min)
                dia_fin = dia_inicio + timedelta(days=1)
                a = max(inicio_r, dia_inicio)
                b = min(fin_r, dia_fin)
                if b > a and inicio <= dia <= fin:
                    clave = (uid, dia.isoformat())
                    bloques[clave].append((a, b))
                    reporte_presente[clave] = True
                dia += timedelta(days=1)
            fecha_rep = rep["fecha"]
            if inicio <= fecha_rep <= fin:
                clave = (uid, fecha_rep.isoformat())
                traslado[clave] += rep["traslado_min"]
                reporte_presente[clave] = True
                if rep["comida"]:
                    comida_reporte[clave] = True

    hoy = date.today()
    ahora = datetime.now()
    detalle = {}
    for u in usuarios_base:
        uid = int(u["id_usuario"])
        dia = inicio
        while dia <= fin:
            fecha_txt = dia.isoformat()
            ev = eventos_por_dia.get((uid, fecha_txt)) or {}
            red_inicio = ev.get("entrada_dt")
            red_fin = ev.get("salida_dt")
            if red_inicio and not red_fin and dia == hoy:
                red_fin = ahora
            clave = (uid, fecha_txt)
            resultado_dia = calcular_dia(
                dia,
                red_inicio=red_inicio,
                red_fin=red_fin,
                bloques_reporte=bloques.get(clave, []),
                traslado_min=traslado.get(clave, 0.0),
                comida_reporte=comida_reporte.get(clave, False),
                comida_horario_min=_comida_programada(horarios, uid, dia),
                ahora=ahora,
            )
            resultado_dia["tiene_reporte"] = bool(reporte_presente.get(clave, False))
            detalle[clave] = resultado_dia
            dia += timedelta(days=1)
    return detalle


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
            "FROM HUB_Users WHERE Activo = 1 AND Nombre NOT IN ('Oscar Castillo', 'IT Support')"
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
                "entrada_dt": f.get("primera_entrada"),
                "salida_dt": f.get("ultima_salida"),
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
        detalle_horas = _calcular_detalle_horas(
            conn, lunes, domingo, usuarios_base, eventos_por_dia
        )
    finally:
        conn.close()

    usuarios = []
    for u in usuarios_base:
        uid = u["id_usuario"]
        dias = []
        dias_con_registro = 0
        minutos_totales = 0
        for i in range(7):
            fecha_dia = lunes + timedelta(days=i)
            dia = _armar_dia(uid, fecha_dia, eventos_por_dia, ultimo_por_dia, hoy)
            detalle_dia = detalle_horas.get((uid, fecha_dia.isoformat())) or {}
            minutos_dia = int(detalle_dia.get("minutos") or 0)
            dia["horas"] = round(minutos_dia / 60.0, 2)
            dia["tiene_reporte"] = bool(detalle_dia.get("tiene_reporte"))
            minutos_totales += minutos_dia
            if dia["eventos"] or minutos_dia > 0:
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
            "horas_totales": round(minutos_totales / 60.0, 2),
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
        "horas_totales": round(sum(u["horas_totales"] for u in usuarios), 2),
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
        detalle_horas = _calcular_detalle_horas(
            conn, inicio, fin, usuarios_base, eventos_por_dia
        )
    finally:
        conn.close()

    if not usuarios_base:
        raise HTTPException(status_code=404, detail="Usuario no encontrado o inactivo")

    u = usuarios_base[0]
    uid = int(u["id_usuario"])
    dias = []
    minutos_totales = 0
    for i in range((fin - inicio).days + 1):
        fecha_dia = inicio + timedelta(days=i)
        dia = _armar_dia(uid, fecha_dia, eventos_por_dia, ultimo_por_dia, hoy)
        detalle_dia = detalle_horas.get((uid, fecha_dia.isoformat())) or {}
        minutos_dia = int(detalle_dia.get("minutos") or 0)
        dia["horas"] = round(minutos_dia / 60.0, 2)
        dia["tiene_reporte"] = bool(detalle_dia.get("tiene_reporte"))
        minutos_totales += minutos_dia
        dias.append(dia)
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
        "dias_con_registro": sum(
            1 for d in dias if d["eventos"] > 0 or float(d.get("horas") or 0) > 0
        ),
        "horas_totales": round(minutos_totales / 60.0, 2),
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
