"""Pydantic请求/响应模型"""

from pydantic import BaseModel, EmailStr
from typing import Optional, List
from decimal import Decimal
from datetime import datetime

# === 认证 ===

class RegisterRequest(BaseModel):
    """注册请求"""
    tenant_name: str
    email: EmailStr
    password: str

class LoginRequest(BaseModel):
    """登录请求"""
    email: EmailStr
    password: str

class AuthResponse(BaseModel):
    """认证响应"""
    token: str
    user_id: int
    tenant_id: int
    email: str
    tenant_name: str

# === 商品 ===

class ProductCreate(BaseModel):
    """创建商品请求"""
    platform: str
    product_id: str
    product_url: str
    product_name: Optional[str] = None
    sku_id: Optional[str] = None
    sku_name: Optional[str] = None
    target_price: Optional[Decimal] = None

class ProductUpdate(BaseModel):
    """商品部分更新请求"""
    product_name: Optional[str] = None
    target_price: Optional[float] = None
    is_active: Optional[bool] = None

class ProductResponse(BaseModel):
    """商品响应"""
    id: int
    platform: str
    product_id: str
    product_url: str
    product_name: Optional[str]
    sku_id: Optional[str]
    sku_name: Optional[str]
    target_price: Optional[Decimal]
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class ProductListResponse(BaseModel):
    """商品列表响应"""
    items: List[ProductResponse]
    total: int

# === 价格 ===

class PriceResponse(BaseModel):
    """价格响应"""
    product_id: int
    product_name: Optional[str]
    current_price: Optional[Decimal]
    previous_price: Optional[Decimal]
    last_crawled: Optional[datetime]

# === 价格历史 ===

class PriceHistoryResponse(BaseModel):
    """价格历史响应"""
    crawl_time: datetime
    price: float
    crawl_status: str

# === 告警 ===

class AlertCreate(BaseModel):
    """创建告警请求"""
    product_id: int
    alert_type: str  # price_drop / price_below
    threshold: Decimal

class AlertResponse(BaseModel):
    """告警响应"""
    id: int
    product_id: int
    alert_type: str
    threshold: Decimal
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class ProductAlertResponse(BaseModel):
    """商品告警响应"""
    id: int
    rule_type: str
    threshold: float
    is_active: bool