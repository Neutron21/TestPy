import base64
from datetime import date, datetime
import os
from types import SimpleNamespace
from typing import List
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Body, Request
from app.models import BodyMail, Brokers, Correos, Cotizacion, Financieras, ReqMail, Sedes, Usuarios, Productos, ReqMailComentarioDir
from sqlmodel import and_, extract, or_, select, text
from app.db import SessionDep
from app.routers.financieras import getFinancierasUtms
from app.auth.security import crear_token
from app.routers.tareas import validar_cron_token
from utils.email import enviar_correo, enviar_correo_con_expediente_zip, enviar_correo_informativo, enviar_correo_simple, notificacion_if, enviar_correo_dispersion, send_mail_comment
from app.utils.logger_config import logger
from jinja2 import Environment, FileSystemLoader
from app.models import Productos



router = APIRouter(tags=["SendMails"])

ruta_base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ruta_templates = os.path.join(ruta_base, "templates")
env = Environment(loader=FileSystemLoader(ruta_templates))
FINANCIERAS_ESPECIALES = {7, 14}



def obtener_jefes(user_id: int, session) -> List[Usuarios]:
    query = text("""
        WITH RECURSIVE superiors AS (
            SELECT id, email, id_superior FROM usuarios WHERE id = :user_id
            UNION ALL
            SELECT u.id, u.email, u.id_superior
            FROM usuarios u
            INNER JOIN superiors s ON s.id_superior = u.id
        )
        SELECT email FROM superiors WHERE id != :user_id
    """)
    result = session.exec(query.params(user_id=user_id)).all()
    return [row[0] for row in result]

def obtener_mails_ifs(cotizacion: Cotizacion, session) -> List[str]:

    query_producto = select(Productos).where(Productos.id == cotizacion.producto)
    producto = session.exec(query_producto).first()

    if cotizacion.id_financiera in FINANCIERAS_ESPECIALES:
            query_correos = select(Correos.correo).where(
                (Correos.id_financiera == cotizacion.id_financiera) &
                (Correos.v_mail == 1) &
                (Correos.categoria_id == producto.id_categoria)
            )
    else:
            query_correos = select(Correos.correo).where(
                (Correos.id_financiera == cotizacion.id_financiera) & (Correos.v_mail == 1)
            )
    correosIF = session.exec(query_correos).all()
    return correosIF

