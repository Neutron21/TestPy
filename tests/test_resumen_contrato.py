import unittest
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import create_engine, text
from sqlmodel import Session

from app.routers.cp_membresias_contratos import resumen_contrato


def sqlite_greatest(*values):
    if any(value is None for value in values):
        return None
    return max(values)


def sqlite_least(*values):
    if any(value is None for value in values):
        return None
    return min(values)


class ResumenContratoTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        with self.engine.connect() as connection:
            connection.connection.driver_connection.create_function(
                "GREATEST", -1, sqlite_greatest
            )
            connection.connection.driver_connection.create_function(
                "LEAST", -1, sqlite_least
            )
            connection.exec_driver_sql(
                """
                CREATE TABLE cp_contrato_membresia (
                    id INTEGER PRIMARY KEY,
                    total_amount NUMERIC NOT NULL
                )
                """
            )
            connection.exec_driver_sql(
                """
                CREATE TABLE cp_abonos_reales (
                    id INTEGER PRIMARY KEY,
                    contract_id INTEGER NOT NULL,
                    amount NUMERIC NOT NULL,
                    status TEXT NOT NULL
                )
                """
            )
            connection.exec_driver_sql(
                """
                CREATE TABLE cp_aplicacion_abonos (
                    id INTEGER PRIMARY KEY,
                    abono_id INTEGER NOT NULL,
                    amount NUMERIC NOT NULL
                )
                """
            )

    def tearDown(self):
        self.engine.dispose()

    def test_calculates_balances_and_excludes_cancelled_payments(self):
        with Session(self.engine) as session:
            session.connection().execute(
                text(
                    "INSERT INTO cp_contrato_membresia (id, total_amount) "
                    "VALUES (1, 1000.00)"
                )
            )
            session.connection().execute(
                text(
                    """
                    INSERT INTO cp_abonos_reales (id, contract_id, amount, status)
                    VALUES
                        (10, 1, 1200.00, 'activo'),
                        (11, 1, 500.00, 'cancelado')
                    """
                )
            )
            session.connection().execute(
                text(
                    """
                    INSERT INTO cp_aplicacion_abonos (abono_id, amount)
                    VALUES (10, 900.00), (11, 500.00)
                    """
                )
            )
            session.commit()

            resumen = resumen_contrato(1, session)

            self.assertEqual(resumen.total_contratado, Decimal("1000"))
            self.assertEqual(resumen.total_abonado, Decimal("1200"))
            self.assertEqual(resumen.saldo_pendiente, Decimal("0"))
            self.assertEqual(resumen.saldo_a_favor, Decimal("300"))
            self.assertEqual(resumen.porcentaje_pagado, Decimal("100"))

    def test_zero_contract_amount_returns_null_percentage(self):
        with Session(self.engine) as session:
            session.connection().execute(
                text(
                    "INSERT INTO cp_contrato_membresia (id, total_amount) "
                    "VALUES (2, 0)"
                )
            )
            session.commit()

            resumen = resumen_contrato(2, session)

            self.assertIsNone(resumen.porcentaje_pagado)

    def test_missing_contract_returns_404(self):
        with Session(self.engine) as session:
            with self.assertRaises(HTTPException) as error:
                resumen_contrato(99, session)

            self.assertEqual(error.exception.status_code, 404)
