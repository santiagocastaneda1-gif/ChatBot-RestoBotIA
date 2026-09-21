"""
Esquemas Pydantic: definen la forma de los datos que entran y salen de la API.
Cubren RF01 (menú), RF02 (pedidos), RF03 (estado del pedido), RF04 (panel admin).
"""
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ---------- Menú (RF01) ----------
class Product(BaseModel):
    id: Optional[int] = None
    name: str
    description: str = ""
    price: float
    available: bool = True


# ---------- Pedidos (RF02, RF03) ----------
class OrderStatus(str, Enum):
    received = "recibido"
    preparing = "en_preparacion"
    on_the_way = "en_camino"
    delivered = "entregado"


class OrderItem(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)


class OrderCreate(BaseModel):
    customer_phone: str
    delivery_address: str
    items: list[OrderItem]
    notes: Optional[str] = None


class Order(OrderCreate):
    id: int
    status: OrderStatus = OrderStatus.received
    created_at: datetime = Field(default_factory=datetime.utcnow)
    total: float = 0.0


class OrderStatusUpdate(BaseModel):
    status: OrderStatus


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
    password: str = Field(min_length=8, max_length=72)
    plan: str = Field(default="Crecimiento", min_length=2, max_length=40)
