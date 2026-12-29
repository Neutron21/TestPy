import unittest
from datetime import datetime
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlmodel import Session

from app.models import CpAplicacionAbono, CpAplicacionAbonoCreate
from app.routers.cp_aplicacion_abonos import (
    actualizar_cp_aplicacion_abono,
    crear_cp_aplicacion_abono,
    eliminar_cp_aplicacion_abono,
    listar_cp_aplicaciones_abonos,
    obtener_cp_aplicacion_abono,
)


class CpAplicacionAbonosTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        CpAplicacionAbono.__table__.create(self.engine)

    def tearDown(self):
        self.engine.dispose()

    def create_payload(self, **overrides):
        values = {
            "abono_id": 12,
            "cuota_id": 34,
            "amount": Decimal("750.00"),
            "id_user_register": 5,
        }
        values.update(overrides)
        return CpAplicacionAbonoCreate(**values)

    def test_crud_generates_id_and_created_at(self):
        with Session(self.engine) as session:
            aplicacion = crear_cp_aplicacion_abono(self.create_payload(), session)

            self.assertEqual(aplicacion.id, 1)
            self.assertEqual(aplicacion.amount, Decimal("750.00"))
            self.assertIsInstance(aplicacion.created_at, datetime)
            self.assertEqual(
                obtener_cp_aplicacion_abono(aplicacion.id, session).id,
                aplicacion.id,
            )
            self.assertEqual(len(listar_cp_aplicaciones_abonos(session)), 1)

            updated = actualizar_cp_aplicacion_abono(
                aplicacion.id,
                self.create_payload(amount=Decimal("900.00")),
                session,
            )
            self.assertEqual(updated.amount, Decimal("900.00"))

            response = eliminar_cp_aplicacion_abono(aplicacion.id, session)
            self.assertEqual(response.status_code, 204)
            self.assertEqual(listar_cp_aplicaciones_abonos(session), [])

    def test_get_update_and_delete_return_404_for_missing_application(self):
        with Session(self.engine) as session:
            with self.assertRaises(HTTPException) as error:
                obtener_cp_aplicacion_abono(99, session)
            self.assertEqual(error.exception.status_code, 404)

            with self.assertRaises(HTTPException):
                actualizar_cp_aplicacion_abono(99, self.create_payload(), session)

            with self.assertRaises(HTTPException):
                eliminar_cp_aplicacion_abono(99, session)
