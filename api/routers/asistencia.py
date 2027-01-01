"""api/routers/asistencia.py — endpoint de asistencia (Fase 4)."""
from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.responses import Response
from typing import Optional, List
from datetime import date, datetime, timedelta
import io
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from tz_mx import now_mx

def _latido_scan(conn):
    """Último ciclo del escáner de red y minutos desde entonces.

    El escáner del HOST escribe en HUB_NetworkScanResults (no en
    HUB_NetworkScanRuns, que quedó congelada en octubre). Se toma el MAX de
    FechaScan de esa tabla como el último ciclo real.
    """
    try:
        cur = conn.cursor(as_dict=True)
        cur.execute("SELECT MAX(FechaScan) AS ultimo FROM HUB_NetworkScanResults WHERE Procesado = 1")
        row = cur.fetchone()
        cur.close()
        if row and row.get("ultimo"):
            ciclo = row["ultimo"]
            minutos = int((__import__("datetime").datetime.now() - ciclo).total_seconds() / 60)
            return ciclo, minutos
    except Exception:
        pass
    return None, None


AJUSTE_ENTRADA_MIN = 4

VENTANA_SIN_ESCANER_MIN = 15

MARCHA_SIMULTANEA_MIN = 3

router = APIRouter()

def get_connection():
    from api import main as _m
    return _m.get_connection()

from fastapi.security import OAuth2PasswordBearer
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/token")

def get_current_user(token: str = Depends(oauth2_scheme)):
    from api import main as _m
    return _m.get_current_user(token)

def __getattr__(name):
    from api import main as _m
    return getattr(_m, name)

