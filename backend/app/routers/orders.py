"""RF02 (crear pedido), RF03 (estado del pedido), RF04 (panel admin)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.models import db_models
from app.models.database import get_db
from app.models.schemas import Order, OrderCreate, OrderStatusUpdate

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("", response_model=Order)
def create_order(order: OrderCreate, db: Session = Depends(get_db)):
    # Validación mínima (HU-02): todos los productos deben existir.
    total = 0.0
    for item in order.items:
        product = db.query(db_models.ProductDB).filter_by(id=item.product_id).first()
        if not product:
            raise HTTPException(
                status_code=400, detail=f"Producto {item.product_id} no existe en el menú"
            )
        total += product.price * item.quantity

    db_order = db_models.OrderDB(
        customer_phone=order.customer_phone,
        delivery_address=order.delivery_address,
        notes=order.notes,
        total=total,
    )
    db.add(db_order)
    db.commit()
    db.refresh(db_order)

    for item in order.items:
        db.add(
            db_models.OrderItemDB(
                order_id=db_order.id, product_id=item.product_id, quantity=item.quantity
            )
        )
    db.commit()
    db.refresh(db_order)
    return db_order


@router.get("", response_model=list[Order])
def list_orders(db: Session = Depends(get_db)):
    """Usado por el panel admin (RF04) para ver los pedidos entrantes."""
    return db.query(db_models.OrderDB).order_by(db_models.OrderDB.created_at.desc()).all()


@router.get("/{order_id}", response_model=Order)
def get_order(order_id: int, db: Session = Depends(get_db)):
    """Usado por HU-01 / RF03: el cliente consulta el estado de su pedido."""
    db_order = db.query(db_models.OrderDB).filter_by(id=order_id).first()
    if not db_order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    return db_order


@router.patch("/{order_id}/status", response_model=Order)
def update_order_status(order_id: int, update: OrderStatusUpdate, db: Session = Depends(get_db)):
    """RF04: el administrador cambia el estado desde el panel."""
    db_order = db.query(db_models.OrderDB).filter_by(id=order_id).first()
    if not db_order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    db_order.status = update.status.value
    db.commit()
    db.refresh(db_order)
    # TODO: notificar al cliente por WhatsApp el nuevo estado (HU-03, criterio 2)
    return db_order
