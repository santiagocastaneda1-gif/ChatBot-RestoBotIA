"""RF01: consulta y gestión del menú (para chatbot y panel admin)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_role
from app.models import db_models
from app.models.database import get_db
from app.models.schemas import Product

router = APIRouter(prefix="/menu", tags=["menu"])


@router.get("", response_model=list[Product])
def list_products(user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(db_models.ProductDB).filter_by(restaurant_id=user.restaurant_id).all()


@router.post("", response_model=Product, dependencies=[Depends(require_role("admin"))])
def create_product(product: Product, user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    db_product = db_models.ProductDB(
        **product.model_dump(exclude={"id"}), restaurant_id=user.restaurant_id
    )
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product


@router.patch("/{product_id}", response_model=Product, dependencies=[Depends(require_role("admin"))])
def update_product(product_id: int, product: Product, user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    db_product = db.query(db_models.ProductDB).filter_by(
        id=product_id, restaurant_id=user.restaurant_id
    ).first()
    if not db_product:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    for field, value in product.model_dump(exclude={"id"}).items():
        setattr(db_product, field, value)
    db.commit()
    db.refresh(db_product)
    return db_product


@router.delete("/{product_id}", dependencies=[Depends(require_role("admin"))])
def delete_product(
    product_id: int,
    user: db_models.UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db_product = db.query(db_models.ProductDB).filter_by(
        id=product_id, restaurant_id=user.restaurant_id
    ).first()
    if not db_product:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    if db.query(db_models.OrderItemDB.id).filter_by(product_id=product_id).first():
        raise HTTPException(
            status_code=409,
            detail="Este producto aparece en pedidos. Desactiva su disponibilidad para conservar el historial.",
        )
    db.delete(db_product)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="El producto está asociado a un pedido; desactívalo en lugar de eliminarlo.")
    return {"deleted": True, "id": product_id}
