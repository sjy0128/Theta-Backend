from datetime import datetime, time, timedelta

from sqlalchemy import select

from schedule.model import Schedule

def find_between(db, start_date, end_date):
    """기간에 일부라도 걸친 일정을 찾는다."""
    return db.scalars(
        select(Schedule)
        .where(
            Schedule.start_at < datetime.combine(end_date + timedelta(days=1), time.min),
            Schedule.end_at > datetime.combine(start_date, time.min)
        )
        .order_by(Schedule.start_at, Schedule.schedule_id)
    ).all()
