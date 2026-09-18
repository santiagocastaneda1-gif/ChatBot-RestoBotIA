from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime

from app.models.database import Base


class ProductDB(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(String, default="")
    price = Column(Float, nullable=False)
    available = Column(Boolean, default=True)


class OrderDB(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    customer_phone = Column(String, nullable=False)
    delivery_address = Column(String, nullable=False)
    notes = Column(String, nullable=True)
    status = Column(String, default="recibido")
    total = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    items = relationship("OrderItemDB", back_populates="order", cascade="all, delete-orphan")


class OrderItemDB(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    quantity = Column(Integer, default=1)

    order = relationship("OrderDB", back_populates="items")


class ConversationStateDB(Base):
    """
    Memoria de la conversación por número de teléfono. Le permite al bot
    guiar al cliente paso a paso (HU-02: menú -> carrito -> dirección ->
    confirmación) en vez de responder una sola vez sin contexto.
    """

    __tablename__ = "conversation_states"

    phone = Column(String, primary_key=True)
    state = Column(String, default="idle")  # ver ConvState en conversation_service.py
    cart_json = Column(String, default="[]")  # lista de {product_id, quantity} en JSON
    delivery_address = Column(String, nullable=True)

    # RF05: cuando el bot no puede resolver algo, se marca para que el
    # panel admin lo muestre en la cola de atención humana.
    needs_human = Column(Boolean, default=False)
    handoff_reason = Column(String, nullable=True)

    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class UserDB(Base):
    """
    Usuarios del panel admin. Dos roles:
    - "admin": dueño/administrador del restaurante. Acceso completo
      (menú, resolver atención humana).
    - "staff": empleado de mostrador. Solo ve pedidos y el dashboard.
    """

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="staff")  # "admin" | "staff"
