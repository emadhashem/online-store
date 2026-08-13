from enum import Enum


class Role(str, Enum):
    USER = "user"
    ADMIN = "admin"


class CartStatus(str, Enum):
    ACTIVE = "active"
    CONVERTED = "converted"   # became an order at checkout
    ABANDONED = "abandoned"   # expired / user started a new one


class OrderStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
