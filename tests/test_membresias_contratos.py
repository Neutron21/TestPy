import unittest
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlmodel import Session

from app.models import (
    MembresiaContrato,
    MembresiaContratoConcept,
    MembresiaContratoCreate,
    MembresiaContratoStatus,
)
from cursoFastApi.app.routers.cp_membresias_contratos import (
    actualizar_membresia_contrato,
    crear_membresia_contrato,
    eliminar_membresia_contrato,
    listar_membresias_contratos,
    obtener_membresia_contrato,
)


class MembresiasContratosTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        MembresiaContrato.__table__.create(self.engine)

    def tearDown(self):
        self.engine.dispose()

    def create_payload(self, **overrides):
        values = {
            "user_id": 10,
            "id_membresia": 2,
            "concept": MembresiaContratoConcept.INSCRIPCION,
            "amount": Decimal("1000.00"),
            "iva_amount": Decimal("160.00"),
            "total_amount": Decimal("1160.00"),
            "start_date": date(2026, 12, 1),
            "end_date": date(2026, 12, 31),
        }
        values.update(overrides)
        return MembresiaContratoCreate(**values)

    def assert_is_mexico_local_time(self, timestamp):
        mexico_time = timestamp.replace(tzinfo=ZoneInfo("America/Mexico_City"))
        now = datetime.now(ZoneInfo("America/Mexico_City"))
        self.assertLess(abs((now - mexico_time).total_seconds()), 5)

    def test_crud_generates_id_defaults_and_mexico_timestamps(self):
        with Session(self.engine) as session:
            created = crear_membresia_contrato(self.create_payload(), session)

            self.assertEqual(created.id, 1)
            self.assertEqual(created.iva_rate, Decimal("16.00"))
            self.assertEqual(created.status, MembresiaContratoStatus.ACTIVO)
            self.assert_is_mexico_local_time(created.created_at)
            self.assert_is_mexico_local_time(created.updated_at)

            self.assertEqual(obtener_membresia_contrato(created.id, session).id, created.id)
            self.assertEqual(len(listar_membresias_contratos(session)), 1)
            previous_updated_at = created.updated_at

            updated = actualizar_membresia_contrato(
                created.id,
                self.create_payload(status=MembresiaContratoStatus.LIQUIDADO),
                session,
            )
            self.assertEqual(updated.status, MembresiaContratoStatus.LIQUIDADO)
            self.assertGreater(updated.updated_at, previous_updated_at)
            self.assert_is_mexico_local_time(updated.updated_at)

            response = eliminar_membresia_contrato(created.id, session)
            self.assertEqual(response.status_code, 204)
            self.assertEqual(listar_membresias_contratos(session), [])

    def test_get_update_and_delete_return_404_for_missing_contract(self):
        with Session(self.engine) as session:
            with self.assertRaises(HTTPException) as error:
                obtener_membresia_contrato(99, session)
            self.assertEqual(error.exception.status_code, 404)

            with self.assertRaises(HTTPException):
                actualizar_membresia_contrato(99, self.create_payload(), session)

            with self.assertRaises(HTTPException):
                eliminar_membresia_contrato(99, session)
