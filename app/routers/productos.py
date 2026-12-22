from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import col, select

from app.db import SessionDep
from app.models import (
    Categorias,
    Financieras,
    ProductoControlDTO,
    ProductoParametros,
    ProductoResponse,
    ProductoUpdateDTO,
    Productos,
    ProductosDTO,
    ProductosTipoPersonaDTO,
    SubCategorias,
    Tp_producto_checklist,
)

router = APIRouter(tags=["Productos"])


@router.get("/subcategorias", response_model=list[SubCategorias])
async def list_subcategorias(
    session: SessionDep,
    id_categoria: int | None = Query(default=None, description="Filtra por categoría"),
):
    query = select(SubCategorias)
    if id_categoria is not None:
        query = query.where(SubCategorias.id_categoria == id_categoria)
    query = query.order_by(SubCategorias.nombre)
    return session.exec(query).all()


@router.get("/productos/buscar", response_model=list[ProductoControlDTO])
async def buscar_productos(
    session: SessionDep,
    nombre: str | None = Query(default=None, description="Busca coincidencia en el nombre"),
    id_categoria: int | None = Query(default=None, description="Filtra por categoría"),
    id_subCategoria: int | None = Query(default=None, description="Filtra por subcategoría"),
    institucion_id: int | None = Query(default=None, description="Filtra por financiera/institución"),
    financiera: str | None = Query(default=None, description="Busca por nombre de financiera"),
    visible: bool | None = Query(default=None, description="True=activos, False=inactivos"),
):
    query = (
        select(Productos, Financieras.nombre.label("financiera_nombre"))
        .outerjoin(Financieras, Productos.institucion_id == Financieras.id)
    )

    if nombre and nombre.strip():
        query = query.where(col(Productos.nombre).ilike(f"%{nombre.strip()}%"))
    if id_categoria is not None:
        query = query.where(Productos.id_categoria == id_categoria)
    if id_subCategoria is not None:
        query = query.where(Productos.id_subCategoria == id_subCategoria)
    if institucion_id is not None:
        query = query.where(Productos.institucion_id == institucion_id)
    if financiera and financiera.strip():
        query = query.where(col(Financieras.nombre).ilike(f"%{financiera.strip()}%"))
    if visible is not None:
        query = query.where(Productos.visible == visible)

    query = query.order_by(Productos.nombre)
    rows = session.exec(query).all()

    return [
        ProductoControlDTO(
            id=producto.id,
            nombre=producto.nombre,
            financiera=financiera_nombre,
            institucion_id=producto.institucion_id,
            id_categoria=producto.id_categoria,
            id_subCategoria=producto.id_subCategoria,
            plazo=producto.plazo,
            visible=producto.visible,
        )
        for producto, financiera_nombre in rows
    ]


@router.get("/productos/porSector/{financiera_id}")
async def get_productos_por_sector(financiera_id: int, session: SessionDep):
    query = (
        select(Productos)
        .where((Productos.institucion_id == financiera_id) & (Productos.visible == True))
        .order_by(Productos.nombre)
    )
    productos_db = session.exec(query).all()

    agrupados = {
        "autos": [],
        "motos": [],
        "flotillas": [],
        "hogar": [],
    }

    for producto in productos_db:
        tipos = session.exec(
            select(Tp_producto_checklist.tipo_persona)
            .where(Tp_producto_checklist.producto_id == producto.id)
            .distinct()
        ).all()

        dto = ProductosTipoPersonaDTO(
            id=producto.id,
            nombre=producto.nombre,
            checklist=producto.checklist,
            ch_viabilidad=producto.ch_viabilidad,
            institucion_id=producto.institucion_id,
            tipo_persona=tipos,
            id_categoria=producto.id_categoria,
            id_subCategoria=producto.id_subCategoria,
        )

        cat = producto.id_categoria
        if cat == 1:
            agrupados["autos"].append(dto)
        elif cat == 2:
            agrupados["motos"].append(dto)
        elif cat == 3:
            agrupados["flotillas"].append(dto)
        elif cat == 4:
            agrupados["hogar"].append(dto)
        else:
            agrupados["autos"].append(dto)

    return agrupados