@router.post("/enviar-correo")
async def enviar_mail(request: ReqMail, session: SessionDep, background_tasks: BackgroundTasks):
    try:
        query_cotizacion = select(Cotizacion).where(Cotizacion.id_cotizacion == request.numCotizacion)
        cotizacion = session.exec(query_cotizacion).first()
        if not cotizacion:
            raise HTTPException(status_code=404, detail="Cotización no encontrada")

        query_producto = select(Productos).where(Productos.id == cotizacion.producto)
        producto = session.exec(query_producto).first()

        query_broker = select(Brokers.nombre).where(Brokers.id == cotizacion.broker)
        query_sede = select(Sedes.nombre).where(Sedes.id == cotizacion.sede)
        query_fin = select(Financieras).where(Financieras.id == cotizacion.id_financiera)
        query_usuario = select(Usuarios).where(Usuarios.email == cotizacion.id_usuario)
        correos_superiores = obtener_jefes(cotizacion.id_user, session)
        usuario = session.exec(query_usuario).first()

        correosIF = obtener_mails_ifs(cotizacion, session)
        broker = session.exec(query_broker).first()
        sede = session.exec(query_sede).first()
        financiera = session.exec(query_fin).first()

        cotizacionBytes = str(cotizacion.id_cotizacion).encode('utf-8')
        base64_bytes = base64.b64encode(cotizacionBytes)
        bodyMail = BodyMail(
            OpCliente=cotizacion.OpCliente,
            brokerName=broker,
            cliente=cotizacion.nombre,
            emailUser=cotizacion.id_usuario,
            ifName=financiera.nombre,
            isNew=request.isNew,
            listaMails=correosIF,
            monto=f"{cotizacion.monto:,.0f}",
            numCotizacion=cotizacion.id_cotizacion,
            productoName=producto.nombre,
            rfc=cotizacion.rfc.upper(),
            sedeName=sede,
            userName=usuario.nombre,
            cotizacionB64=base64_bytes.decode('utf-8'),
            ingresos=f"{cotizacion.ingresos:,.0f}",
            tipoPersona=cotizacion.tipo_persona.capitalize(),
            antiguedadEmpresa=cotizacion.antiguedad_empresa,
            edad=cotizacion.edad,
            plazo=cotizacion.plazo,
            celular=usuario.celular,
            destinoCredito=cotizacion.destinoCredito
        )

        correosKonfio = []
        if request.isNew and cotizacion.id_financiera == 1:
            correosKonfio = ["maria.mendoza@konfio.mx", "luis.ramirez@konfio.mx"]

        correos = list(set(correosIF + correosKonfio + correos_superiores + ["ara.castro@konnect.mx", "gerencia.operativa@konnect.mx"]))
        correos_enviados = sorted({correo.strip() for correo in correos if correo and correo.strip()})

        template_name = "cotizacion.html" if request.isNew else "updateFiles.html"
        withLink = financiera.tipo == 'M' and (cotizacion.id_financiera != 39)

        template = env.get_template(template_name)
        html_content = template.render(**vars(bodyMail), isLink=withLink)

        if cotizacion.id_financiera == 39 or cotizacion.id_financiera == 14:
            background_tasks.add_task(enviar_correo_con_expediente_zip, cotizacion, html_content, correos, bodyMail.cotizacionB64)
        else:
            background_tasks.add_task(enviar_correo, bodyMail, html_content, correos)

        return {
            "mensaje": "Solicitud recibida, el correo se está enviando en segundo plano.",
            "destinatarios": correos_enviados
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Request :( {request}")
        logger.error(f"Error al preparar correo: {str(e)}")
        return {"mensaje": str(e)}


@router.post("/comentario-if")
async def send_comentario(session: SessionDep, idCotizacion: int = Body(..., embed=True)):
    query_cotizacion = select(Cotizacion).where(Cotizacion.id_cotizacion == idCotizacion)
    cotizacion = session.exec(query_cotizacion).first()
    if not cotizacion:
        raise HTTPException(status_code=404, detail="Cotización no encontrada")

    correos_superiores = obtener_jefes(cotizacion.id_user, session)
    correos = list(set([cotizacion.id_usuario] + correos_superiores))
    request = dict(folioKonnect=idCotizacion, cliente=cotizacion.nombre)

    template = env.get_template("comentarioIF.html")
    html_content = template.render(**request)
    resultado = notificacion_if(cotizacion.nombre, html_content, correos)

    return {"mensaje": resultado}


@router.post("/correo-dispersion")
def mail_dispersion(data: dict, session: SessionDep):
    id_cotizacion = data.get("idCotizacion")
    if not id_cotizacion:
        raise HTTPException(status_code=400, detail="idCotizacion requerido")

    cotizacion = session.get(Cotizacion, id_cotizacion)
    if not cotizacion:
        raise HTTPException(status_code=404, detail="Cotización no encontrada")
    producto = session.get(Productos, cotizacion.producto)
    if not producto:
       raise HTTPException(status_code=404, detail="Producto no encontrado")

    if cotizacion.estatus != 7:
        raise HTTPException(status_code=400, detail="La cotización no está en estatus Dispersión")
    correosIfs = obtener_mails_ifs(cotizacion, session)
    correos = list(set(correosIfs + [ 
        "kfigueroa@konnect.mx", 
        "ara.castro@konnect.mx",
        "gerencia.operativa@konnect.mx",
        "gerencia.corporativa@konnect.mx" ,
        ]))
    monto_formateado = "${:,.2f}".format(cotizacion.monto)

  
    request = dict(folioKonnect=id_cotizacion, cliente=cotizacion.nombre, producto=producto.nombre, monto=monto_formateado)
    
    template = env.get_template("dispersion.html")
    html_content = template.render(**request)
    cotizacion.producto = producto.nombre # Asignamos el nombre del producto al objeto cotizacion para el contenido del correo
    
    enviar_correo_dispersion(cotizacion, html_content, correos)

    return {"ok": True, "message": "Correo de dispersión enviado correctamente"}

@router.post("/correo-nuevo-usuario/{user_id}")
def enviar_correo_nuevo_usuario(
    user_id: int,
    session: SessionDep,
    background_tasks: BackgroundTasks
):

    usuario = session.get(Usuarios, int(user_id))

    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    # 🔥 SOLO enviar si es "Sin financiera"
    if usuario.id_financiera is not None:
        return {
            "ok": True,
            "mensaje": "Tiene financiera asignada, no se envía correo"
        }

    broker = session.get(Brokers, usuario.id_broker) if usuario.id_broker else None
    sede = session.get(Sedes, usuario.id_sede) if usuario.id_sede else None

    # 🔥 Obtener correos de financieras con UTM personalizadas [1, 32, 11, 12, 37]
    financieras_utm_custom = getFinancierasUtms(0,session)

    correos_financieras = session.query(Correos.correo).where(
                (Correos.id_financiera.in_(financieras_utm_custom)) & (Correos.v_mail == 1)
                ).all()
    correos_db = [correo[0] for correo in correos_financieras]
    print(f"CORREOS: {correos_db}")
    
    if not correos_db:
        return {
            "ok": False,
            "mensaje": "No se encontraron correos para enviar"
        }
    correos_konnect = [
        "evolucion.talento@konnect.mx",
        "ij.innovaciones@gmail.com",
        "ara.castro@konnect.mx",
        "kfigueroa@konnect.mx"
    ]

    # 🔥 Lista final sin duplicados, sin None y sin vacíos
    lista_correos = list({
        correo.strip()
        for correo in (correos_db + correos_konnect)
        if correo and correo.strip()
    })
    token = crear_token({
        "email": usuario.email,
        "name": usuario.nombre,
        "id_user": usuario.id
    })
    template = env.get_template("usuario.html")

    html_content = template.render(
        nombre=usuario.nombre,
        email=usuario.email,
        telefono=usuario.celular,
        broker=broker.nombre if broker else "N/A",
        sede=sede.nombre if sede else "N/A",
        financiera="Sin financiera",
        token=token
    )

    print("📩 Enviando correo para usuario:", usuario.id)
    print("📨 Destinatarios:", lista_correos)

    background_tasks.add_task(
        enviar_correo_simple,
        html_content,
        lista_correos,
        f"Konnect 🆕 Nuevo Usuario - {usuario.nombre}"
    )

    return {
        "ok": True,
        "mensaje": "Correo enviado correctamente",
        "destinatarios": lista_correos
    }
    
@router.post("/comentario-direccion")
def mail_comentario_direccion(data: ReqMailComentarioDir, session: SessionDep):

    cotizacion = session.get(Cotizacion, data.idCotizacion)
    if not cotizacion:
        raise HTTPException(status_code=404, detail="Cotización no encontrada")

    query_usuario = select(Usuarios).where(Usuarios.email == cotizacion.id_usuario)
    correos_superiores = obtener_jefes(cotizacion.id_user, session)
    usuario = session.exec(query_usuario).first()

    try:
        request_mail = SimpleNamespace(
            id_cotizacion=data.idCotizacion,
            cliente=cotizacion.nombre,
            mensaje=data.message
        )

        if usuario.nivel == 1:
            correos = correos_superiores
        else:
            correos = list(set([cotizacion.id_usuario] + correos_superiores))

        template = env.get_template("comentarioDir.html")
        html_content = template.render(
            cliente=cotizacion.nombre,
            mensaje=data.message,
            folioKonnect=data.idCotizacion
        )

        result = send_mail_comment(request_mail, correos, html_content)

        if not result["ok"]:
            raise HTTPException(status_code=500, detail=result["error"])

        return result

    except HTTPException:
        raise  # 👈 importantísimo, no borrar, “Si ya es un error HTTP válido, déjalo pasar intacto”

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error interno: {str(e)}")

def enviar_correo_solicitud_utms(user, ids_financieras_filtro, titulo_correo, session, background_tasks):
    correos_financieras = session.exec(
        select(Correos.correo).where(
            Correos.id_financiera.in_(ids_financieras_filtro),
            Correos.v_mail == 1
        )
    ).all()
    
    correos_db = [c[0] if isinstance(c, tuple) else c for c in correos_financieras]
    if not correos_db:
        return False

    # correos_konnect = [
    #     #"evolucion.talento@konnect.mx", 
    #     "ij.innovaciones@gmail.com",
    #     "ara.castro@konnect.mx", 
    #     "kfigueroa@konnect.mx"
    # ]

    # Preparamos todos los correos a incluir (Financieras + Konnect + Usuario)
    correos_a_incluir = correos_db # + correos_konnect
    if user.email:
        correos_a_incluir.append(user.email)

    lista_correos = list({ c.strip() for c in correos_a_incluir if c and c.strip()})

    broker = session.get(Brokers, user.id_broker) if user.id_broker else None
    sede = session.get(Sedes, user.id_sede) if user.id_sede else None
    token = crear_token({"email": user.email, "name": user.nombre, "id_user": user.id})

    html_content = env.get_template("usuario.html").render(
        nombre=user.nombre, 
        email=user.email, 
        id_user=user.id,  
        telefono=user.celular,
        broker=broker.nombre if broker else "N/A", 
        sede=sede.nombre if sede else "N/A",
        token=token
    )

    background_tasks.add_task(
        enviar_correo_simple, 
        html_content, 
        lista_correos, 
        f"Konnect 📋 {titulo_correo} - {user.nombre}"
    )
    
    return lista_correos