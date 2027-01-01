from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import JSON, ForeignKey, String, Text

from db_connect import Base

class Goal(Base):
    __tablename__ = 'goals'

    goal_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    category_id: Mapped[int] = mapped_column(ForeignKey('categories.category_id'))
    parent_goal_id: Mapped[int | None] = mapped_column(ForeignKey('goals.goal_id'))
    title: Mapped[str] = mapped_column(String(200))
    is_completed: Mapped[bool] = mapped_column(default=False)
    # 분류의 기본 조건을 복사한 값. 이후 분류나 상위 목표의 변경을 따라가지 않는다.
    required_condition: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))

    attribute_values: Mapped[list['GoalAttributeValue']] = relationship(
        cascade='all, delete-orphan', passive_deletes=True
    )

class GoalAttributeValue(Base):
    __tablename__ = 'goal_attribute_values'

    goal_id: Mapped[int] = mapped_column(ForeignKey('goals.goal_id', ondelete='CASCADE'), primary_key=True)
    attribute_id: Mapped[int] = mapped_column(
        ForeignKey('attributes.attribute_id', ondelete='CASCADE'), primary_key=True
    )
    # 자료형은 Attribute.attr_type으로 검증하고 문자열로 저장한다.
    value: Mapped[str] = mapped_column(Text)
