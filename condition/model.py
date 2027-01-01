from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String

from db_connect import Base

class Condition(Base):
    __tablename__ = 'conditions'

    condition_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
