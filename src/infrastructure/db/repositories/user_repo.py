"""用户数据仓库"""

from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
from src.core.models import User
from src.core.security import hash_password, verify_password

class UserRepository:
    """用户数据操作"""

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, user_id: int) -> Optional[User]:
        """按ID获取"""
        return self.session.query(User).filter(User.id == user_id).first()

    def get_by_email(self, email: str) -> Optional[User]:
        """按邮箱获取"""
        return self.session.query(User).filter(User.email == email).first()

    def create(self, tenant_id: int, email: str, password: str) -> User:
        """创建用户"""
        user = User(
            tenant_id=tenant_id,
            email=email,
            password_hash=hash_password(password)
        )
        self.session.add(user)
        self.session.commit()
        return user

    def verify_login(self, email: str, password: str) -> Optional[User]:
        """验证登录"""
        user = self.get_by_email(email)
        if not user:
            return None
        if not verify_password(password, user.password_hash):
            return None
        # 更新最后登录时间
        user.last_login = datetime.now()
        self.session.commit()
        return user

    def email_exists(self, email: str) -> bool:
        """检查邮箱是否存在"""
        return self.session.query(User).filter(User.email == email).first() is not None