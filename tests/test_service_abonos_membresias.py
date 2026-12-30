import unittest
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import create_engine
from sqlmodel import Session, select

from app.models import (
    CpAbonoReal,
    CpAbonoRealMethod,
    CpAplicacionAbono,
    CuotaAcordada,
    MembresiaContrato,
    MembresiaContratoConcept,
)
from app.routers.pagos.service_abonos_membresias import registrar_abono_fifo


class RegistrarAbonoFifoTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        for model in (
            MembresiaContrato,
            CuotaAcordada,
            CpAbonoReal,
            CpAplicacionAbono,
        ):
            model.__table__.create(self.engine)

    def tearDown(self):
        self.engine.dispose()

    def create_contract_and_installments(self, session):
        session.add(
            MembresiaContrato(
                id=25,
                user_id=10,
                id_membresia=2,
                concept=MembresiaContratoConcept.INSCRIPCION,
                amount=Decimal("300.00"),
                iva_amount=Decimal("0.00"),
                total_amount=Decimal("300.00"),
                start_date=date(2027, 1, 1),
                end_date=date(2027, 3, 31),
            )
        )
        session.add_all(
            [
                CuotaAcordada(
                    id=1,
                    contract_id=25,
                    due_date=date(2027, 1, 31),
                    amount=Decimal("100.00"),
                ),
                CuotaAcordada(
                    id=2,
                    contract_id=25,
                    due_date=date(2027, 2, 28),
                    amount=Decimal("200.00"),
                ),
            ]
        )
        session.commit()

    def test_registers_abono_and_applies_amount_fifo_using_current_models(self):
        with Session(self.engine) as session:
            self.create_contract_and_installments(session)

            result = registrar_abono_fifo(
                session=session,
                contract_id=25,
                amount=Decimal("150.00"),
                method=CpAbonoRealMethod.TRANSFERENCIA,
                id_user_register=7,
                paid_date=datetime(2027, 1, 15, 10, 30),
            )

            abono = session.get(CpAbonoReal, result["abono_id"])
            aplicaciones = session.exec(
                select(CpAplicacionAbono).order_by(CpAplicacionAbono.cuota_id)
            ).all()

            self.assertEqual(result["monto_aplicado"], 150.0)
            self.assertEqual(result["saldo_a_favor"], 0.0)
            self.assertEqual(abono.method, CpAbonoRealMethod.TRANSFERENCIA)
            self.assertEqual(
                [(item.cuota_id, item.amount, item.id_user_register) for item in aplicaciones],
                [
                    (1, Decimal("100.00"), 7),
                    (2, Decimal("50.00"), 7),
                ],
            )


if __name__ == "__main__":
    unittest.main()
