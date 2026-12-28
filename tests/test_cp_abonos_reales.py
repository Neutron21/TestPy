import unittest
from datetime import datetime
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlmodel import Session

from app.models import (
    CpAbonoReal,
    CpAbonoRealCreate,
    CpAbonoRealMethod,
    CpAbonoRealStatus,
)
from app.routers.cp_abonos_reales import (
    actualizar_cp_abono_real,
    crear_cp_abono_real,
    eliminar_cp_abono_real,
    listar_cp_abonos_reales,
    obtener_cp_abono_real,
)


class CpAbonosRealesTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        CpAbonoReal.__table__.create(self.engine)

    def tearDown(self):
        self.engine.dispose()

    def create_payload(self, **overrides):
        values = {
            "contract_id": 25,
            "paid_date": datetime(2026, 12, 1, 10, 30),
            "amount": Decimal("1160.00"),
            "method": CpAbonoRealMethod.TRANSFERENCIA,
        }
        values.update(overrides)
        return CpAbonoRealCreate(**values)

    def test_crud_generates_id_and_applies_defaults(self):
        with Session(self.engine) as session:
            abono = crear_cp_abono_real(
                self.create_payload(reference="FOLIO-123"),
                session,
            )

            self.assertEqual(abono.id, 1)
            self.assertEqual(abono.amount, Decimal("1160.00"))
            self.assertEqual(abono.method, CpAbonoRealMethod.TRANSFERENCIA)
            self.assertEqual(abono.status, CpAbonoRealStatus.ACTIVO)
            self.assertEqual(abono.reference, "FOLIO-123")
            self.assertIsInstance(abono.created_at, datetime)

            self.assertEqual(obtener_cp_abono_real(abono.id, session).id, abono.id)
            self.assertEqual(len(listar_cp_abonos_reales(session)), 1)

            updated = actualizar_cp_abono_real(
                abono.id,
                self.create_payload(
                    method=CpAbonoRealMethod.EFECTIVO,
                    status=CpAbonoRealStatus.CANCELADO,
                    cancelled_at=datetime(2026, 12, 2, 9, 0),
                    cancellation_reason="Pago duplicado",
                ),
                session,
            )
            self.assertEqual(updated.method, CpAbonoRealMethod.EFECTIVO)
            self.assertEqual(updated.status, CpAbonoRealStatus.CANCELADO)
            self.assertEqual(updated.cancellation_reason, "Pago duplicado")

            response = eliminar_cp_abono_real(abono.id, session)
            self.assertEqual(response.status_code, 204)
            self.assertEqual(listar_cp_abonos_reales(session), [])

    def test_get_update_and_delete_return_404_for_missing_payment(self):
        with Session(self.engine) as session:
            with self.assertRaises(HTTPException) as error:
                obtener_cp_abono_real(99, session)
            self.assertEqual(error.exception.status_code, 404)

            with self.assertRaises(HTTPException):
                actualizar_cp_abono_real(99, self.create_payload(), session)

            with self.assertRaises(HTTPException):
                eliminar_cp_abono_real(99, session)
