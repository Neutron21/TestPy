import unittest

from fastapi import HTTPException
from sqlalchemy import create_engine, text
from sqlmodel import Session

from app.routers.cotizacion import (
    buscador_cotizaciones,
    obtener_cotizaciones_por_usuario,
)


class CotizacionesPaginationTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        with self.engine.begin() as connection:
            connection.execute(
                text("CREATE TABLE usuarios (id INTEGER PRIMARY KEY, id_superior INTEGER)")
            )
            connection.execute(
                text(
                    "CREATE TABLE cotizacion "
                    "(id_cotizacion INTEGER PRIMARY KEY, id_user INTEGER, timestamp DATETIME, "
                    "estatus INTEGER, id_financiera INTEGER, broker INTEGER, id_usuario TEXT, "
                    "nombre TEXT, rfc TEXT, producto INTEGER)"
                )
            )
            connection.execute(
                text(
                    "CREATE TABLE productos "
                    "(id INTEGER PRIMARY KEY, nombre TEXT, id_categoria INTEGER)"
                )
            )
            connection.execute(
                text("CREATE TABLE categorias (id INTEGER PRIMARY KEY, nombre TEXT)")
            )
            connection.execute(
                text(
                    "CREATE TABLE comentarios "
                    "(id_comentario INTEGER PRIMARY KEY, id_cotizacion INTEGER, "
                    "comentarios TEXT, timestamp DATETIME)"
                )
            )
            connection.execute(
                text("INSERT INTO usuarios (id, id_superior) VALUES (1, NULL), (2, 1)")
            )
            connection.execute(
                text(
                    "INSERT INTO cotizacion "
                    "(id_cotizacion, id_user, timestamp, estatus, id_financiera, broker, "
                    "id_usuario, nombre, rfc, producto) VALUES "
                    "(1, 1, '2026-12-23 10:00:00', 1, 1, 1, 'usr1', 'Cliente A', 'RFC1', 1), "
                    "(2, 2, '2026-12-23 11:00:00', 1, 1, 1, 'usr2', 'Cliente B', 'RFC2', 1), "
                    "(3, 2, '2026-12-23 12:00:00', 1, 1, 1, 'usr3', 'Cliente C', 'RFC3', 1)"
                )
            )
            connection.execute(
                text("INSERT INTO categorias (id, nombre) VALUES (1, 'Crédito')")
            )
            connection.execute(
                text(
                    "INSERT INTO productos (id, nombre, id_categoria) "
                    "VALUES (1, 'Producto de prueba', 1)"
                )
            )
            connection.execute(
                text(
                    "INSERT INTO comentarios VALUES "
                    "(1, 2, 'anterior', '2026-12-23 11:30:00'), "
                    "(2, 2, 'más reciente', '2026-12-23 11:45:00')"
                )
            )

    def tearDown(self):
        self.engine.dispose()

    async def test_paginates_subordinates_and_returns_latest_comment(self):
        with Session(self.engine) as session:
            response = await obtener_cotizaciones_por_usuario(
                session, id_user=1, nivel_user=2, skip=1, limit=1
            )

        self.assertEqual(response.total_count, 3)
        self.assertEqual(response.total_pages, 3)
        self.assertEqual(response.current_page, 2)
        self.assertEqual(response.cotizaciones[0]["id_cotizacion"], 2)
        self.assertEqual(response.cotizaciones[0]["texto_comentario"], "más reciente")

    async def test_scopes_regular_user_and_allows_admin_without_user_id(self):
        with Session(self.engine) as session:
            own_cotizaciones = await obtener_cotizaciones_por_usuario(
                session, id_user=1, nivel_user=1, skip=0, limit=10
            )
            todas_cotizaciones = await obtener_cotizaciones_por_usuario(
                session, id_user=None, nivel_user=4, skip=0, limit=10
            )

        self.assertEqual(own_cotizaciones.total_count, 1)
        self.assertEqual(todas_cotizaciones.total_count, 3)

    async def test_requires_user_id_for_non_admin(self):
        with Session(self.engine) as session:
            with self.assertRaises(HTTPException) as error:
                await obtener_cotizaciones_por_usuario(
                    session, id_user=None, nivel_user=1, skip=0, limit=10
                )

        self.assertEqual(error.exception.status_code, 422)

    async def test_search_paginates_after_applying_user_and_search_filters(self):
        with Session(self.engine) as session:
            response = await buscador_cotizaciones(
                session,
                estatus=1,
                fin=None,
                broker=None,
                idUser=None,
                folioUserRfc="Cliente",
                fechaDesde=None,
                fechaHasta=None,
                categoria=None,
                idCategoria=None,
                user=1,
                rol="b",
                skip=1,
                limit=1,
            )

        self.assertEqual(response.total_count, 3)
        self.assertEqual(response.total_pages, 3)
        self.assertEqual(response.current_page, 2)
        self.assertEqual(response.cotizaciones[0]["id_cotizacion"], 2)
        self.assertEqual(
            response.cotizaciones[0]["producto_nombre"], "Producto de prueba"
        )
