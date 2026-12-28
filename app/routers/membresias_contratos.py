from fastapi import APIRouter, HTTPException, Response, status
from sqlmodel import select

from app.db import SessionDep
from app.models import (
    MembresiaContrato,
    MembresiaContratoCreate,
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