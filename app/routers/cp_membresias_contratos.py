from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import text
from sqlmodel import select

from app.db import SessionDep
from app.models import (
    DetalleContrato,
    MembresiaContrato,
    MembresiaContratoCreate,
    ResumenContrato,
    mexico_timestamp,
)

router = APIRouter(tags=["Contratos de membresía"])


@router.post(
    "/membresias-contratos",
    response_model=MembresiaContrato,
    status_code=status.HTTP_201_CREATED,
)
def crear_membresia_contrato(
    contrato_data: MembresiaContratoCreate,
    session: SessionDep,
):
    contrato = MembresiaContrato.model_validate(contrato_data)
    session.add(contrato)
    session.commit()
    session.refresh(contrato)
    return contrato


@router.get("/membresias-contratos", response_model=list[MembresiaContrato])
def listar_membresias_contratos(session: SessionDep):
    return session.exec(
        select(MembresiaContrato).order_by(MembresiaContrato.id)
    ).all()


@router.get(
    "/membresias-contratos/{contrato_id}",
    response_model=MembresiaContrato,
)
def obtener_membresia_contrato(contrato_id: int, session: SessionDep):
    contrato = session.get(MembresiaContrato, contrato_id)
    if contrato is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contrato de membresía no encontrado",
        )
    return contrato


@router.put(
    "/membresias-contratos/{contrato_id}",
    response_model=MembresiaContrato,
)
def actualizar_membresia_contrato(
    contrato_id: int,
    contrato_data: MembresiaContratoCreate,
    session: SessionDep,
):
    contrato = session.get(MembresiaContrato, contrato_id)
    if contrato is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contrato de membresía no encontrado",
        )

    contrato.sqlmodel_update(contrato_data.model_dump())
    contrato.updated_at = mexico_timestamp()
    session.add(contrato)
    session.commit()
    session.refresh(contrato)
    return contrato


@router.delete(
    "/membresias-contratos/{contrato_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def eliminar_membresia_contrato(contrato_id: int, session: SessionDep):
    contrato = session.get(MembresiaContrato, contrato_id)
    if contrato is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contrato de membresía no encontrado",
        )

    session.delete(contrato)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/membresias-contratos/{contrato_id}/resumen",
    name="resumen_contrato",
    response_model=ResumenContrato,
)
def resumen_contrato(contrato_id: int, session: SessionDep):
    resultado = session.connection().execute(
        text(
            """
            SELECT
                resumen.contract_id,
                resumen.total_contratado,
                resumen.total_abonado,
                GREATEST(
                    resumen.total_contratado - resumen.total_abonado,
                    0
                ) AS saldo_pendiente,
                GREATEST(
                    resumen.total_abonado - resumen.total_aplicado,
                    0
                ) AS saldo_a_favor,
                ROUND(
                    LEAST(
                        resumen.total_abonado /
                        NULLIF(resumen.total_contratado, 0) * 100,
                        100
                    ),
                    2
                ) AS porcentaje_pagado
            FROM (
                SELECT
                    c.id AS contract_id,
                    c.total_amount AS total_contratado,
                    (
                        SELECT COALESCE(SUM(ar.amount), 0)
                        FROM cp_abonos_reales ar
                        WHERE ar.contract_id = c.id
                          AND ar.status = 'activo'
                    ) AS total_abonado,
                    (
                        SELECT COALESCE(SUM(aa.amount), 0)
                        FROM cp_aplicacion_abonos aa
                        INNER JOIN cp_abonos_reales ar
                            ON ar.id = aa.abono_id
                        WHERE ar.contract_id = c.id
                          AND ar.status = 'activo'
                    ) AS total_aplicado
                FROM cp_contrato_membresia c
                WHERE c.id = :contract_id
            ) AS resumen
            """
        ),
        {"contract_id": contrato_id},
    ).mappings().one_or_none()

    if resultado is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contrato de membresía no encontrado",
        )

    return ResumenContrato.model_validate(resultado)


@router.get(
    "/membresias-contratos/{contrato_id}/detalle",
    name="detalle_contrato",
    response_model=list[DetalleContrato],
)
def detalle_contrato(contrato_id: int, session: SessionDep):
    resultados = session.connection().execute(
        text(
            """
            SELECT
                c.id,
                c.contract_id,
                c.due_date,
                c.amount AS importe_programado,
                COALESCE(SUM(a.amount), 0) AS importe_pagado,
                c.amount - COALESCE(SUM(a.amount), 0) AS saldo_pendiente,
                CASE
                    WHEN COALESCE(SUM(a.amount), 0) >= c.amount
                        THEN 'liquidada'
                    WHEN COALESCE(SUM(a.amount), 0) > 0
                        THEN 'parcial'
                    WHEN c.due_date < CURDATE()
                        THEN 'atrasada'
                    ELSE 'pendiente'
                END AS estado
            FROM cp_cuotas_acordadas c
            LEFT JOIN cp_aplicacion_abonos a
                ON a.cuota_id = c.id
            WHERE c.contract_id = :contract_id
            GROUP BY
                c.id,
                c.contract_id,
                c.due_date,
                c.amount
            ORDER BY c.due_date
            """
        ),
        {"contract_id": contrato_id},
    ).mappings().all()

    return [DetalleContrato.model_validate(resultado) for resultado in resultados]