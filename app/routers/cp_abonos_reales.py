from fastapi import APIRouter, HTTPException, Response, status
from sqlmodel import select

from app.db import SessionDep
from app.models import CpAbonoReal, CpAbonoRealCreate
from app.routers.pagos.service_abonos_membresias import registrar_abono_fifo

router = APIRouter(tags=["Abonos reales"])

# class AbonoRegister:


@router.post(
    "/cp-abonos-reales",
    response_model=CpAbonoReal,
    status_code=status.HTTP_201_CREATED,
)
def crear_cp_abono_real(abono_data: CpAbonoRealCreate, session: SessionDep):
    abono = CpAbonoReal.model_validate(abono_data)
    session.add(abono)
    session.commit()
    session.refresh(abono)
    return abono

@router.post("/registrar-abono")
def crear_abono(
    data: CpAbonoRealCreate,
    session: SessionDep
):

    try:

        resultado = registrar_abono_fifo(
            session=session,
            contract_id=data.contract_id,
            amount=data.amount,
            method=data.method,
            id_user_register=data.id_user_register,
            reference=data.reference,
            paid_date=data.paid_date,
        )

        return resultado

    except ValueError as e:

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Error al registrar el abono."
        )

@router.get("/cp-abonos-reales", response_model=list[CpAbonoReal])
def listar_cp_abonos_reales(session: SessionDep):
    return session.exec(
        select(CpAbonoReal).order_by(CpAbonoReal.id)
    ).all()


@router.get("/cp-abonos-reales/{abono_id}", response_model=CpAbonoReal)
def obtener_cp_abono_real(abono_id: int, session: SessionDep):
    abono = session.get(CpAbonoReal, abono_id)
    if abono is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Abono real no encontrado",
        )
    return abono


@router.put("/cp-abonos-reales/{abono_id}", response_model=CpAbonoReal)
def actualizar_cp_abono_real(
    abono_id: int,
    abono_data: CpAbonoRealCreate,
    session: SessionDep,
):
    abono = session.get(CpAbonoReal, abono_id)
    if abono is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Abono real no encontrado",
        )

    abono.sqlmodel_update(abono_data.model_dump())
    session.add(abono)
    session.commit()
    session.refresh(abono)
    return abono


@router.delete(
    "/cp-abonos-reales/{abono_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def eliminar_cp_abono_real(abono_id: int, session: SessionDep):
    abono = session.get(CpAbonoReal, abono_id)
    if abono is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Abono real no encontrado",
        )

    session.delete(abono)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
