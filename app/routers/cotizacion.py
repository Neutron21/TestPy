from datetime import date
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import desc, text
from sqlmodel import select, update

from app.db import SessionDep
from app.models import (
    Cotizacion,
    CotizacionDTO,
    EstatusUpdate,
    FechaPagoDTO,
    MontoUpdate,
    PaginatedCotizacionesResponse,
    PolizaUpdateDTO,
    Sedes,
)

router = APIRouter(tags=["Cotizacion"])


@router.get("/cotizacion/{id_cotizacion}", response_model=Cotizacion)
async def get_cotizacion_by_id(id_cotizacion: int, session: SessionDep):
    query = select(Cotizacion).where(Cotizacion.id_cotizacion == id_cotizacion)
    cotizacion = session.exec(query).first()
    if not cotizacion:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No existe la Cotización")
    return cotizacion


@router.get("/cotizaciones", response_model=PaginatedCotizacionesResponse)
async def obtener_cotizaciones_por_usuario(
    session: SessionDep,
    id_user: Optional[int] = Query(None),
    nivel_user: Optional[int] = Query(None),
    skip: int = Query(0, ge=0, description="Registros a omitir"),
    limit: int = Query(
        10, ge=1, le=100, description="Registros por página (máximo 100)"
    ),
):
    if nivel_user != 4 and id_user is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="id_user es requerido para consultar cotizaciones por usuario",
        )

    join_sql = """
        LEFT JOIN (
            SELECT id_cotizacion, comentarios AS texto_comentario, timestamp AS fecha_ultimo_comentario,
            ROW_NUMBER() OVER(PARTITION BY id_cotizacion ORDER BY timestamp DESC) as rn
            FROM comentarios
        ) uc ON c.id_cotizacion = uc.id_cotizacion AND uc.rn = 1
    """
    select_fields = "c.*, uc.texto_comentario, uc.fecha_ultimo_comentario"
    cte_sql = ""
    where_sql = ""
    params: dict[str, int] = {}

    if nivel_user in (2, 3):
        cte_sql = """
            WITH RECURSIVE subordinates AS (
              SELECT id FROM usuarios WHERE id = :user_id
              UNION ALL
              SELECT u.id FROM usuarios u
              INNER JOIN subordinates s ON u.id_superior = s.id
            )
        """
        where_sql = "WHERE c.id_user IN (SELECT id FROM subordinates)"
        params["user_id"] = id_user
    elif nivel_user != 4:
        where_sql = "WHERE c.id_user = :user_id"
        params["user_id"] = id_user

    count_query = text(f"{cte_sql} SELECT COUNT(*) FROM cotizacion c {where_sql}")
    total_count = session.execute(count_query, params).scalar_one()

    query = text(f"""
        {cte_sql}
        SELECT {select_fields} FROM cotizacion c {join_sql}
        {where_sql}
        ORDER BY c.timestamp DESC, c.id_cotizacion DESC
        LIMIT :limit OFFSET :skip
    """)
    result = session.execute(query, {**params, "limit": limit, "skip": skip})
    cotizaciones = [dict(row._mapping) for row in result.fetchall()]

    return PaginatedCotizacionesResponse(
        total_count=total_count,
        total_pages=(total_count + limit - 1) // limit,
        current_page=(skip // limit) + 1,
        limit=limit,
        cotizaciones=cotizaciones,
    )


@router.get("/cotizacion/buscar/", response_model=PaginatedCotizacionesResponse)
async def buscador_cotizaciones(
    session: SessionDep,
    estatus: Optional[int] = Query(None),
    fin: Optional[int] = Query(None),
    broker: Optional[int] = Query(None),
    idUser: Optional[int] = Query(None),
    folioUserRfc: Optional[str] = Query(None),
    fechaDesde: Optional[str] = Query(None),
    fechaHasta: Optional[str] = Query(None),
    categoria: Optional[str] = Query(None),
    idCategoria: Optional[int] = Query(None),
    user: Optional[int] = Query(None),
    rol: Optional[str] = Query(None),
    skip: int = Query(0, ge=0, description="Registros a omitir"),
    limit: int = Query(
        10, ge=1, le=100, description="Registros por página (máximo 100)"
    ),
):
    if (
        user is None
        and estatus is None
        and fin is None
        and not folioUserRfc
        and not fechaDesde
        and not fechaHasta
        and not broker
        and not idUser
        and not categoria
        and idCategoria is None
    ):
        raise HTTPException(status_code=400, detail="Error: Campos incompletos.")

    query_filters = ""
    params = {}
    alias_prefix = "c."

    join_sql = """
        LEFT JOIN (
            SELECT id_cotizacion, comentarios AS texto_comentario, timestamp AS fecha_ultimo_comentario,
            ROW_NUMBER() OVER(PARTITION BY id_cotizacion ORDER BY timestamp DESC) as rn
            FROM comentarios
        ) uc ON c.id_cotizacion = uc.id_cotizacion AND uc.rn = 1
        LEFT JOIN productos p ON c.producto = p.id
        LEFT JOIN categorias cat ON p.id_categoria = cat.id
    """

    if estatus is not None:
        query_filters += f" AND {alias_prefix}estatus = :estatus"
        params["estatus"] = estatus

    if fin is not None:
        query_filters += f" AND {alias_prefix}id_financiera = :fin"
        params["fin"] = fin

    if broker is not None:
        query_filters += f" AND {alias_prefix}broker = :broker"
        params["broker"] = broker

    if idUser is not None:
        query_filters += f" AND {alias_prefix}id_user = :idUser"
        params["idUser"] = idUser

    if idCategoria is not None:
        query_filters += " AND p.id_categoria = :idCategoria"
        params["idCategoria"] = idCategoria
    elif categoria:
        query_filters += """
            AND LOWER(TRIM(cat.nombre)) LIKE LOWER(TRIM(:categoria_patron))
        """
        params["categoria_patron"] = f"%{categoria.strip()}%"

    if fechaDesde and fechaHasta:
        query_filters += f" AND {alias_prefix}timestamp BETWEEN :fechaDesde AND :fechaHasta"
        params["fechaDesde"] = fechaDesde
        params["fechaHasta"] = fechaHasta + " 23:59:59"

    if folioUserRfc:
        like = f"%{folioUserRfc}%"
        if rol == "a":
            query_filters += " AND (c.id_usuario LIKE :like OR c.nombre LIKE :like OR c.rfc LIKE :like OR c.id_cotizacion = :folioUserRfc)"
        else:
            query_filters += " AND (c.nombre LIKE :like OR c.rfc LIKE :like OR c.id_cotizacion = :folioUserRfc)"
        params["like"] = like
        params["folioUserRfc"] = folioUserRfc

    select_fields = "c.*, uc.texto_comentario, uc.fecha_ultimo_comentario, p.nombre AS producto_nombre, cat.id AS categoria_id, cat.nombre AS categoria_nombre"
    cte_sql = ""
    where_sql = f"WHERE 1=1 {query_filters}"

    if rol != "a" and user:
        cte_sql = """
        WITH RECURSIVE subordinates AS (
            SELECT id FROM usuarios WHERE id = :user_id
            UNION ALL
            SELECT u.id FROM usuarios u
            JOIN subordinates s ON u.id_superior = s.id
        )
        """
        where_sql = (
            f"WHERE c.id_user IN (SELECT id FROM subordinates) {query_filters}"
        )
        params["user_id"] = user

    count_query = text(f"""
        {cte_sql}
        SELECT COUNT(DISTINCT c.id_cotizacion)
        FROM cotizacion c
        {join_sql}
        {where_sql}
    """)
    total_count = session.execute(count_query, params).scalar_one()

    query = text(f"""
        {cte_sql}
        SELECT {select_fields} FROM cotizacion c
        {join_sql}
        {where_sql}
        ORDER BY c.timestamp DESC, c.id_cotizacion DESC
        LIMIT :limit OFFSET :skip
    """)

    result = session.execute(query, {**params, "limit": limit, "skip": skip})
    cotizaciones = [dict(row._mapping) for row in result]

    return PaginatedCotizacionesResponse(
        total_count=total_count,
        total_pages=(total_count + limit - 1) // limit,
        current_page=(skip // limit) + 1,
        limit=limit,
        cotizaciones=cotizaciones,
    )


@router.get("/cotizacion/byFin/{id_financiera}", response_model=List[Cotizacion])
async def get_cotizacion_by_fin_endpoint(id_financiera: int, session: SessionDep):
    query = select(Cotizacion).where(Cotizacion.id_financiera == id_financiera).order_by(desc(Cotizacion.timestamp))
    cotizacion = session.exec(query).all()
    if not cotizacion:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No existe la Cotización")
    return cotizacion


@router.post("/cotizacion", response_model=Cotizacion)
async def create_cotizacion(usuario_data: CotizacionDTO, session: SessionDep):
    cotizacion_data = usuario_data.model_dump(exclude_unset=True)

    num_p = cotizacion_data.pop("num_poliza", None)
    valor_p = cotizacion_data.pop("valor_poliza", None)

    if num_p or valor_p:
        cotizacion_data["OpCliente"] = f"Póliza: {num_p or 'N/A'} | Valor: {valor_p or 'N/A'}"

    cotizacion = Cotizacion.model_validate(cotizacion_data)
    session.add(cotizacion)
    session.commit()
    session.refresh(cotizacion)
    return cotizacion


@router.patch("/cotizacion/status_udpate", response_model=Cotizacion)
async def update_estatus_cotizacion(estatus_data: EstatusUpdate, session: SessionDep):
    cotizacion = session.get(Cotizacion, estatus_data.id_cotizacion)
    if not cotizacion:
        raise HTTPException(status_code=404, detail="Cotización no encontrada")

    cotizacion.estatus = estatus_data.estatus

    if estatus_data.estatus == 9:
        cotizacion.fecha_pago = date.today()

    session.add(cotizacion)
    session.commit()
    session.refresh(cotizacion)

    return cotizacion


@router.patch("/cotizacion/monto_udpate", response_model=Cotizacion)
async def update_monto_cotizacion(request: MontoUpdate, session: SessionDep):
    cotizacion = session.get(Cotizacion, request.id_cotizacion)
    if not cotizacion:
        raise HTTPException(status_code=404, detail="Cotización no encontrada")

    cotizacion.monto = request.monto
    session.add(cotizacion)
    session.commit()
    session.refresh(cotizacion)

    return cotizacion


@router.patch("/updatefechaPago")
async def update_fecha_pago(data: FechaPagoDTO, session: SessionDep):
    try:
        session.expunge_all()
        statement = (
            update(Cotizacion)
            .where(Cotizacion.id_cotizacion == data.id_cotizacion)
            .values(fecha_pago=data.fecha_pago)
        )
        result = session.exec(statement)
        session.commit()

        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Cotización no encontrada")

        return {"ok": True, "mensaje": "Columna fecha_pago actualizada exitosamente"}

    except Exception as e:
        session.rollback()
        raise HTTPException(
            status_code=500,
            detail="Error de integridad",
        )


@router.get("/operativa/{id_operativa}")
async def get_operativa_nombre(id_operativa: int, session: SessionDep):
    query = select(Sedes).where(Sedes.id == id_operativa)
    operativa = session.exec(query).first()

    if not operativa:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No existe la Operativa")

    return {"nombre": operativa.nombre}


@router.patch("/cotizaciones/poliza", response_model=Cotizacion)
async def update_poliza_cotizacion(request: PolizaUpdateDTO, session: SessionDep):
    cotizacion = session.get(Cotizacion, request.id_cotizacion)
    if not cotizacion:
        raise HTTPException(status_code=404, detail="Cotización no encontrada")

    if request.OpCliente is not None:
        cotizacion.OpCliente = request.OpCliente

    if request.monto is not None:
        cotizacion.monto = request.monto

    session.add(cotizacion)
    session.commit()
    session.refresh(cotizacion)

    return cotizacion