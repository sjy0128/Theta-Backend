from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import CheckConstraint, ForeignKey, Index, String

from db_connect import Base

class Schedule(Base):
    __tablename__ = 'schedules'
    __table_args__ = (
        CheckConstraint('start_at < end_at', name='ck_schedule_time_range'),
        CheckConstraint('goal_id IS NOT NULL OR title IS NOT NULL', name='ck_schedule_goal_or_title'),
        Index('ix_schedule_start_end', 'start_at', 'end_at')
    )

    schedule_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    goal_id: Mapped[int | None] = mapped_column(ForeignKey('goals.goal_id'))
    title: Mapped[str | None] = mapped_column(String(200)) # 목표가 없는 단기 일정의 이름
    start_at: Mapped[datetime]
    end_at: Mapped[datetime]
    is_completed: Mapped[bool] = mapped_column(default=False)
