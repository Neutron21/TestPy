import unittest
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlmodel import Session

from app.models import (
    CuotaAcordada,
    CuotaAcordadaCreate,
    MembresiaContrato,
    MembresiaContratoConcept,
)
from cursoFastApi.app.routers.cp_cuotas_acordadas import (
    actualizar_cuota_acordada,
    crear_cuota_acordada,
    eliminar_cuota_acordada,
    listar_cuotas_acordadas,
    obtener_cuota_acordada,
)


class CuotasAcordadasTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        MembresiaContrato.__table__.create(self.engine)
        CuotaAcordada.__table__.create(self.engine)

    def tearDown(self):
        self.engine.dispose()

    def create_payload(self, **overrides):
        values = {
            "contract_id": 25,
            "due_date": date(2027, 1, 15),
            "amount": Decimal("1160.00"),
        }
        values.update(overrides)
        return CuotaAcordadaCreate(**values)

    def create_contract(self, session):
        contract = MembresiaContrato(
            id=25,
            user_id=10,
            id_membresia=2,
            concept=MembresiaContratoConcept.INSCRIPCION,
            amount=Decimal("1000.00"),
            iva_amount=Decimal("160.00"),
            total_amount=Decimal("1160.00"),
            start_date=date(2027, 1, 1),
            end_date=date(2027, 1, 31),
        )
        session.add(contract)
        session.commit()

    def test_crud_generates_id_and_mexico_created_at(self):
        with Session(self.engine) as session:
            self.create_contract(session)
            cuota = crear_cuota_acordada(self.create_payload(), session)

            self.assertEqual(cuota.id, 1)
            self.assertEqual(cuota.amount, Decimal("1160.00"))
            mexico_time = cuota.created_at.replace(
                tzinfo=ZoneInfo("America/Mexico_City")
            )
            now = datetime.now(ZoneInfo("America/Mexico_City"))
            self.assertLess(abs((now - mexico_time).total_seconds()), 5)

            self.assertEqual(obtener_cuota_acordada(cuota.id, session).id, cuota.id)
            self.assertEqual(len(listar_cuotas_acordadas(session)), 1)

            created_at = cuota.created_at
            updated = actualizar_cuota_acordada(
                cuota.id,
                self.create_payload(amount=Decimal("1200.00")),
                session,
            )
            self.assertEqual(updated.amount, Decimal("1200.00"))
            self.assertEqual(updated.created_at, created_at)

            response = eliminar_cuota_acordada(cuota.id, session)
            self.assertEqual(response.status_code, 204)
            self.assertEqual(listar_cuotas_acordadas(session), [])

    def test_due_date_must_be_within_contract_dates_inclusively(self):
        with Session(self.engine) as session:
            self.create_contract(session)

            for due_date in (date(2027, 1, 1), date(2027, 1, 31)):
                cuota = crear_cuota_acordada(
                    self.create_payload(due_date=due_date), session
                )
                session.delete(cuota)
                session.commit()

            for due_date in (date(2026, 12, 31), date(2027, 2, 1)):
                with self.subTest(due_date=due_date):
                    with self.assertRaises(HTTPException) as error:
                        crear_cuota_acordada(
                            self.create_payload(due_date=due_date), session
                        )
                    self.assertEqual(error.exception.status_code, 422)

            self.assertEqual(listar_cuotas_acordadas(session), [])

    def test_update_cannot_move_due_date_outside_contract_dates(self):
        with Session(self.engine) as session:
            self.create_contract(session)
            cuota = crear_cuota_acordada(self.create_payload(), session)

            with self.assertRaises(HTTPException) as error:
                actualizar_cuota_acordada(
                    cuota.id,
                    self.create_payload(due_date=date(2027, 2, 1)),
                    session,
                )

            self.assertEqual(error.exception.status_code, 422)
            self.assertEqual(
                obtener_cuota_acordada(cuota.id, session).due_date,
                date(2027, 1, 15),
            )

    def test_get_update_and_delete_return_404_for_missing_installment(self):
        with Session(self.engine) as session:
            with self.assertRaises(HTTPException) as error:
                obtener_cuota_acordada(99, session)
            self.assertEqual(error.exception.status_code, 404)

            with self.assertRaises(HTTPException):
                actualizar_cuota_acordada(99, self.create_payload(), session)

            with self.assertRaises(HTTPException):
                eliminar_cuota_acordada(99, session)
