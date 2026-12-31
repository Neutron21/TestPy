from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any, List, Literal, Optional
from zoneinfo import ZoneInfo
from pydantic import BaseModel, EmailStr, condecimal, model_validator
from sqlmodel import DECIMAL, SQLModel, Field
from sqlalchemy import Column, DateTime, Enum as SQLAlchemyEnum
from sqlalchemy import func
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy import Integer
from app.db import engine

Decimal_7_5 = condecimal(max_digits=15, decimal_places=5)
# Una buena práctica en arquitecturas limpias es usar ORM para la capa de acceso a datos y DTO
# para la comunicación con la API, evitando exponer modelos de la base de datos directamente. 🚀
def mexico_timestamp():
    return datetime.now(ZoneInfo("America/Mexico_City"))
# MODELOS OFICIALES
class TipoFinEnum(str, Enum):
    LIGA = "L"
    MAIL = "M" 

class FinancierasDTO(SQLModel):
    id: int = Field(primary_key=True)
    nombre: str = Field(default=None)
    tipo: str = Field(min_length=1, max_length=1)
    fase: int = Field(default=None)
    img: str = Field(default=None)
    id_membresia: int = Field(foreign_key="membresias.id")
    liga_carpeta: str = Field(default=None)
    url: str = Field (default=None)


class Financieras(FinancierasDTO,table=True):
        pass
        id: int | None = Field(default=None,primary_key=True)


class ProductosDTO(SQLModel):
    nombre: str = Field(default=None)
    # checklist: str = Field(default=None)
    # ch_viabilidad: str = Field(default=None)
    institucion_id: int = Field(foreign_key="financieras.id")
    id_categoria: int = Field(foreign_key="categorias.id")
    id_subCategoria: int = Field(foreign_key="subCategorias.id")
    plazo: str | None = Field(default=None)
    visible: bool | None = Field(default=None)

 
class ProductoFormatoTipoPersona(SQLModel, table=True):
    __tablename__ = "producto_formato_tipo_persona"
    id: int | None = Field(default=None, primary_key=True)  
    producto_id: int = Field(foreign_key="producto.id")
    formato_id: int = Field(foreign_key="formato.id")
    tipo_persona: str = Field(primary_key=True)

class UsuarioDTO(BaseModel):
    nombre: str
    email: str
    rfc: Optional[str] = None
    rol: str
    membresia: Optional[int] = None
    id_broker: Optional[int] = None
    id_sede: Optional[int] = None
    celular: Optional[str] = None
    nivel: Optional[int] = None
    id_financiera: Optional[int] = None
    id_superior: Optional[int] = None   
    f_ultimo_pago: Optional[date] = None


class UsuarioUpdate(BaseModel):
    nombre: Optional[str] = None
    email: Optional[str] = None
    rfc: Optional[str] = None
    rol: Optional[str] = None
    membresia: Optional[int] = None
    id_broker: Optional[int] = None
    id_sede: Optional[int] = None
    celular: Optional[str] = None
    f_ultimo_pago: Optional[date] = None
    

