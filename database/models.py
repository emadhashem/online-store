from sqlalchemy import ForeignKey, DateTime, Table, Column, Numeric, func, Index, UniqueConstraint, CheckConstraint, Enum as SAEnum
from .base import Base
from sqlalchemy.orm import Mapped, mapped_column, relationship
from routers.auth.schemas import Role
from typing import Optional
from datetime import datetime
from decimal import Decimal
from enum import Enum


class Users(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(deferred=True)
    role: Mapped[str] = mapped_column(default=Role.USER.value) 
    carts: Mapped[list["Cart"]] = relationship(back_populates="user")
    orders: Mapped[list["Order"]] = relationship(back_populates="user")
    @property
    def is_admin(self):
        return self.role == Role.ADMIN.value


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), index=True)


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), index=True)



class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(index=True)
    slug: Mapped[str] = mapped_column(unique=True, index=True)
    description: Mapped[Optional[str]] = mapped_column()
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    category_id: Mapped[Optional[int]] = mapped_column(ForeignKey("categories.id", ondelete="SET NULL"), index=True)
    stock : Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    
    # back_populates="products" looks for the variable named `products` inside the Category class
    category: Mapped["Category"] = relationship(back_populates="products")

    tags: Mapped[list["Tag"]] = relationship(
        secondary="product_tags",
        back_populates="products"
    )

class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True, index=True)
    # 1. SQLAlchemy knows the target is "Product" because of Mapped[list["Product"]]
    # 2. back_populates="category" looks for the variable named `category` inside the Product class
    products: Mapped[list[Product]] = relationship(back_populates="category")

    parent_id: Mapped[Optional[int]] = mapped_column(ForeignKey("categories.id", ondelete="SET NULL"), index=True)

    parent: Mapped[Optional["Category"]] = relationship(
        back_populates="children",
        remote_side=[id]
    )

    children: Mapped[list["Category"]] = relationship(
        back_populates="parent",
        passive_deletes=True
    )



class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True, index=True)
    
    products: Mapped[list["Product"]] = relationship(
        secondary="product_tags",
        back_populates="tags"
    )

# ondelete="CASCADE" ensures that when a product or tag is deleted, the corresponding entries in the association table are also removed.
Product_Tags = Table(
    "product_tags",
    Base.metadata,
    Column("product_id", ForeignKey("products.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True)
)



class CartStatus(str, Enum):
    ACTIVE = "active"
    CONVERTED = "converted"   # became an order at checkout
    ABANDONED = "abandoned"   # expired / user started a new one

class Cart(Base):
    __tablename__ = "carts"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    status: Mapped[CartStatus] = mapped_column( SAEnum(CartStatus, values_callable=lambda e: [m.value for m in e]), default=CartStatus.ACTIVE)
    user: Mapped["Users"] = relationship(back_populates="carts")
    items: Mapped[list["CartItem"]] = relationship(back_populates="cart", cascade="all, delete-orphan", passive_deletes=True)

    __table_args__ = (
        # Ensure that a user can have only one active cart at a time
       Index("ix_carts_user_id_status", "user_id", "status", unique=True, postgresql_where=(status == CartStatus.ACTIVE)),
    )


class CartItem(Base):
    __tablename__ = "cart_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    cart_id: Mapped[int] = mapped_column(ForeignKey("carts.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    quantity: Mapped[int] = mapped_column(default=1)
    cart: Mapped["Cart"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship()  # No back_populates needed here

    __table_args__ = (
        UniqueConstraint("cart_id", "product_id", name="uq_cart_items_cart_id_product_id"),
        CheckConstraint("quantity > 0", name="ck_cart_items_quantity_positive")
    )



class OrderStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    status: Mapped[OrderStatus] = mapped_column(SAEnum(OrderStatus, values_callable=lambda e: [m.value for m in e]), default=OrderStatus.PENDING)
    user: Mapped["Users"] = relationship(back_populates="orders")
    order_items: Mapped[list["OrderItem"]] = relationship(back_populates="order", cascade="all, delete-orphan", passive_deletes=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())



class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[Optional[int]] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"), index=True, nullable=True)
    quantity: Mapped[int] = mapped_column(default=1)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))  # Price at the time of order

    product: Mapped[Optional["Product"]] = relationship()
    order: Mapped["Order"] = relationship(back_populates="order_items")
    __table_args__ = (
        UniqueConstraint("order_id", "product_id", name="uq_order_items_order_id_product_id"),
        CheckConstraint("quantity > 0", name="ck_order_items_quantity_positive")
    )