from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import ForeignKey, String

from condition.model import Condition
from db_connect import Base

class EnvironmentCondition(Base):
    __tablename__ = 'environment_conditions'

    environment_id: Mapped[int] = mapped_column(
        ForeignKey('environments.environment_id', ondelete='CASCADE'), primary_key=True
    )
    condition_id: Mapped[int] = mapped_column(ForeignKey('conditions.condition_id'), primary_key=True)

class Environment(Base):
    __tablename__ = 'environments'

    environment_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)

    # 이 환경에서 참인 조건. 여기에 없는 조건은 거짓으로 본다.
    conditions: Mapped[list[Condition]] = relationship(
        secondary='environment_conditions', order_by=Condition.condition_id
    )