class Usuarios(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    nombre: str
    email: str
    rol: str
    rfc: str
    membresia: Optional[int] = Field(default=None, foreign_key="membresias.id")
    id_broker: Optional[int] = Field(default=None, foreign_key="brokers.id")
    id_sede: Optional[int] = Field(default=None, foreign_key="sedes.id")
    celular: Optional[str] = None
    nivel: Optional[int] = None
    id_financiera: Optional[int] = Field(default=None, foreign_key="financieras.id")
    id_superior: Optional[int] = Field(default=None, foreign_key="usuarios.id")
    created_at: datetime = Field(
    default_factory=lambda: datetime.now(ZoneInfo("America/Mexico_City"))
    )
    comisiones: str 
    f_ultimo_pago: Optional[date] = Field(
    default_factory=lambda: datetime.now(ZoneInfo("America/Mexico_City"))
    )

class UsuarioSimple(BaseModel):
    id: int
    nombre: str
    
class UsuarioResponse(SQLModel):
    id: int
    nombre: str
    email: str
    rol: str
    membresia: Optional[int]
    id_broker: Optional[int]
    id_sede: Optional[int]
    celular: Optional[str]
    nivel: Optional[int]
    id_financiera: Optional[int]
    id_superior: Optional[int]
    created_at: Optional[datetime]
    



class Formatos (SQLModel, table=True):
    id: int = Field(primary_key=True)
    nombre: str = Field(default=None)
    financiera_id: int = Field(foreign_key="financiera.id")

class Producto_formato(SQLModel, table=True):
    producto_id: int = Field(foreign_key="producto.id", primary_key=True)
    formato_id: int = Field(foreign_key="formato.id", primary_key=True)  

class Estatus_tramites(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    name: str = Field(default=None)

class Documentos(SQLModel, table=True):
    id: int = Field(primary_key=True)
    id_producto: int = Field(foreign_key="producto.id")
    tipo_persona: str
    nombre: str
    desc: str
    responsable: str

class Viabilidad(SQLModel, table=True):
    id: int = Field(primary_key=True)
    id_producto: int = Field(foreign_key="producto.id")  # ← ya NO lleva primary_key=True
    tipo_persona: str
    nombre: str   
    desc: str
    responsable: str

class CotizacionDTO(SQLModel):
    id_usuario: str = Field(max_length=100, nullable=False)
    id_user: int = Field(nullable=False) 
    id_financiera: int = Field(nullable=False)
    producto: int = Field(nullable=False)
    tipo_persona: str = Field(nullable=False)  
    nombre: str = Field(max_length=100, nullable=False)
    rfc: str = Field(max_length=100, nullable=False)
    plazo: Optional[str] = Field(default="0", max_length=100, nullable=True)
    edad: Optional[int] = Field(default=0, nullable=True)
    monto: int = Field(nullable=False)  
    ingresos: Optional[int] = Field(default=0, nullable=True)
    estatus: int = Field(nullable=False) 
    antiguedad_empresa: Optional[int] = Field(default=0, nullable=True)
    OpCliente: Optional[str] = Field(default="N/A", max_length=250, nullable=True)
    broker: int = Field(default=None, nullable=True)
    sede: Optional[int] = Field(default=None, nullable=True)
    destinoCredito: str = Field(max_length=250, nullable=False)
    custom_prod: Optional[str] = Field(default=None, nullable=True)
    fecha_pago: Optional[date] = Field(default=None, nullable=True)
    




class Cotizacion (CotizacionDTO, table=True ):   
    pass 
    timestamp: datetime | None = Field(default_factory=mexico_timestamp, nullable=False)
    id_cotizacion: int | None = Field(default=None, primary_key=True, nullable=False)
    id_user: int = Field(foreign_key="usuarios.id", nullable=False)
    fecha_pago: Optional[date] = Field(default=None)
  
    
class CotizacionResponse(CotizacionDTO):
    id_cotizacion: int
    timestamp: datetime
    ultimo_comentario: Optional[datetime] = None    

class PaginatedCotizacionesResponse(BaseModel):
    total_count: int
    total_pages: int
    current_page: int
    limit: int
    cotizaciones: list[dict[str, Any]]


class ComentariosDTO(SQLModel):
    id_cotizacion: int = Field(default=None, foreign_key="cotizacion.id_cotizacion")
    id_usuario: str = Field(default=None)
    comentarios: str = Field(default=None)

class Comentarios(ComentariosDTO, table=True):
    pass
    id_comentario: Optional[int] | None = Field(primary_key=True)
    timestamp: datetime = Field(default_factory=mexico_timestamp, nullable=False) 
    visible: bool = Field(default=True)   

class FechaPagoDTO(BaseModel):
    id_cotizacion: int
    fecha_pago: date

class CorreosPagos(SQLModel, table=True):
    __tablename__ = "correos_pagos"

    id: Optional[int] = Field(default=None, primary_key=True)
    id_financiera: int = Field(foreign_key="financieras.id", index=True)

    nombre_contacto: str
    telefono: int
    correo: str    
    visible: bool = Field(default=True)

class CorreosDTO(SQLModel):
    id_financiera: int
    correo: str
    nombre: str
    v_comercial: bool = True
    v_mail: bool = True
    telefono: str | None = None
    categoria_id: int
    categoria_id: int | None = Field(default=None, foreign_key="categorias.id")  


class Correos(CorreosDTO, table=True):
    id_correo: int | None = Field(
        default=None,
        primary_key=True

    )
 
class ReqMail(BaseModel):
    isNew:  bool
    numCotizacion: int

class ReqMailComentarioDir(BaseModel):
    idCotizacion: int
    message: str

class BodyMail(BaseModel):
    OpCliente: str
    brokerName: str
    cliente: str
    emailUser: EmailStr
    ifName: str
    isNew:  bool
    listaMails: list[str]
    monto: str
    numCotizacion: int
    productoName: str
    rfc: str
    sedeName: str
    # update: int
    userName: str
    cotizacionB64: Optional[str] = None
    ingresos: str
    tipoPersona: str
    antiguedadEmpresa: int
    edad: int
    plazo: str
    celular: Optional[str] = None
    destinoCredito: str

class EstatusUpdate(BaseModel):
    estatus: int
    id_cotizacion: int

class MontoUpdate(BaseModel):
    monto: float
    id_cotizacion: int


class Sedes(SQLModel, table=True):
    id: int = Field(primary_key=True)
    nombre: str = Field(default=None)

class Tp_producto_checklist(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True, nullable=False)
    producto_id: int = Field(foreign_key="productos.id")
    tipo_persona: str = Field(default=None)
    checklist: str = Field(default=None)
    ch_viabilidad: str = Field(default=None)

class ChecklistResponse(SQLModel):
    producto_id: int
    tipo_persona: str
    checklist: str
    ch_viabilidad: str
    id_categoria: int
    id_subCategoria: int

class MontoUpdateDTO(BaseModel):
    id_cotizacion: int
    monto: float

class Brokers(SQLModel, table=True):
    __tablename__ = "brokers"
    __table_args__ = {"extend_existing": True} 
    id: int = Field(default=None, primary_key=True)
    nombre: str

class Proceso(SQLModel, table=True):
    __tablename__ = "procesos"
    id: int = Field(default=None, primary_key=True)
    step: str
    descripcion: str
    id_financiera: int = Field(foreign_key="financieras.id")
    id_categoria: int = Field(foreign_key="categorias.id")
    id_subcategoria: int = Field(foreign_key="subCategorias.id")

class Membresias(SQLModel, table=True):
     id: int = Field(default=None, primary_key=True)
     nombre: str


class MembresiaContratoConcept(str, Enum):
    INSCRIPCION = "inscripcion"
    RENOVACION = "renovacion"


class MembresiaContratoStatus(str, Enum):
    ACTIVO = "activo"
    LIQUIDADO = "liquidado"
    VENCIDO = "vencido"
    CANCELADO = "cancelado"


Decimal_12_2 = condecimal(max_digits=12, decimal_places=2)
Decimal_5_2 = condecimal(max_digits=5, decimal_places=2)


class MembresiaContratoBase(SQLModel):
    user_id: int
    id_membresia: int
    concept: MembresiaContratoConcept = Field(
        sa_type=SQLAlchemyEnum(
            MembresiaContratoConcept,
            values_callable=lambda enum_type: [item.value for item in enum_type],
            # name="membresia_contrato_concept",
        )
    )
    amount: Decimal_12_2 = Field(sa_type=DECIMAL(12, 2))  # type: ignore
    iva_rate: Decimal_5_2 = Field(default=Decimal("16.00"), sa_type=DECIMAL(5, 2))  # type: ignore
    iva_amount: Decimal_12_2 = Field(sa_type=DECIMAL(12, 2))  # type: ignore
    total_amount: Decimal_12_2 = Field(sa_type=DECIMAL(12, 2))  # type: ignore
    start_date: date
    end_date: date
    status: MembresiaContratoStatus = Field(
        default=MembresiaContratoStatus.ACTIVO,
        sa_type=SQLAlchemyEnum(
            MembresiaContratoStatus,
            values_callable=lambda enum_type: [item.value for item in enum_type],
            # name="membresia_contrato_status",
        ),
    )


class MembresiaContratoCreate(MembresiaContratoBase):
    pass
    @model_validator(mode="after")
    def validar_fechas(self):
        if self.end_date < self.start_date:
            raise ValueError(
                "La fecha de finalización no puede ser "
                "anterior a la fecha de inicio."
            )

        return self

class MembresiaContrato(MembresiaContratoBase, table=True):
    __tablename__ = "cp_contrato_membresia"

    id: int | None = Field(
        default=None,
        primary_key=True,
        sa_type=BIGINT(unsigned=True).with_variant(Integer(), "sqlite"),
    )
    created_at: datetime = Field(default_factory=mexico_timestamp, nullable=False)
    updated_at: datetime = Field(
        default_factory=mexico_timestamp,
        nullable=False,
        sa_column_kwargs={"onupdate": mexico_timestamp},
    )


class ResumenContrato(SQLModel):
    contract_id: int
    total_contratado: Decimal
    total_abonado: Decimal
    saldo_pendiente: Decimal
    saldo_a_favor: Decimal
    porcentaje_pagado: Decimal | None


class DetalleContrato(SQLModel):
    id: int
    contract_id: int
    due_date: date
    importe_programado: Decimal
    importe_pagado: Decimal
    saldo_pendiente: Decimal
    estado: Literal["liquidada", "parcial", "atrasada", "pendiente"]


class CuotaAcordadaBase(SQLModel):
    contract_id: int = Field(
        sa_type=BIGINT(unsigned=True).with_variant(Integer(), "sqlite")
    )
    due_date: date
    amount: Decimal_12_2 = Field(sa_type=DECIMAL(12, 2))  # type: ignore


class CuotaAcordadaCreate(CuotaAcordadaBase):
    pass


class CuotaAcordada(CuotaAcordadaBase, table=True):
    __tablename__ = "cp_cuotas_acordadas"

    id: int | None = Field(
        default=None,
        primary_key=True,
        sa_type=BIGINT(unsigned=True).with_variant(Integer(), "sqlite"),
    )
    created_at: datetime = Field(default_factory=mexico_timestamp, nullable=False)


class CpAbonoRealMethod(str, Enum):
    TRANSFERENCIA = "transferencia"
    EFECTIVO = "efectivo"
    DEPOSITO = "deposito"
    OTRO = "otro"


class CpAbonoRealStatus(str, Enum):
    ACTIVO = "activo"
    CANCELADO = "cancelado"


class CpAbonoRealBase(SQLModel):
    contract_id: int = Field(
        sa_type=BIGINT(unsigned=True).with_variant(Integer(), "sqlite")
    )
    paid_date: datetime
    amount: Decimal_12_2 = Field(sa_type=DECIMAL(12, 2))  # type: ignore
    method: CpAbonoRealMethod = Field(
        sa_type=SQLAlchemyEnum(
            CpAbonoRealMethod,
            values_callable=lambda enum_type: [item.value for item in enum_type],
            # name="cp_abono_real_method",
        )
    )
    reference: str | None = Field(default=None, max_length=150)
    status: CpAbonoRealStatus = Field(
        default=CpAbonoRealStatus.ACTIVO,
        sa_type=SQLAlchemyEnum(
            CpAbonoRealStatus,
            values_callable=lambda enum_type: [item.value for item in enum_type],
            # name="cp_abono_real_status",
        ),
    )
    id_user_register: int
    cancelled_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    cancellation_reason: str | None = Field(default=None, max_length=255)


class CpAbonoRealCreate(CpAbonoRealBase):
    pass


class CpAbonoReal(CpAbonoRealBase, table=True):
    __tablename__ = "cp_abonos_reales"

    id: int | None = Field(
        default=None,
        primary_key=True,
        sa_type=BIGINT(unsigned=True).with_variant(Integer(), "sqlite"),
    )
    created_at: datetime = Field(
        default_factory=mexico_timestamp,
        nullable=False,
        sa_column_kwargs={"server_default": func.current_timestamp()},
    )


class CpAplicacionAbonoBase(SQLModel):
    abono_id: int = Field(
        sa_type=BIGINT(unsigned=True).with_variant(Integer(), "sqlite")
    )
    cuota_id: int = Field(
        sa_type=BIGINT(unsigned=True).with_variant(Integer(), "sqlite")
    )
    amount: Decimal_12_2 = Field(sa_type=DECIMAL(12, 2))  # type: ignore
    id_user_register: int


class CpAplicacionAbonoCreate(CpAplicacionAbonoBase):
    pass


class CpAplicacionAbono(CpAplicacionAbonoBase, table=True):
    __tablename__ = "cp_aplicacion_abonos"

    id: int | None = Field(
        default=None,
        primary_key=True,
        sa_type=BIGINT(unsigned=True).with_variant(Integer(), "sqlite"),
    )
    created_at: datetime = Field(
        default_factory=mexico_timestamp,
        nullable=False,
        sa_column_kwargs={"server_default": func.current_timestamp()},
    )


class Utms(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    id_usuario: Optional[int] = Field(default=None, foreign_key="usuarios.id")
    id_financiera: int = Field(foreign_key="financieras.id")
    tipo_persona: Optional[str] = None
    url: str

class UtmsCreate(SQLModel):
    id_usuario: Optional[int] = None
    id_financiera: int
    tipo_persona: Optional[str] = None
    url: str
    token: str


class utils(BaseModel):
    numeros: List[int]


class ProductoParametros(SQLModel, table=True):
    __tablename__ = "producto_desc"

    id: int | None = Field(default=None, primary_key=True)
    id_producto: int = Field(foreign_key="productos.id")

    param: str
    value: str
    orden: int


class ParametroResponse(BaseModel):
    param: str
    value: str
    orden: int

    class Config:
        from_attributes = True

class ProductoResponse(BaseModel):
    id: int
    nombre: str
    parametros: list[ParametroResponse]

    class Config:
        from_attributes = True

class ProductosTipoPersonaDTO(ProductosDTO):
    id: int
    tipo_persona: List[str] = Field(default_factory=list)
    id_categoria: Optional[int] = None       
    id_subCategoria: Optional[int] = None   
    checklist: Optional[str] = None
    ch_viabilidad: Optional[str] = None

class Productos(ProductosDTO, table=True):
    id: int | None = Field(default=None, primary_key=True)
    checklist: str = Field(default="")
    ch_viabilidad: str = Field(default="")
    plazo: Optional[str] = None
    visible: bool = Field(default=True)


class Pagos(SQLModel, table=True):

    id: int = Field(primary_key=True)
    id_financiera: Optional[int] = Field(default=None, foreign_key="financieras.id")
    regla:  str

    id_producto: Optional[int] = Field(foreign_key="productos.id")
    m_max: Optional[int]
    m_min: Optional[int]

    pago_a_konnect: Decimal = Field (DECIMAL(7, 5), nullable=False)

    c_apertura: Decimal = Field (DECIMAL(7, 5), nullable=False)
    
    c_platino: Decimal = Field (DECIMAL(7, 5), nullable=False)
    c_diamante: Decimal = Field (DECIMAL(7, 5), nullable=False)

    notas: Optional[str] = Field(default=None, max_length=300)

class CalculoComisionesBase(SQLModel, table=True):
    # __tablename__ = "pagos_calculados"

    id: int | None = Field(default=None, primary_key=True)
    id_cotizacion: int
    version: int
    id_financiera: int | None = None
    id_producto: int | None = None
    id_usuario: int | None = None
    membresia_broker: str | None = Field(default=None, max_length=50)
    porcentaje_pago_konnect: Decimal | None = Field(default=None, sa_type=DECIMAL(8, 5))
    pago_konnect: Decimal | None = Field(default=None, sa_type=DECIMAL(12, 2))
    iva_pago_konnect: Decimal | None = Field(default=None, sa_type=DECIMAL(12, 2))
    total_pago_konnect: Decimal | None = Field(default=None, sa_type=DECIMAL(12, 2))
    porcentaje_pago_broker: Decimal | None = Field(default=None, sa_type=DECIMAL(8, 5))
    pago_broker: Decimal | None = Field(default=None, sa_type=DECIMAL(12, 2))
    iva_pago_broker: Decimal | None = Field(default=None, sa_type=DECIMAL(12, 2))
    total_pago_broker: Decimal | None = Field(default=None, sa_type=DECIMAL(12, 2))
    ganancia_konnect: Decimal | None = Field(default=None, sa_type=DECIMAL(12, 2))
    iva_ganancia_konnect: Decimal | None = Field(default=None, sa_type=DECIMAL(12, 2))
    total_ganancia_konnect: Decimal | None = Field(default=None, sa_type=DECIMAL(12, 2))
    regla_aplicada: str | None = None
    fecha_calculo: datetime = Field(default_factory=mexico_timestamp, nullable=False)
    es_vigente: bool | None = None
    recalculado_por: int | None = None
    motivo_recalculo: str | None = None
    
class ResponsePagos(BaseModel):
    id_cotizacion: int
    id_financiera: int
    financiera: str
    regla: str
    id_producto: int
    producto: str
    membresia_broker: str
    nombre_usuario: str
    monto_credito: Decimal_7_5 # type: ignore
    
    comision_apertura_porcentaje: Optional[str] = None
    comision_apertura_pesos: Optional[str] = None
    
    porcentaje_pago_a_konnect: str
    pago_a_konnect: Decimal_7_5 # type: ignore
    iva_pago_a_konnect: Decimal_7_5 # type: ignore
    total_pago_a_konnect: Decimal_7_5 # type: ignore

    porcentaje_pago_broker: str
    pago_broker: Decimal_7_5 # type: ignore
    iva_pago_broker: Decimal_7_5 # type: ignore
    total_pago_broker: Decimal_7_5 # type: ignore
    
    ganancia_konnect: Decimal_7_5 # type: ignore
    iva_ganancia_konnect: Decimal_7_5 # type: ignore
    total_ganancia_konnect: Decimal_7_5 # type: ignore

    lineas_broker: Optional[int] | None = None
    lineas_konnect: Optional[int] | None = None

class TrackStatusBase(SQLModel):
    id_cotizacion: int
    id_status: int
    id_usuario: int

class TrackStatusCreate(TrackStatusBase):
    pass

class TrackStatusResponse(TrackStatusBase):
    id: int
    fecha: datetime

class Track_Status(TrackStatusBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    id_cotizacion: int = Field(foreign_key="cotizacion.id_cotizacion")
    id_status: int = Field(foreign_key="estatus_tramites.id")
    id_usuario: int = Field(foreign_key="usuarios.id")
    fecha: datetime = Field(
        default_factory=mexico_timestamp,
        nullable=False
    )
class CalculoComisiones(SQLModel, table=True):
    __tablename__ = "calculo_comisiones"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    id_cotizacion: int = Field(nullable=False)
    version: int = Field(nullable=False)
    id_financiera: Optional[int] = Field(default=None)
    id_producto: Optional[int] = Field(default=None)
    id_usuario: int = Field(default=None)
    membresia_broker: Optional[str] = Field(default=None)
    monto_credito: Decimal_7_5 # type: ignore

    
    porcentaje_pago_konnect: Optional[Decimal] = Field(default=None)
    pago_konnect: Optional[Decimal] = Field(default=None)
    iva_pago_konnect: Optional[Decimal] = Field(default=None)
    total_pago_konnect: Optional[Decimal] = Field(default=None)

    porcentaje_pago_broker: Optional[Decimal] = Field(default=None)
    pago_broker: Optional[Decimal] = Field(default=None)
    iva_pago_broker: Optional[Decimal] = Field(default=None)
    total_pago_broker: Optional[Decimal] = Field(default=None)
    
    ganancia_konnect: Optional[Decimal] = Field(default=None)
    iva_ganancia_konnect: Optional[Decimal] = Field(default=None)
    total_ganancia_konnect: Optional[Decimal] = Field(default=None)

    regla_aplicada: Optional[str] = Field(default=None)  # Coincide con tu BD
    fecha_calculo: datetime = Field(default_factory=mexico_timestamp)
    es_vigente: Optional[int] = Field(default=1)
    recalculado_por: Optional[int] = Field(default=None)
    motivo_recalculo: Optional[str] = Field(default=None)    

class PolizaUpdateDTO(BaseModel):
    id_cotizacion: int
    OpCliente: Optional[str] = None
    monto: Optional[float] = None  

class FinancieraCreate(BaseModel):
    nombre: str
    tipo: str | None = "M"
    fase: int | None = 1
    liga_carpeta: str | None = None
    id_membresia: int | None = None
    url: str | None = None
    img: str | None = None 

class Categorias(SQLModel, table=True):
    __tablename__ = "categorias"
    id: int | None = Field(default=None, primary_key=True)
    nombre: str


class SubCategorias(SQLModel, table=True):
    __tablename__ = "subCategorias"
    id: int | None = Field(default=None, primary_key=True)
    id_categoria: int | None = Field(default=None, foreign_key="categorias.id")
    nombre: str | None = Field(default=None)    

class ProductoControlDTO(SQLModel):
    id: int
    nombre: str | None = None
    financiera: str | None = None
    institucion_id: int | None = None
    id_categoria: int | None = None
    id_subCategoria: int | None = None
    plazo: str | None = None
    visible: bool = True

class ProductoUpdateDTO(SQLModel):
    nombre: str | None = None
    institucion_id: int | None = None
    id_categoria: int | None = None
    id_subCategoria: int | None = None
    plazo: str | None = None
    visible: bool | None = None    