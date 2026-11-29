from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Boolean, Text
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from app.models.database import Base


class RestaurantDB(Base):
    __tablename__ = "restaurants"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    business_type = Column(String, nullable=False, default="Restaurante casual")
    plan = Column(String, nullable=False, default="Crecimiento")
    description = Column(String, nullable=True)
    is_active = Column(Boolean, nullable=False, default=False)
    logo_url = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    users = relationship("UserDB", back_populates="restaurant")


class ProductDB(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(String, default="")
    price = Column(Float, nullable=False)
    available = Column(Boolean, default=True)
    image_url = Column(String, nullable=True)
    category = Column(String, nullable=True)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id"), nullable=True, index=True)


class OrderDB(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    customer_phone = Column(String, nullable=False)
    delivery_address = Column(String, nullable=False)
    notes = Column(String, nullable=True)
    status = Column(String, default="recibido")
    total = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id"), nullable=True, index=True)
    tracking_token = Column(String, nullable=True, unique=True, index=True)
    payment_status = Column(String, nullable=False, default="pending")
    payment_method = Column(String, nullable=True)
    customer_confirmed = Column(Boolean, nullable=False, default=False)
    next_transition_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    items = relationship("OrderItemDB", back_populates="order", cascade="all, delete-orphan")


class OrderItemDB(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    quantity = Column(Integer, default=1)
    product_name = Column(String, nullable=True)
    unit_price = Column(Float, nullable=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id"), nullable=True, index=True)

    order = relationship("OrderDB", back_populates="items")


class OrderHistoryArchiveDB(Base):
    __tablename__ = "order_history_archives"

    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), primary_key=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id"), nullable=False)
    archived_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class ConversationStateDB(Base):
    """
    Memoria de la conversación por número de teléfono. Le permite al bot
    guiar al cliente paso a paso (HU-02: menú -> carrito -> dirección ->
    confirmación) en vez de responder una sola vez sin contexto.
    """

    __tablename__ = "conversation_states"

    phone = Column(String, primary_key=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id"), nullable=True, index=True)
    session_id = Column(String, nullable=True, unique=True, index=True)
    messages_json = Column(String, nullable=False, default="[]")
    state = Column(String, default="idle")  # ver ConvState en conversation_service.py
    cart_json = Column(String, default="[]")  # lista de {product_id, quantity} en JSON
    delivery_address = Column(String, nullable=True)

    # RF05: cuando el bot no puede resolver algo, se marca para que el
    # panel admin lo muestre en la cola de atención humana.
    needs_human = Column(Boolean, default=False, nullable=False)
    handoff_reason = Column(String, nullable=True)
    assigned_staff_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ConversationMessageDB(Base):
    """Mensajes append-only de la conversación humana para evitar colisiones."""

    __tablename__ = "conversation_messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_phone = Column(
        String, ForeignKey("conversation_states.phone", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    sender_type = Column(String(20), nullable=False)  # customer | staff | system
    sender_name = Column(String(120), nullable=True)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class OrderNotificationDB(Base):
    __tablename__ = "order_notifications"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id"), nullable=True)
    tracking_token = Column(String, nullable=False)
    event_type = Column(String, nullable=False)
    title = Column(String, nullable=False)
    message = Column(String, nullable=False)
    is_read = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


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
    full_name = Column(String, nullable=True)
    auth_user_id = Column(String, unique=True, nullable=True, index=True)
    hashed_password = Column(String, nullable=True)
    role = Column(String, default="staff")  # "admin" | "staff"
    restaurant_id = Column(Integer, ForeignKey("restaurants.id"), nullable=True, index=True)

    restaurant = relationship("RestaurantDB", back_populates="users")