@router.get("/api/asistencia")
def get_asistencia(current_user: dict = Depends(get_current_user)):
    """Asistencia de hoy: quién llegó, quién sigue aquí y quién ya se fue.

    Devuelve {personas: [...], total, dentro, salieron, actualizado}. Cada
    persona trae los horarios como texto "YYYY-MM-DD HH:MM" (el formato que ya
    usa el kiosco, para que el front los formatee igual con hhmm()).

    `tiene_foto` viene aparte (no el binario): el front pide la foto sólo de
    quienes la tienen, por /api/users/{id}/foto, como en la lista de usuarios.
    """
    if not current_user.get("acceso_usuarios"):
        raise HTTPException(status_code=403, detail="No access")
    # UNA sola conexión para todo el endpoint. Antes cada bloque abría la suya
    # (la principal, la de fotos, la de frescura y la de la marcha): cuatro
    # conexiones al SQL Server en una sola llamada, que en la oficina se
    #-notaban como lentitud. Con una conexión el endpoint no depende de
    # cuántos clientes estén pegados a la pantalla al mismo tiempo.
    try:
        conn = get_connection()
        cursor = conn.cursor(as_dict=True)
        # Un solo SELECT. `en_sitio` se resuelve con OUTER APPLY (el último evento
        # de hoy de cada quien) en vez del bucle de una consulta por persona que
        # usa el kiosco: mismo resultado, una sola ida a la base.
        # EV_FECHA: el instante del ESCANEO que prueba el evento, con respaldo
        # en la hora de proceso para los registros anteriores a esa columna.
        #
        # OJO, esto no es cosmético. El scanner guarda DOS fechas y su propio
        # docstring dice que la asistencia debe usar `FechaDeteccion` (la otra es
        # "cuándo lo procesó el worker"). Cuando el worker se quedó atascado 6 h
        # y drenó de golpe 1 195 escaneos pendientes, las dos columnas se
        # separaron y el listado mostraba la hora del drenaje: Rosa llegaba
        # 09:22 cuando llegó 08:35, y el ajuste de minutos se aplicaba sobre el
        # número equivocado. Con FechaDeteccion el ajuste cae sobre la real.
        EV = "COALESCE(p.FechaDeteccion, p.FechaHora)"
        EV2 = "COALESCE(p2.FechaDeteccion, p2.FechaHora)"

        cursor.execute(f"""
            SELECT
                u.Id AS id_usuario,
                ISNULL(u.Nombre, '(sin usuario)') AS nombre,
                -- Primera ENTRADA del día YA AJUSTADA, con tope al inicio del día
                -- para que a las 00:02 no salga "23:58 de ayer".
                CASE WHEN MIN(CASE WHEN p.TipoEvento = 'ENTRADA' THEN {EV} END)
                         IS NULL THEN NULL
                     ELSE CASE WHEN DATEADD(MINUTE, -%d, MIN(CASE WHEN p.TipoEvento = 'ENTRADA' THEN {EV} END))
                                    < CAST(CAST(GETDATE() AS date) AS datetime)
                               THEN CAST(CAST(GETDATE() AS date) AS datetime)
                               ELSE DATEADD(MINUTE, -%d, MIN(CASE WHEN p.TipoEvento = 'ENTRADA' THEN {EV} END))
                          END
                END AS entrada,
                MIN(CASE WHEN p.TipoEvento = 'ENTRADA' THEN {EV} END) AS entrada_cruda,
                MAX(CASE WHEN p.TipoEvento = 'ENTRADA' THEN {EV} END) AS ultima_entrada,
                MAX(CASE WHEN p.TipoEvento = 'SALIDA'  THEN {EV} END) AS salida,
                COUNT(p.Id) AS eventos,
                CASE WHEN ult.ultimo_tipo = 'ENTRADA' THEN 1 ELSE 0 END AS en_sitio
            FROM HUB_Users u
            LEFT JOIN HUB_NetworkDevices d
              ON d.IdUsuario = u.Id AND d.Activo = 1
            LEFT JOIN HUB_NetworkPresence p
              ON p.IdDispositivo = d.Id
             AND {EV} >= CAST(CAST(GETDATE() AS date) AS datetime)
             AND {EV} < DATEADD(day, 1, CAST(CAST(GETDATE() AS date) AS datetime))
            OUTER APPLY (
                SELECT TOP 1 p2.TipoEvento AS ultimo_tipo
                FROM HUB_NetworkPresence p2
                JOIN HUB_NetworkDevices d2 ON d2.Id = p2.IdDispositivo
                WHERE d2.IdUsuario = u.Id AND d2.Activo = 1
                  AND {EV2} >= CAST(CAST(GETDATE() AS date) AS datetime)
                  AND {EV2} < DATEADD(day, 1, CAST(CAST(GETDATE() AS date) AS datetime))
                ORDER BY p2.Id DESC
            ) ult
            WHERE u.Activo = 1 AND u.Nombre NOT IN ('Oscar Castillo', 'IT Support')
            GROUP BY u.Id, u.Nombre, ult.ultimo_tipo
            ORDER BY u.Nombre
        """, (AJUSTE_ENTRADA_MIN, AJUSTE_ENTRADA_MIN))
        filas = cursor.fetchall()

        # Un SELECT aparte para saber quiénes tienen foto (no se traen binarios).
        # Es la misma lista que devuelve usuarios_foto.listar_fotos(), pero por
        # la misma conexión: ese helper abre (y cierra) la suya.
        cursor_foto = conn.cursor()
        cursor_foto.execute("SELECT IdUsuario FROM HUB_UsuariosFotos")
        con_foto = {int(r[0]) for r in cursor_foto.fetchall()}

        cursor_mac = conn.cursor(as_dict=True)
        cursor_mac.execute("""
            SELECT IdUsuario, MACAddress
            FROM HUB_NetworkDevices
            WHERE IdUsuario IS NOT NULL
              AND Activo = 1
              AND LTRIM(RTRIM(ISNULL(MACAddress, ''))) <> ''
            ORDER BY Id DESC
        """)
        macs_por_usuario = {}
        for r in cursor_mac.fetchall() or []:
            uid = int(r["IdUsuario"])
            mac = str(r.get("MACAddress") or "").strip()
            if mac and mac not in macs_por_usuario.setdefault(uid, []):
                macs_por_usuario[uid].append(mac)
        cursor_mac.close()

        def _txt(fecha):
            return fecha.strftime("%Y-%m-%d %H:%M") if fecha else ""

        personas = []
        for f in filas:
            uid = int(f["id_usuario"])
            eventos = int(f.get("eventos") or 0)
            sin_registro = eventos == 0
            macs = macs_por_usuario.get(uid, [])
            entrada_cruda = f.get("entrada_cruda")
            ultima_entrada = f.get("ultima_entrada")
            ultima_salida = f.get("salida")
            # OJO: las comparaciones van ANTES de convertir a texto. Al revés
            # revienta con "'>' not supported between datetime and str".
            en_sitio = bool(f.get("en_sitio")) and not sin_registro

            # Si sigue dentro, la hora de SALIDA es la de una visita anterior y no la
            # de hoy: mostrarla junto a "en la oficina" se contradice ("se fue 17:36"
            # y está aquí a las 18:10, porque salió y volvió). Se vacía y, si entró
            # otra vez, se anota el reingreso.
            reingreso = ""
            if en_sitio:
                if ultima_entrada and ultima_salida and ultima_entrada > entrada_cruda:
                    reingreso = _txt(ultima_entrada)
                salida_txt = ""
            else:
                salida_txt = _txt(ultima_salida) if not sin_registro else ""

            # Caso límite: si al restar los 4 minutos la entrada queda DESPUÉS de la
            # salida se vería "llegó 08:05 / se fue 08:02", que es imposible y hace
            # dudar de toda la pantalla. Se queda la hora cruda (sin ajustar).
            entrada_mostrar = f.get("entrada")
            if not sin_registro and not en_sitio and ultima_salida and entrada_mostrar and entrada_mostrar > ultima_salida:
                entrada_mostrar = entrada_cruda

            personas.append({
                "id_usuario": uid,
                "nombre": f.get("nombre") or "(sin usuario)",
                "entrada": "" if sin_registro else _txt(entrada_mostrar),
                "salida": salida_txt,
                "reingreso": reingreso,
                "eventos": eventos,
                "en_sitio": en_sitio,
                "sin_registro": sin_registro,
                "sin_dispositivo": len(macs) == 0,
                "tiene_foto": uid in con_foto,
                "macs": macs,
                "mac": (macs or [""])[0],
            })

        # Primero quien está en sitio, luego quien ya salió, después quien no
        # tuvo registro hoy y al final quien no tiene dispositivo asignado.
        def _orden(p):
            if p["en_sitio"]:
                grupo = 0
            elif not p["sin_registro"]:
                grupo = 1
            elif p["sin_dispositivo"]:
                grupo = 3
            else:
                grupo = 2
            return (grupo, str(p.get("nombre") or "").casefold())

        personas.sort(key=_orden)
        registrados = sum(1 for p in personas if not p["sin_registro"])
        dentro = sum(1 for p in personas if p["en_sitio"])

        # ── Qué tan frescos son los datos ─────────────────────────────────────
        # `en_sitio` se decide con el último evento de cada quien, así que sólo
        # es confiable si el escáner sigue escaneando: si se cayó, el "último
        # evento" de todos es viejo y la pantalla estaría afirmando que siguen
        # ahí con información de hace horas.
        #
        # OJO con qué se mide: el escáner escribe UN CICLO cada minuto, pero los
        # movimientos sólo existen cuando alguien entra o sale. Por eso el
        # estado se decide con el ciclo (el latido del escáner) y el último
        # movimiento se devuelve sólo como dato.
        ciclo_scan, minutos_scan = _latido_scan(conn)

        cursor2 = conn.cursor(as_dict=True)
        cursor2.execute("""
            SELECT GETDATE() AS ahora,
                   MAX(FechaHora) AS ultimo,
                   DATEDIFF(MINUTE, MAX(FechaHora), GETDATE()) AS minutos,
                   CASE WHEN MAX(FechaHora) > GETDATE() THEN 1 ELSE 0 END AS hay_futuro
            FROM HUB_NetworkPresence
            WHERE FechaHora >= CAST(CAST(GETDATE() AS date) AS datetime)
        """)
        fila = cursor2.fetchone() or {}
        ahora_servidor = fila.get("ahora") or now_mx()
        ultimo_evento = fila.get("ultimo")
        minutos_movimiento = int(fila.get("minutos") or 0)
        hay_futuro = bool(fila.get("hay_futuro"))
        cursor2.close()

        if minutos_scan is None:
            # No hay ni un ciclo registrado: el escáner no está corriendo (o
            # nunca corrió). No se puede afirmar quién está aquí.
            estado = "congelado"
        elif minutos_scan < 0 or hay_futuro:
            # El escáner (o algún movimiento) trae fecha que todavía no llega:
            # los relojes no coinciden. Tampoco se puede afirmar nada.
            estado = "futuro"
        elif minutos_scan > VENTANA_SIN_ESCANER_MIN:
            estado = "congelado"
        elif ultimo_evento is None:
            # El escáner vive y hoy nadie ha entrado ni salido todavía.
            estado = "sin_datos"
        else:
            estado = "ok"

        # ¿El evento más reciente fue una marcha simultánea? Si sí, el estado de
        # "en sitio" que se acaba de calcular viene de esa marcha y no de la
        # realidad de la oficina (ver MARCHA_SIMULTANEA_MIN). Se marca y la vista
        # deja de pintar el estado, igual que con los datos congelados.
        marcha = None
        if estado == "ok":
            cursor3 = conn.cursor(as_dict=True)
            cursor3.execute("""
                SELECT MIN(p.FechaHora) AS desde, MAX(p.FechaHora) AS hasta,
                       p.TipoEvento, COUNT(DISTINCT d.IdUsuario) AS personas
                FROM HUB_NetworkPresence p
                JOIN HUB_NetworkDevices d ON d.Id = p.IdDispositivo
                WHERE p.FechaHora >= DATEADD(minute, -%d, GETDATE())
                GROUP BY p.TipoEvento,
                         DATEPART(hour, p.FechaHora), DATEPART(minute, p.FechaHora)
                HAVING COUNT(DISTINCT d.IdUsuario) >= %d
                ORDER BY MAX(p.FechaHora) DESC
            """, (VENTANA_SIN_ESCANER_MIN, MARCHA_SIMULTANEA_MIN))
            fila = cursor3.fetchone()
            cursor3.close()
            if fila:
                estado = "inestable"
                marcha = {
                    "tipo": fila["TipoEvento"],
                    "personas": int(fila["personas"]),
                    "desde": fila["desde"].strftime("%H:%M:%S") if fila["desde"] else "",
                    "hasta": fila["hasta"].strftime("%H:%M:%S") if fila["hasta"] else "",
                }

        return {
            "personas": personas,
            "total": registrados,
            "total_usuarios": len(personas),
            "dentro": dentro,
            "salieron": registrados - dentro,
            "sin_registro": len(personas) - registrados,
            # Hora del servidor SQL, no la del contenedor (van horas de
            # diferencia y en pantalla se leía "Actualizado 15:12" a las 09:12
            # de la mañana).
            "actualizado": ahora_servidor.strftime("%Y-%m-%d %H:%M:%S"),
            # Latido del escáner: lo que dice si los datos son frescos.
            "ciclo_scan": ciclo_scan.strftime("%Y-%m-%d %H:%M:%S") if ciclo_scan else "",
            "minutos_sin_scan": minutos_scan,
            # Último movimiento de gente: informative, NO decide si se confía.
            "ultimo_evento": ultimo_evento.strftime("%Y-%m-%d %H:%M") if ultimo_evento else "",
            "minutos_sin_movimiento": minutos_movimiento,
            "estado": estado,
            "marcha": marcha,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
    finally:
        # La conexión se cierra aquí, ya con el último SELECT hecho: todas las
        # consultas de arriba (personas, fotos, frescura y marcha) salen de ella.
        if conn is not None:
            conn.close()


# --- Asistencia calculada (HUB_AsistenciaDiaria + MAC del dispositivo) ---------

_ESTADOS_CALC = {
    "CALCULADA": ("Normal", "ok"),
    "TARDE": ("Tarde", "warn"),
    "SALIDA_TEMPRANA": ("Salida temprana", "warn"),
    "INDETERMINADO": ("Indeterminado", "info"),
    "AUSENTE": ("Ausente", "bad"),
    "SIN_DATOS": ("Sin datos", ""),
    "NO_APLICA": ("No aplica", ""),
}


def _fmt_tiempo(valor):
    if valor is None:
        return ""
    if hasattr(valor, "strftime"):
        return valor.strftime("%H:%M")
    texto = str(valor).strip()
    return texto[:5] if texto else ""


def _fmt_ventana_calc(piso, techo, real=None):
    if piso or techo:
        return f"{_fmt_tiempo(piso) or '—'}–{_fmt_tiempo(techo) or '—'}"
    return _fmt_tiempo(real) or "—"


def _fecha_calc(valor):
    if hasattr(valor, "strftime"):
        return valor.strftime("%Y-%m-%d")
    return str(valor or "")[:10]


def _datos_asistencia_calculada(conn, desde, hasta, id_usuario=None):
    cur = conn.cursor(as_dict=True)
    try:
        sql = """
            SELECT ad.IdUsuario, u.Nombre, ad.Fecha,
                   ad.HoraEntradaEsperada, ad.HoraSalidaEsperada,
                   ad.HoraEntradaReal, ad.HoraSalidaReal,
                   ad.EntradaPiso, ad.EntradaTecho,
                   ad.SalidaPiso, ad.SalidaTecho,
                   ad.MinutosTarde, ad.MinutosAntes,
                   ad.Estado, ad.Observaciones, ad.EscaneosDia,
                   ad.GapMaximoMin, t.Nombre AS TurnoNombre
            FROM HUB_AsistenciaDiaria ad
            JOIN HUB_Users u ON u.Id = ad.IdUsuario
            LEFT JOIN HUB_Turnos t ON t.Id = ad.IdTurno
            WHERE ad.Fecha >= %s AND ad.Fecha <= %s
        """
        params = [desde, hasta]
        if id_usuario:
            sql += " AND ad.IdUsuario = %s"
            params.append(int(id_usuario))
        sql += " ORDER BY u.Nombre, ad.Fecha"
        cur.execute(sql, tuple(params))
        filas = cur.fetchall() or []

        cur.execute("""
            SELECT IdUsuario, MACAddress
            FROM HUB_NetworkDevices
            WHERE IdUsuario IS NOT NULL
              AND LTRIM(RTRIM(ISNULL(MACAddress, ''))) <> ''
            ORDER BY Activo DESC, Id DESC
        """)
        macs_por_usuario = {}
        for r in cur.fetchall() or []:
            uid = int(r["IdUsuario"])
            mac = str(r.get("MACAddress") or "").strip()
            if mac and mac not in macs_por_usuario.setdefault(uid, []):
                macs_por_usuario[uid].append(mac)
    finally:
        cur.close()

    por_usuario = {}
    orden = []
    for f in filas:
        uid = int(f["IdUsuario"])
        if uid not in por_usuario:
            por_usuario[uid] = {
                "id_usuario": uid,
                "usuario": f.get("Nombre") or f"Usuario {uid}",
                "macs": macs_por_usuario.get(uid, []),
                "dias": [],
            }
            orden.append(uid)
        codigo = (f.get("Estado") or "CALCULADA").upper()
        etiqueta, tono = _ESTADOS_CALC.get(
            codigo, (str(f.get("Estado") or "Normal"), ""))
        por_usuario[uid]["dias"].append({
            "fecha": _fecha_calc(f.get("Fecha")),
            "entrada": _fmt_ventana_calc(f.get("EntradaPiso"),
                                          f.get("EntradaTecho"),
                                          f.get("HoraEntradaReal")),
            "salida": _fmt_ventana_calc(f.get("SalidaPiso"),
                                         f.get("SalidaTecho"),
                                         f.get("HoraSalidaReal")),
            "entrada_esperada": _fmt_tiempo(f.get("HoraEntradaEsperada")),
            "salida_esperada": _fmt_tiempo(f.get("HoraSalidaEsperada")),
            "estado": etiqueta,
            "estado_codigo": codigo,
            "tone": tono,
            "turno": f.get("TurnoNombre") or "",
            "minutos_tarde": f.get("MinutosTarde") or 0,
            "minutos_antes": f.get("MinutosAntes") or 0,
            "escaneos": f.get("EscaneosDia"),
            "gap_max": f.get("GapMaximoMin"),
            "observaciones": f.get("Observaciones") or "",
        })
    return [por_usuario[uid] for uid in orden]


def _rango_calc(desde, hasta):
    def _parse(valor):
        if not valor:
            return None
        try:
            return datetime.strptime(str(valor)[:10], "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Fecha inválida (YYYY-MM-DD)")

    hoy = date.today()
    ini = _parse(desde) or (hoy - timedelta(days=7))
    fin = _parse(hasta) or hoy
    if ini > fin:
        ini, fin = fin, ini
    return ini, fin


@router.get("/api/asistencia/calculada")
def asistencia_calculada(
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    id_usuario: Optional[int] = None,
    current_user: dict = Depends(get_current_user),
):
    """Registros del cálculo automático de asistencia (HUB_AsistenciaDiaria)
    con las MAC de los teléfonos/dispositivos de cada usuario."""
    if not current_user.get("acceso_usuarios"):
        raise HTTPException(status_code=403, detail="No access")
    ini, fin = _rango_calc(desde, hasta)
    conn = get_connection()
    try:
        usuarios = _datos_asistencia_calculada(conn, ini, fin, id_usuario)
        return {
            "desde": ini.strftime("%Y-%m-%d"),
            "hasta": fin.strftime("%Y-%m-%d"),
            "usuarios": usuarios,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
    finally:
        if conn is not None:
            conn.close()


@router.get("/api/asistencia/calculada/reporte")
def reporte_asistencia_calculada(
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    id_usuario: Optional[int] = None,
    current_user: dict = Depends(get_current_user),
):
    """PDF de los registros calculados, con MAC por usuario."""
    if not current_user.get("acceso_usuarios"):
        raise HTTPException(status_code=403, detail="No access")
    ini, fin = _rango_calc(desde, hasta)
    conn = get_connection()
    try:
        usuarios = _datos_asistencia_calculada(conn, ini, fin, id_usuario)
        if not usuarios:
            raise HTTPException(status_code=404, detail="Sin asistencias en ese periodo")
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

        buf = io.BytesIO()
        titulo = "Reporte de asistencia (cálculo por red)"
        if id_usuario:
            titulo += f" · {usuarios[0]['usuario']}"
        doc = SimpleDocTemplate(
            buf, pagesize=letter, title=titulo,
            leftMargin=16 * mm, rightMargin=16 * mm,
            topMargin=14 * mm, bottomMargin=14 * mm,
        )
        estilos = getSampleStyleSheet()
        historia = [
            Paragraph(titulo, estilos["Title"]),
            Paragraph(f"Del {ini.strftime('%Y-%m-%d')} al {fin.strftime('%Y-%m-%d')}", estilos["Normal"]),
            Spacer(1, 5 * mm),
        ]
        for u in usuarios:
            macs = ", ".join(u.get("macs") or []) or "Sin MAC registrada"
            historia.append(Paragraph(u["usuario"], estilos["Heading2"]))
            historia.append(Paragraph(f"MAC: {macs}", estilos["Normal"]))
            filas = [["Fecha", "Entrada", "Salida", "Estado"]]
            for d in u["dias"]:
                filas.append([d["fecha"], d["entrada"], d["salida"], d["estado"]])
            tabla = Table(filas, colWidths=[27 * mm, 43 * mm, 43 * mm, 35 * mm])
            tabla.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ]))
            historia += [tabla, Spacer(1, 5 * mm)]
        doc.build(historia)
        nombre = "asistencia" + (f"_u{id_usuario}" if id_usuario else "_general")
        return Response(
            content=buf.getvalue(),
            media_type="application/pdf",
            headers={"Content-Disposition":
                     f'attachment; filename="{nombre}_{ini.isoformat()}_{fin.isoformat()}.pdf"'},
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generando PDF: {str(e)}")
    finally:
        if conn is not None:
            conn.close()


# --- Inventory endpoints ---

