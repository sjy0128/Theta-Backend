from datetime import date

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import CheckConstraint, ForeignKey, Index

from db_connect import Base

# 시각은 자정부터의 분(0~1440)으로 저장한다. TIME으로는 하루의 끝인 24:00을 다루기 어렵다.
TIME_RANGE = 'start_minute >= 0 AND start_minute < end_minute AND end_minute <= 1440'

class WeeklyTimetable(Base):
    __tablename__ = 'weekly_timetables'
    __table_args__ = (
        CheckConstraint('weekday BETWEEN 0 AND 6', name='ck_weekly_weekday'),
        CheckConstraint(TIME_RANGE, name='ck_weekly_time_range'),
        Index('ix_weekly_weekday_start', 'weekday', 'start_minute')
    )

    weekly_timetable_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    weekday: Mapped[int] # 0=월요일 ~ 6=일요일, date.weekday()와 동일
    start_minute: Mapped[int]
    end_minute: Mapped[int]
    environment_id: Mapped[int] = mapped_column(ForeignKey('environments.environment_id'))

class TimetableException(Base):
    __tablename__ = 'timetable_exceptions'
    __table_args__ = (
        CheckConstraint(TIME_RANGE, name='ck_exception_time_range'),
        Index('ix_exception_date_start', 'exception_date', 'start_minute')
    )

    timetable_exception_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    exception_date: Mapped[date]
    start_minute: Mapped[int]
    end_minute: Mapped[int]
    environment_id: Mapped[int] = mapped_column(ForeignKey('environments.environment_id'))
