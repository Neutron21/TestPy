# fastapi
practica de fastapi con python

## Paginación de cotizaciones

El endpoint `GET /cotizaciones` recibe `skip` (registros que se omiten, desde `0`) y `limit` (registros por página, de `1` a `100`). Por ejemplo, para solicitar la segunda página de 10:

```http
GET /cotizaciones?id_user=42&nivel_user=2&skip=10&limit=10
Authorization: Bearer <token-de-Firebase>
```

Los niveles `2` y `3` incluyen las cotizaciones de usuarios subordinados; el nivel `4` consulta todas las cotizaciones y no requiere `id_user`; los demás niveles consultan solo las del `id_user` indicado. La respuesta contiene `total_count`, `total_pages`, `current_page`, `limit` y el arreglo `cotizaciones`.

El buscador `GET /cotizacion/buscar/` usa la misma paginación. Por ejemplo, agrega `skip=10&limit=10` a la URL con los filtros de búsqueda para obtener la segunda página de 10 resultados.

## Contratos de membresía

El CRUD de `membresias_contratos` está disponible en `/membresias-contratos`: `POST` crea, `GET` lista o consulta por ID, `PUT /{id}` reemplaza los datos y `DELETE /{id}` elimina. El ID se genera automáticamente; `created_at` y `updated_at` se asignan con la hora de Ciudad de México. `iva_rate` y `status` tienen por defecto `16.00` y `activo`.

El CRUD de `cuotas_acordadas` está disponible en `/cuotas-acordadas` con `POST`, `GET` (lista o por ID), `PUT /{id}` y `DELETE /{id}`. El ID se genera automáticamente y `created_at` se asigna con la hora de Ciudad de México; las actualizaciones conservan la fecha original de creación.


# El env se encuentra dentro de la carpeta cursoFastApi
# El comando a ejecutar para activar el entorno virtual es:
    'source ../ivan-venv/bin/activate'
    'source desarollo/bin/activate'
    'source venv314/bin/activate'
    'deactivate' para desactivar el venv

    .\ivan-venv\Scripts\Activate


# Una vez activado el env se procede a correr el proyecto
# El cual se encuntra en la carpeta 'project', con el siguiente comando:
    'fastapi dev'
# Si el archivo main esta dentro de una carpeta se pone la ruta
    'source desarollo/bin/activate'

# En caso de ser un proyecto nuevo debemos instalar fastapi y standard con el siguiente comando
    'pip install "fastapi[standard]"'
# Para crear el entorno virutal se hace asi:
    'python3 -m venv' {{nombre del ambiente}} {{ruta}}
# La ruta es en caso de que no estemos en la carpeta donde queremos crear el entorno virtual
# El comando quedaria de la siguiente forma:
    'python3 -m venv ivan-venv cursoPython'
    
# Estructura del proyecto
    cursoFastApi/
    │── app/
    │   │── __init__.py      # <- Asegúrate de que este archivo exista
    │   │── main.py          # <- Aquí se importa `models`
    │   │── models.py        # <- Debe estar en la misma carpeta que `main.py`
    │   │── routers/
    │── venv/                # <- Entorno virtual
    │── requirements.txt
    │── .env                 # <- No subir a Git

# Comando uvicorn, en ocasiones al agregar dependencias nuevas hay que recargar de nuevo el proyecto con uvicorn
# este debe hacerse con el venv activo y en la carpeta que contenga la carpeta app
