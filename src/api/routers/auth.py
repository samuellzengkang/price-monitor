"""认证API路由"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.infrastructure.db.session import get_db
from src.infrastructure.db.repositories.user_repo import UserRepository
from src.infrastructure.db.repositories.tenant_repo import TenantRepository
from src.core.security import create_token
from src.domain.schemas import RegisterRequest, LoginRequest, AuthResponse

router = APIRouter()

@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterRequest, db: Session = Depends(get_db)):
    """注册新用户（自动创建租户）"""
    user_repo = UserRepository(db)

    # 检查邮箱是否已存在
    if user_repo.email_exists(data.email):
        raise HTTPException(status_code=400, detail="Email already registered")

    # 创建租户
    tenant_repo = TenantRepository(db)
    tenant = tenant_repo.create(data.tenant_name)

    # 创建用户
    user = user_repo.create(tenant.id, data.email, data.password)

    # 生成Token
    token = create_token(user.id, tenant.id)

    return AuthResponse(
        token=token,
        user_id=user.id,
        tenant_id=tenant.id,
        email=user.email,
        tenant_name=tenant.name
    )

@router.post("/login", response_model=AuthResponse)
async def login(data: LoginRequest, db: Session = Depends(get_db)):
    """登录"""
    user_repo = UserRepository(db)
    user = user_repo.verify_login(data.email, data.password)

    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # 获取租户
    tenant_repo = TenantRepository(db)
    tenant = tenant_repo.get_by_id(user.tenant_id)

    # 生成Token
    token = create_token(user.id, tenant.id)

    return AuthResponse(
        token=token,
        user_id=user.id,
        tenant_id=tenant.id,
        email=user.email,
        tenant_name=tenant.name
    )