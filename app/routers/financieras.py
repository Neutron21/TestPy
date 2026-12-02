from typing import List
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from sqlmodel import select
from sqlalchemy import text
from app.db import SessionDep
from app.models import FinancieraCreate, Financieras, FinancierasDTO, Utms


router = APIRouter(tags=["Financieras"])


class FinancieraUpdate(BaseModel):
    nombre: str | None = None
    tipo: str | None = None
    fase: int | None = None
    liga_carpeta: str | None = None
    id_membresia: int | None = None
    url: str | None = None
    img: str | None = None


class FaseUpdate(BaseModel):
    fase: int


def getFinancierasUtms(retorno: int, session):
    # 1 regresa id y nombre 0 solo regresa id
    if retorno == 1:
        query = text("""
            SELECT DISTINCT u.id_financiera, f.nombre 
            FROM financieras AS f
            INNER JOIN utms AS u ON f.id = u.id_financiera
            WHERE u.id_financiera IS NOT NULL AND u.tipo_persona IS NULL
            ORDER BY f.id
        """)
    else:
        query = text("""
            SELECT DISTINCT u.id_financiera
            FROM financieras AS f
            INNER JOIN utms AS u ON f.id = u.id_financiera
            WHERE u.id_financiera IS NOT NULL AND u.tipo_persona IS NULL
            ORDER BY f.id
        """)

    result = session.exec(query).all()

    if retorno == 1:
        return result
    return [row[0] for row in result]


@router.get("/financieras", response_model=list[Financieras])
async def list_financieras(session: SessionDep):
    query = select(Financieras).where(Financieras.fase != 0).order_by(Financieras.nombre)
    financieras = session.exec(query).all()
    return financieras


@router.get("/financieras/todas", response_model=list[Financieras])
async def list_todas_financieras(session: SessionDep):
    query = select(Financieras).order_by(Financieras.nombre)
    financieras = session.exec(query).all()
    return financieras


@router.get("/financieras/activas", response_model=list[Financieras])
async def list_financieras_activas(session: SessionDep):
    query = select(Financieras).where(Financieras.fase.in_([1, 2])).order_by(Financieras.fase, Financieras.nombre)
    financieras = session.exec(query).all()
    return financieras


@router.get("/financieras/tipo/{tipo}", response_model=List[Financieras])
async def get_financieras_by_tipo(tipo: str, session: SessionDep):
    query = select(Financieras).where(Financieras.tipo == tipo)
    financieras = session.exec(query).all()
    if not financieras:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No existen Financieras con ese tipo")
    return financieras


@router.get("/financieras/fase/{fase}", response_model=List[Financieras])
async def get_financieras_by_fase(fase: int, session: SessionDep):
    query = select(Financieras).where(Financieras.fase == fase)
    financieras = session.exec(query).all()
    if not financieras:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No existen Financieras con esa fase")
    return financieras


@router.post("/financiera", response_model=Financieras)
async def create_financiera(financiera_data: FinancieraCreate, session: SessionDep):
    datos = financiera_data.model_dump()
    if datos.get("fase") is None:
        datos["fase"] = 1
    if not datos.get("liga_carpeta"):
        datos["liga_carpeta"] = ""

    financiera = Financieras(**datos)
    session.add(financiera)
    session.commit()
    session.refresh(financiera)
    return financiera


@router.patch("/financiera/{id_financiera}", response_model=Financieras)
async def update_financiera(
    id_financiera: int,
    financiera_data: FinancieraUpdate,
    session: SessionDep
):
    financiera = session.exec(
        select(Financieras).where(Financieras.id == id_financiera)
    ).first()

    if not financiera:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Financiera no encontrada"
        )

    datos = financiera_data.model_dump(exclude_unset=True)
    for campo, valor in datos.items():
        setattr(financiera, campo, valor)

    session.add(financiera)
    session.commit()
    session.refresh(financiera)
    return financiera


@router.patch("/financiera/{id_financiera}/fase", response_model=Financieras)
async def update_fase_financiera(
    id_financiera: int,
    data: FaseUpdate,
    session: SessionDep
):
    if data.fase not in (0, 1, 2, 3):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La fase debe ser 0 (apagada), 1, 2 o 3"
        )

    financiera = session.exec(
        select(Financieras).where(Financieras.id == id_financiera)
    ).first()

    if not financiera:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Financiera no encontrada"
        )

    financiera.fase = data.fase
    session.add(financiera)
    session.commit()
    session.refresh(financiera)
    return financiera


@router.get("/financieras/con-utms")
async def get_financieras_con_utms(session: SessionDep):
    result = getFinancierasUtms(1, session)
    # Convertimos el resultado (lista de tuplas) a una lista de diccionarios
    # row[0] es id_financiera, row[1] es el nombre
    return [{"id_financiera": row[0], "nombre": row[1]} for row in result]