@router.post("/producto", response_model=ProductoControlDTO, status_code=status.HTTP_201_CREATED)
async def create_producto(producto_data: ProductosDTO, session: SessionDep):
    if producto_data.institucion_id is not None:
        financiera = session.get(Financieras, producto_data.institucion_id)
        if not financiera:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="La financiera indicada no existe",
            )

    if producto_data.id_categoria is not None:
        categoria = session.get(Categorias, producto_data.id_categoria)
        if not categoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="La categoría indicada no existe",
            )

    if producto_data.id_subCategoria is not None:
        subcategoria = session.get(SubCategorias, producto_data.id_subCategoria)
        if not subcategoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="La subcategoría indicada no existe",
            )
        if (
            producto_data.id_categoria is not None
            and subcategoria.id_categoria != producto_data.id_categoria
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La subcategoría no pertenece a la categoría seleccionada",
            )

    producto = Productos.model_validate(producto_data.model_dump())
    producto.checklist = ""
    producto.ch_viabilidad = ""
    if producto.visible is None:
        producto.visible = True

    try:
        session.add(producto)
        session.commit()
        session.refresh(producto)
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se pudo crear el producto por restricciones de integridad",
        )

    financiera_nombre = None
    if producto.institucion_id is not None:
        financiera = session.get(Financieras, producto.institucion_id)
        if financiera:
            financiera_nombre = financiera.nombre

    return ProductoControlDTO(
        id=producto.id,
        nombre=producto.nombre,
        financiera=financiera_nombre,
        institucion_id=producto.institucion_id,
        id_categoria=producto.id_categoria,
        id_subCategoria=producto.id_subCategoria,
        plazo=producto.plazo,
        visible=producto.visible,
    )


@router.get("/productos", response_model=list[Productos])
async def list_productos(session: SessionDep):
    query = select(Productos)
    return session.exec(query).all()


@router.get("/producto/{producto_id}", response_model=Productos)
async def get_producto_by_id(producto_id: int, session: SessionDep):
    producto_db = session.get(Productos, producto_id)
    if not producto_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No existe el Producto",
        )
    return producto_db


@router.delete("/producto/{producto_id}")
async def delete_producto(
    producto_id: int,
    session: SessionDep,
    hard: bool = Query(
        default=False,
        description="False = oculta el producto (visible=False). True = elimina el registro de la BD",
    ),
):
    producto = session.get(Productos, producto_id)
    if not producto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No existe el Producto",
        )

    if not hard:
        producto.visible = False
        session.add(producto)
        session.commit()
        session.refresh(producto)
        return {
            "message": "Producto desactivado correctamente",
            "id": producto.id,
            "visible": producto.visible,
        }

    try:
        session.delete(producto)
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se puede eliminar físicamente porque tiene registros relacionados",
        )

    return {"message": "Producto eliminado permanentemente", "id": producto_id}


@router.get("/productosByFin/{financiera_id}", response_model=list[Productos])
async def get_producto_by_financiera(financiera_id: int, session: SessionDep):
    query = select(Productos).where(Productos.institucion_id == financiera_id)
    return session.exec(query).all()


@router.get("/producto_detalle/{id_producto}", response_model=ProductoResponse)
async def get_producto(id_producto: int, session: SessionDep):
    producto = session.get(Productos, id_producto)
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    parametros = session.exec(
        select(ProductoParametros)
        .where(ProductoParametros.id_producto == id_producto)
        .order_by(ProductoParametros.orden)
    ).all()

    return ProductoResponse(
        id=producto.id,
        nombre=producto.nombre,
        parametros=parametros,
    )


