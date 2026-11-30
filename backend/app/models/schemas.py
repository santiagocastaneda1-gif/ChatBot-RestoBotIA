"""
Esquemas Pydantic: definen la forma de los datos que entran y salen de la API.
Cubren RF01 (menú), RF02 (pedidos), RF03 (estado del pedido), RF04 (panel admin).
"""
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


# ---------- Menú (RF01) ----------
class Product(BaseModel):
    id: Optional[int] = None
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=1000)
    price: float = Field(ge=0, allow_inf_nan=False)
    available: bool = True
    image_url: Optional[str] = Field(default=None, max_length=2048)
    category: Optional[str] = Field(default=None, max_length=80)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("El nombre es obligatorio")
        return value


# ---------- Pedidos (RF02, RF03) ----------
class OrderStatus(str, Enum):
    pending = "pendiente"
    accepted = "aceptado"
    received = "recibido"
    preparing = "en_preparacion"
    on_the_way = "en_camino"
    ready = "listo_despacho"
    delivered = "entregado"
    cancelled = "cancelado"


class OrderItem(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)


class OrderItemResponse(OrderItem):
    product_name: Optional[str] = None
    unit_price: Optional[float] = None


class OrderCreate(BaseModel):
    customer_phone: str = Field(min_length=1, max_length=80)
    delivery_address: str = Field(min_length=1, max_length=500)
    items: list[OrderItem]
    notes: Optional[str] = None
    restaurant_id: int
    tracking_token: Optional[str] = Field(default=None, pattern=r"^[A-Za-z0-9_-]{43,128}$")


class Order(OrderCreate):
    items: list[OrderItemResponse]
    id: int
    status: OrderStatus = OrderStatus.received
    created_at: datetime = Field(default_factory=datetime.utcnow)
    total: float = 0.0
    tracking_token: Optional[str] = None


class OrderStatusUpdate(BaseModel):
    status: OrderStatus


class PaymentSimulation(BaseModel):
    method: str = Field(min_length=2, max_length=40)
    approve: bool = True


class DeliveryConfirmation(BaseModel):
    tracking_token: str = Field(min_length=32, max_length=128)


# ---------- Cliente ----------
class Customer(BaseModel):
    phone: str
    name: Optional[str] = None


# ---------- Webhook de WhatsApp ----------
class IncomingMessage(BaseModel):
    from_phone: str
    text: str


class RestaurantRegistration(BaseModel):
    restaurant: str = Field(min_length=2, max_length=120)
    business_type: str = Field(default="Restaurante casual", min_length=2, max_length=80)
    owner: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=255)
    plan: str = Field(default="Crecimiento", min_length=2, max_length=40)
    accepted_policy: bool = False
    policy_version: str = Field(default="1.0", min_length=1, max_length=20)


class RestaurantSettingsUpdate(BaseModel):
    is_active: bool
    description: Optional[str] = Field(default=None, max_length=500)
    logo_url: Optional[str] = Field(default=None, max_length=2048)
