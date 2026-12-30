from fastapi import APIRouter, HTTPException, Response, status
from sqlmodel import select

from app.db import SessionDep
from app.models import CuotaAcordada, CuotaAcordadaCreate, MembresiaContrato

router = APIRouter(tags=["Cuotas acordadas"])


def _validar_fecha_cuota_acordada(cuota_data: CuotaAcordadaCreate, session: SessionDep):
    contrato = session.get(MembresiaContrato, cuota_data.contract_id)
    if contrato is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contrato de membresía no encontrado",
        )

    if not contrato.start_date <= cuota_data.due_date <= contrato.end_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "La fecha de pago debe estar entre la fecha de inicio "
                f"({contrato.start_date}) y la fecha de fin "
                f"({contrato.end_date}) del contrato."
            ),
        )


@router.post(
    "/cuotas-acordadas",
    response_model=CuotaAcordada,
    status_code=status.HTTP_201_CREATED,
)
def crear_cuota_acordada(cuota_data: CuotaAcordadaCreate, session: SessionDep):
    _validar_fecha_cuota_acordada(cuota_data, session)
    cuota = CuotaAcordada.model_validate(cuota_data)
    session.add(cuota)
    session.commit()
    session.refresh(cuota)
    return cuota


@router.get("/cuotas-acordadas", response_model=list[CuotaAcordada])
def listar_cuotas_acordadas(session: SessionDep):
    return session.exec(
        select(CuotaAcordada).order_by(CuotaAcordada.id)
    ).all()


@router.get("/cuotas-acordadas/{cuota_id}", response_model=CuotaAcordada)
def obtener_cuota_acordada(cuota_id: int, session: SessionDep):
    cuota = session.get(CuotaAcordada, cuota_id)
    if cuota is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cuota acordada no encontrada",
        )
    return cuota


@router.put("/cuotas-acordadas/{cuota_id}", response_model=CuotaAcordada)
def actualizar_cuota_acordada(
    cuota_id: int,
    cuota_data: CuotaAcordadaCreate,
    session: SessionDep,
):
    cuota = session.get(CuotaAcordada, cuota_id)
    if cuota is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cuota acordada no encontrada",
        )

    _validar_fecha_cuota_acordada(cuota_data, session)
    cuota.sqlmodel_update(cuota_data.model_dump())
    session.add(cuota)
    session.commit()
    session.refresh(cuota)
    return cuota


@router.delete(
    "/cuotas-acordadas/{cuota_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def eliminar_cuota_acordada(cuota_id: int, session: SessionDep):
    cuota = session.get(CuotaAcordada, cuota_id)
    if cuota is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cuota acordada no encontrada",
        )

    session.delete(cuota)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