@router.get("/productos/tipoPersona/{financiera_id}", response_model=list[ProductosTipoPersonaDTO])
async def get_producto_by_financiera_tipo_persona(financiera_id: int, session: SessionDep):
    query = (
        select(Productos)
        .where((Productos.institucion_id == financiera_id) & (Productos.visible == True))
        .order_by(Productos.nombre)
    )
    productos_db = session.exec(query).all()

    productos_con_tipo_persona = []

    for producto in productos_db:
        tipos = session.exec(
            select(Tp_producto_checklist.tipo_persona)
            .where(Tp_producto_checklist.producto_id == producto.id)
            .distinct()
        ).all()

        dto = ProductosTipoPersonaDTO(
            id=producto.id,
            nombre=producto.nombre,
            checklist=producto.checklist,
            ch_viabilidad=producto.ch_viabilidad,
            institucion_id=producto.institucion_id,
            tipo_persona=tipos,
            id_categoria=producto.id_categoria,
            id_subCategoria=producto.id_subCategoria,
        )

        productos_con_tipo_persona.append(dto)

    return productos_con_tipo_persona


@router.get("/producto/{producto_id}/plazos")
async def obtener_plazos(producto_id: int, session: SessionDep):
    producto = session.get(Productos, producto_id)

    if not producto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Producto no encontrado",
        )

    if not producto.plazo:
        return {"plazos": []}

    raw_plazos = producto.plazo.split(",")
    return {"plazos": raw_plazos}


@router.get("/productos/inactivos/financiera-44", response_model=list[Productos])
async def get_productos_inactivos_financiera_44(session: SessionDep):
    query = (
        select(Productos)
        .where(
            (Productos.institucion_id == 44)
            & ((Productos.visible == 0) | (Productos.visible == False))
        )
        .order_by(Productos.nombre)
    )
    return session.exec(query).all()


@router.put("/producto/{producto_id}", response_model=ProductoControlDTO)
async def update_producto(
    producto_id: int,
    producto_data: ProductoUpdateDTO,
    session: SessionDep,
):
    producto = session.get(Productos, producto_id)
    if not producto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No existe el Producto",
        )

    updates = producto_data.model_dump(exclude_unset=True)

    if "institucion_id" in updates and updates["institucion_id"] is not None:
        financiera = session.get(Financieras, updates["institucion_id"])
        if not financiera:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="La financiera indicada no existe",
            )

    nueva_categoria = updates.get("id_categoria", producto.id_categoria)
    nueva_subcategoria = updates.get("id_subCategoria", producto.id_subCategoria)

    if "id_categoria" in updates and updates["id_categoria"] is not None:
        categoria = session.get(Categorias, updates["id_categoria"])
        if not categoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="La categoría indicada no existe",
            )

    if "id_subCategoria" in updates and updates["id_subCategoria"] is not None:
        subcategoria = session.get(SubCategorias, updates["id_subCategoria"])
        if not subcategoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="La subcategoría indicada no existe",
            )
        if nueva_categoria is not None and subcategoria.id_categoria != nueva_categoria:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La subcategoría no pertenece a la categoría seleccionada",
            )
    elif "id_categoria" in updates and nueva_subcategoria is not None:
        subcategoria = session.get(SubCategorias, nueva_subcategoria)
        if subcategoria and nueva_categoria is not None and subcategoria.id_categoria != nueva_categoria:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La subcategoría no pertenece a la categoría seleccionada",
            )

    for campo, valor in updates.items():
        setattr(producto, campo, valor)

    try:
        session.add(producto)
        session.commit()
        session.refresh(producto)
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se pudo actualizar el producto por restricciones de integridad",
        )

    financiera_nombre = None
    if producto.institucion_id is not None:
        financiera = session.get(Financieras, producto.institucion_id)
        if financiera:
            financiera_nombre = financiera.nombre

    return ProductoControlDTO(
        id=producto.id,
        nombre=producto.nombre,
        financiera=financiera_nombre,
        institucion_id=producto.institucion_id,
        id_categoria=producto.id_categoria,
        id_subCategoria=producto.id_subCategoria,
        plazo=producto.plazo,
        visible=producto.visible,
    )