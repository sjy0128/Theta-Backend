from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import JSON, Enum, ForeignKey, String, UniqueConstraint

from category.enum import AttributeType
from db_connect import Base

class Category(Base):
    __tablename__ = 'categories'

    category_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    # 목표 생성 시 Goal.required_condition으로 복사한다. NULL이면 조건 없음.
    default_condition: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))

    attributes: Mapped[list['Attribute']] = relationship(
        cascade='all, delete-orphan', passive_deletes=True, order_by='Attribute.attribute_id'
    )

class Attribute(Base):
    __tablename__ = 'attributes'
    __table_args__ = (UniqueConstraint('category_id', 'name'),)

    attribute_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    category_id: Mapped[int] = mapped_column(ForeignKey('categories.category_id', ondelete='CASCADE'))
    name: Mapped[str] = mapped_column(String(100))
    attr_type: Mapped[AttributeType] = mapped_column(
        Enum(AttributeType, values_callable=lambda types: [t.value for t in types])
    )
    is_required: Mapped[bool] = mapped_column(default=False)
