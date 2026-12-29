import unittest
from datetime import date
from decimal import Decimal

from sqlalchemy import create_engine, text
from sqlmodel import Session

from app.routers.cp_membresias_contratos import detalle_contrato


class DetalleContratoTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        with self.engine.connect() as connection:
            connection.connection.driver_connection.create_function(
                "CURDATE", 0, lambda: date.today().isoformat()
            )
            connection.exec_driver_sql(
                """
                CREATE TABLE cp_cuotas_acordadas (
                    id INTEGER PRIMARY KEY,
                    contract_id INTEGER NOT NULL,
                    due_date DATE NOT NULL,
                    amount NUMERIC NOT NULL
                )
                """
            )
            connection.exec_driver_sql(
                """
                CREATE TABLE cp_aplicacion_abonos (
                    id INTEGER PRIMARY KEY,
                    cuota_id INTEGER NOT NULL,
                    amount NUMERIC NOT NULL
                )
                """
            )

    def tearDown(self):
        self.engine.dispose()

    def test_returns_installments_in_due_date_order_with_payment_status(self):
        with Session(self.engine) as session:
            session.connection().execute(
                text(
                    """
                    INSERT INTO cp_cuotas_acordadas
                        (id, contract_id, due_date, amount)
                    VALUES
                        (1, 7, '2099-01-01', 1000.00),
                        (2, 7, '2099-01-02', 1000.00),
                        (3, 7, '2099-01-03', 1000.00),
                        (4, 7, '2000-01-01', 500.00),
                        (5, 8, '2099-01-01', 100.00)
                    """
                )
            )
            session.connection().execute(
                text(
                    """
                    INSERT INTO cp_aplicacion_abonos (cuota_id, amount)
                    VALUES
                        (2, 250.00),
                        (3, 1000.00)
                    """
                )
            )
            session.commit()

            detalles = detalle_contrato(7, session)

            self.assertEqual([detalle.id for detalle in detalles], [4, 1, 2, 3])
            self.assertEqual(
                [detalle.estado for detalle in detalles],
                ["atrasada", "pendiente", "parcial", "liquidada"],
            )
            self.assertEqual(detalles[2].importe_pagado, Decimal("250"))
            self.assertEqual(detalles[2].saldo_pendiente, Decimal("750"))
            self.assertEqual(detalles[3].saldo_pendiente, Decimal("0"))

    def test_returns_empty_list_when_contract_has_no_installments(self):
        with Session(self.engine) as session:
            self.assertEqual(detalle_contrato(99, session), [])
