from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Body, HTTPException, Query
from sqlalchemy import text
from sqlmodel import select
from app.db import SessionDep
from app.models import CalculoComisiones, ResponsePagos, Cotizacion
from app.routers.pagos.service_pagos import manager_func, manager_func_finkargo_custom

router = APIRouter(tags=["Pagos"])


@router.get("/pagos", response_model=ResponsePagos)
async def calular_comisiones(
    id_cotizacion: int, session: SessionDep,
    id_usuario: Optional[int] = None, motivo_recalculo: Optional[str] = None):
    return manager_func(id_cotizacion, session, id_usuario=id_usuario, motivo=motivo_recalculo)


@router.get("/pagos/finkargo-incremento", response_model=ResponsePagos)
async def calular_comisiones_finkargo_incremento(id_cotizacion: int, monto: int, session: SessionDep):
    """
    Calcula comisiones de Finkargo Incremento de linea con parámetros personalizados.

    Args:
        id_cotizacion: ID de la cotización (solo para validación de existencia)
        monto: Monto sobre el cual se harán los cálculos
        session: Sesión de base de datos

    El producto se usa automáticamente como  Finkargo Incremento de linea.
    """
    return manager_func_finkargo_custom(id_cotizacion, monto, 187, session)


@router.get("/pagos/finkargo-operativa", response_model=ResponsePagos)
async def calular_comisiones_finkargo_operativa(id_cotizacion: int, monto: int, session: SessionDep):
    """
    Calcula comisiones de Finkargo Operativa con parámetros personalizados.

    Args:
        id_cotizacion: ID de la cotización (solo para validación de existencia)
        monto: Monto sobre el cual se harán los cálculos
        session: Sesión de base de datos

    El producto se usa automáticamente como Finkargo Operativa.
    """
    return manager_func_finkargo_custom(id_cotizacion, monto, 186, session)


@router.get("/pagos/comisiones")
async def obtener_calculo_comisiones_vigentes(session: SessionDep):
    query = text("""
        SELECT
            cc.id,
            cc.id_cotizacion AS folio,
            c.nombre AS cliente,
            cc.id_financiera,
            f.nombre AS financiera,
            cc.id_producto,
            p.nombre AS producto,
            cat.id AS id_categoria,
            cat.nombre AS linea,
            cc.id_usuario,
            u.nombre AS usuario,
            b.nombre AS broker,
            cc.monto_credito,
            cc.membresia_broker,
            cc.porcentaje_pago_konnect,
            cc.pago_konnect,
            cc.iva_pago_konnect,
            cc.total_pago_konnect,
            cc.porcentaje_pago_broker,
            cc.pago_broker,
            cc.iva_pago_broker,
            cc.total_pago_broker,
            cc.ganancia_konnect,
            cc.iva_ganancia_konnect,
            cc.total_ganancia_konnect,
            cc.regla_aplicada,
            cc.fecha_calculo,
            cc.es_vigente,
            cc.version,
            et.id AS estatus_id,
            et.name AS estatus_name,
            ur.nombre AS recalculado_por,
            cc.motivo_recalculo
        FROM calculo_comisiones cc
        INNER JOIN financieras f
            ON f.id = cc.id_financiera
        INNER JOIN productos p
            ON p.id = cc.id_producto
        INNER JOIN categorias cat
            ON p.id_categoria = cat.id
        INNER JOIN usuarios u
            ON u.id = cc.id_usuario
        LEFT JOIN usuarios ur
            ON ur.id = cc.recalculado_por
        INNER JOIN cotizacion c
            ON c.id_cotizacion = cc.id_cotizacion
        INNER JOIN estatus_tramites et
            ON et.id = c.estatus
        INNER JOIN brokers b
            ON c.broker = b.id
        WHERE cc.es_vigente = 1
        ORDER BY cc.fecha_calculo DESC
    """)

    return [dict(row) for row in session.execute(query).mappings().all()]


# === CATÁLOGO DE COMISIONES ===

