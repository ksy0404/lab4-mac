from datetime import datetime
from sqlalchemy import CheckConstraint, DateTime, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

LEVELS = ('public', 'internal', 'confidential', 'secret')


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = 'users'
    __table_args__ = (CheckConstraint("clearance IN ('public','internal','confidential','secret')", name='ck_users_clearance'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    login: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(Text)
    clearance: Mapped[str] = mapped_column(String(16), default='public', server_default='public')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Resource(Base):
    __tablename__ = 'resources'
    __table_args__ = (CheckConstraint("classification IN ('public','internal','confidential','secret')", name='ck_resources_classification'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(160))
    classification: Mapped[str] = mapped_column(String(16))
    content: Mapped[str] = mapped_column(Text)


def can_read(clearance: str, classification: str) -> bool:
    return clearance in LEVELS and classification in LEVELS and LEVELS.index(clearance) >= LEVELS.index(classification)
