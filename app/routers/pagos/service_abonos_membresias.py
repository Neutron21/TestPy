
from datetime import datetime
from decimal import Decimal

from sqlalchemy import func
from sqlmodel import Session, select

from app.models import (
    CpAbonoReal,
    CpAbonoRealMethod,
    CpAbonoRealStatus,
    CpAplicacionAbono,
    CuotaAcordada,
    MembresiaContrato,
    MembresiaContratoStatus,
    mexico_timestamp,
)


def registrar_abono_fifo(
    session: Session,
    contract_id: int,
    amount: Decimal,
    method: CpAbonoRealMethod,
    id_user_register: int,
    reference: str | None = None,
    paid_date: datetime | None = None,
):
    """
    Registra un abono y lo distribuye automáticamente
    entre las cuotas pendientes mediante FIFO.

    La función administra su propia transacción.
    """

    if amount <= Decimal("0"):
        raise ValueError("El importe del abono debe ser mayor a cero.")

    try:

        # ==========================================
        # 1. VALIDAR Y BLOQUEAR CONTRATO
        # ==========================================

        contrato = session.exec(
            select(MembresiaContrato)
            .where(MembresiaContrato.id == contract_id)
            .with_for_update()
        ).first()

        if not contrato:
            raise ValueError("El contrato no existe.")

        if contrato.status == MembresiaContratoStatus.CANCELADO:
            raise ValueError("No se pueden registrar abonos en un contrato cancelado.")

        # ==========================================
        # 2. REGISTRAR ABONO
        # ==========================================

        abono = CpAbonoReal.model_validate(
            {
                "contract_id": contract_id,
                "paid_date": paid_date if paid_date is not None else mexico_timestamp(),
                "amount": amount,
                "method": method,
                "reference": reference,
                "status": CpAbonoRealStatus.ACTIVO,
                "id_user_register": id_user_register,
            }
        )

        session.add(abono)
        session.flush()

        abono_id = abono.id

        # ==========================================
        # 3. OBTENER CUOTAS ORDENADAS POR FIFO
        # ==========================================

        cuotas = session.exec(
            select(CuotaAcordada)
            .where(CuotaAcordada.contract_id == contract_id)
            .order_by(
                CuotaAcordada.due_date.asc(),
                CuotaAcordada.id.asc(),
            )
            .with_for_update()
        ).all()

        # ==========================================
        # 4. OBTENER IMPORTES YA APLICADOS
        # ==========================================

        cuotas_ids = [cuota.id for cuota in cuotas if cuota.id is not None]

        aplicaciones_por_cuota = {}

        if cuotas_ids:

            resultados = session.exec(
                select(
                    CpAplicacionAbono.cuota_id,
                    func.sum(CpAplicacionAbono.amount),
                )
                .join(
                    CpAbonoReal,
                    CpAbonoReal.id == CpAplicacionAbono.abono_id,
                )
                .where(
                    CpAplicacionAbono.cuota_id.in_(cuotas_ids),
                    CpAbonoReal.status == CpAbonoRealStatus.ACTIVO,
                )
                .group_by(CpAplicacionAbono.cuota_id)
            ).all()

            aplicaciones_por_cuota = {
                cuota_id: Decimal(str(total))
                for cuota_id, total in resultados
            }

        # ==========================================
        # 5. APLICAR ABONO MEDIANTE FIFO
        # ==========================================

        saldo_disponible = amount
        total_aplicado_abono = Decimal("0.00")

        for cuota in cuotas:

            if saldo_disponible <= 0:
                break

            if cuota.id is None:
                continue

            total_cuota = Decimal(str(cuota.amount))

            ya_aplicado = aplicaciones_por_cuota.get(
                cuota.id,
                Decimal("0.00")
            )

            saldo_cuota = total_cuota - ya_aplicado

            # Cuota completamente liquidada
            if saldo_cuota <= 0:
                continue

            # Aplicamos el menor importe entre
            # el saldo de la cuota y el dinero disponible
            importe_aplicar = min(
                saldo_cuota,
                saldo_disponible
            )

            aplicacion = CpAplicacionAbono.model_validate(
                {
                    "abono_id": abono_id,
                    "cuota_id": cuota.id,
                    "amount": importe_aplicar,
                    "id_user_register": id_user_register,
                }
            )

            session.add(aplicacion)

            saldo_disponible -= importe_aplicar
            total_aplicado_abono += importe_aplicar

        # ==========================================
        # 6. CALCULAR SALDO A FAVOR DEL CONTRATO
        # ==========================================

        total_abonado = session.exec(
            select(func.coalesce(func.sum(CpAbonoReal.amount), 0))
            .where(
                CpAbonoReal.contract_id == contract_id,
                CpAbonoReal.status == CpAbonoRealStatus.ACTIVO,
            )
        ).one()

        total_aplicado = session.exec(
            select(func.coalesce(func.sum(CpAplicacionAbono.amount), 0))
            .join(
                CpAbonoReal,
                CpAbonoReal.id == CpAplicacionAbono.abono_id,
            )
            .where(
                CpAbonoReal.contract_id == contract_id,
                CpAbonoReal.status == CpAbonoRealStatus.ACTIVO,
            )
        ).one()

        saldo_a_favor = max(
            Decimal(str(total_abonado)) -
            Decimal(str(total_aplicado)),
            Decimal("0.00")
        )

        # ==========================================
        # 7. CONFIRMAR TRANSACCIÓN
        # ==========================================

        session.commit()

        return {
            "success": True,
            "abono_id": abono_id,
            "contract_id": contract_id,
            "monto_recibido": float(amount),
            "monto_aplicado": float(total_aplicado_abono),
            "saldo_a_favor": float(saldo_a_favor),
            "message": "Abono registrado y aplicado correctamente."
        }

    except Exception:
        session.rollback()
        raise