@router.get("/pagos/catalogo-comisiones", response_model=List[Dict[str, Any]])
async def listar_catalogo_comisiones(
    session: SessionDep,
    id_financiera: Optional[int] = Query(default=None),
    id_producto: Optional[int] = Query(default=None),
    q: Optional[str] = Query(default=None),
):
    conditions = ["1=1"]
    params: Dict[str, Any] = {}

    if id_financiera is not None:
        conditions.append("id_financiera = :id_financiera")
        params["id_financiera"] = id_financiera
    if id_producto is not None:
        conditions.append("id_producto = :id_producto")
        params["id_producto"] = id_producto
    if q and q.strip():
        conditions.append("(regla LIKE :q OR COALESCE(notas, '') LIKE :q)")
        params["q"] = f"%{q.strip()}%"

    query = text(f"""
        SELECT
            id, id_financiera, regla, id_producto, pago_a_konnect,
            m_min, m_max, c_apertura, c_platino, c_diamante, notas
        FROM pagos
        WHERE {' AND '.join(conditions)}
        ORDER BY id DESC
    """)
    return [dict(row) for row in session.execute(query, params).mappings().all()]


@router.post("/pagos/catalogo-comisiones", response_model=Dict[str, Any], status_code=201)
async def crear_catalogo_comision(session: SessionDep, payload: Dict[str, Any] = Body(...)):
    query = text("""
        INSERT INTO pagos (
            id_financiera, regla, id_producto, pago_a_konnect,
            m_min, m_max, c_apertura, c_platino, c_diamante, notas
        ) VALUES (
            :id_financiera, :regla, :id_producto, :pago_a_konnect,
            :m_min, :m_max, :c_apertura, :c_platino, :c_diamante, :notas
        )
    """)
    params = {
        "id_financiera": payload["id_financiera"],
        "regla": payload["regla"],
        "id_producto": payload.get("id_producto"),
        "pago_a_konnect": payload.get("pago_a_konnect", 0),
        "m_min": payload.get("m_min"),
        "m_max": payload.get("m_max"),
        "c_apertura": payload.get("c_apertura", 0),
        "c_platino": payload.get("c_platino", 0),
        "c_diamante": payload.get("c_diamante", 0),
        "notas": payload.get("notas"),
    }
    res = session.execute(query, params)
    session.commit()
    new_id = res.lastrowid
    row = session.execute(
        text("SELECT * FROM pagos WHERE id = :id"), {"id": new_id}
    ).mappings().first()
    return dict(row) if row else {"id": new_id, **params}


@router.put("/pagos/catalogo-comisiones/{id_regla}", response_model=Dict[str, Any])
async def actualizar_catalogo_comision(
    id_regla: int, session: SessionDep, payload: Dict[str, Any] = Body(...)
):
    existe = session.execute(
        text("SELECT id FROM pagos WHERE id = :id"), {"id": id_regla}
    ).first()
    if not existe:
        raise HTTPException(status_code=404, detail="Regla de comisión no encontrada")

    query = text("""
        UPDATE pagos SET
            id_financiera = :id_financiera,
            regla = :regla,
            id_producto = :id_producto,
            pago_a_konnect = :pago_a_konnect,
            m_min = :m_min,
            m_max = :m_max,
            c_apertura = :c_apertura,
            c_platino = :c_platino,
            c_diamante = :c_diamante,
            notas = :notas
        WHERE id = :id
    """)
    params = {
        "id": id_regla,
        "id_financiera": payload["id_financiera"],
        "regla": payload["regla"],
        "id_producto": payload.get("id_producto"),
        "pago_a_konnect": payload.get("pago_a_konnect", 0),
        "m_min": payload.get("m_min"),
        "m_max": payload.get("m_max"),
        "c_apertura": payload.get("c_apertura", 0),
        "c_platino": payload.get("c_platino", 0),
        "c_diamante": payload.get("c_diamante", 0),
        "notas": payload.get("notas"),
    }
    session.execute(query, params)
    session.commit()
    row = session.execute(
        text("SELECT * FROM pagos WHERE id = :id"), {"id": id_regla}
    ).mappings().first()
    return dict(row)


@router.delete("/pagos/catalogo-comisiones/{id_regla}")
async def eliminar_catalogo_comision(id_regla: int, session: SessionDep):
    res = session.execute(
        text("DELETE FROM pagos WHERE id = :id"), {"id": id_regla}
    )
    session.commit()
    if res.rowcount == 0:
        raise HTTPException(status_code=404, detail="Regla de comisión no encontrada")
    return {"ok": True, "id": id_regla}