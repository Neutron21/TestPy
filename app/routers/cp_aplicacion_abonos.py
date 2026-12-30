from fastapi import APIRouter, HTTPException, Response, status
from sqlmodel import select

from app.db import SessionDep
from app.models import CpAplicacionAbono, CpAplicacionAbonoCreate

router = APIRouter(tags=["Aplicación de abonos"])


@router.post(
    "/cp-aplicacion-abonos",
    response_model=CpAplicacionAbono,
    status_code=status.HTTP_201_CREATED,
)
def crear_cp_aplicacion_abono(
    aplicacion_data: CpAplicacionAbonoCreate,
    session: SessionDep,
):
    aplicacion = CpAplicacionAbono.model_validate(aplicacion_data)
    session.add(aplicacion)
    session.commit()
    session.refresh(aplicacion)
    return aplicacion


@router.get(
    "/cp-aplicacion-abonos",
    response_model=list[CpAplicacionAbono],
)
def listar_cp_aplicaciones_abonos(session: SessionDep):
    return session.exec(
        select(CpAplicacionAbono).order_by(CpAplicacionAbono.id)
    ).all()


@router.get(
    "/cp-aplicacion-abonos/{aplicacion_id}",
    response_model=CpAplicacionAbono,
)
def obtener_cp_aplicacion_abono(aplicacion_id: int, session: SessionDep):
    aplicacion = session.get(CpAplicacionAbono, aplicacion_id)
    if aplicacion is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Aplicación de abono no encontrada",
        )
    return aplicacion


@router.put(
    "/cp-aplicacion-abonos/{aplicacion_id}",
    response_model=CpAplicacionAbono,
)
def actualizar_cp_aplicacion_abono(
    aplicacion_id: int,
    aplicacion_data: CpAplicacionAbonoCreate,
    session: SessionDep,
):
    aplicacion = session.get(CpAplicacionAbono, aplicacion_id)
    if aplicacion is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Aplicación de abono no encontrada",
        )

    aplicacion.sqlmodel_update(aplicacion_data.model_dump())
    session.add(aplicacion)
    session.commit()
    session.refresh(aplicacion)
    return aplicacion


@router.delete(
    "/cp-aplicacion-abonos/{aplicacion_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def eliminar_cp_aplicacion_abono(aplicacion_id: int, session: SessionDep):
    aplicacion = session.get(CpAplicacionAbono, aplicacion_id)
    if aplicacion is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Aplicación de abono no encontrada",
        )

    session.delete(aplicacion)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
