from datetime import timedelta

from pydantic import NaiveDatetime, model_validator

from common import RequestModel, ResponseModel, Title

MAX_DURATION = timedelta(days=7)

class ScheduleRequest(RequestModel):
    goal_id: int | None = None
    title: Title | None = None
    start_at: NaiveDatetime # 시간대 없이 사용자의 현지 시각으로 주고받는다.
    end_at: NaiveDatetime
    is_completed: bool = False
    allow_unmet: bool = False # 조건 미충족 안내를 확인하고도 저장할 때 true

    @model_validator(mode='after')
    def check_schedule(self):
        if self.goal_id is None and self.title is None:
            raise ValueError('목표가 없는 일정에는 제목이 필요합니다.')
        if any(time.second or time.microsecond for time in (self.start_at, self.end_at)):
            raise ValueError('일정은 분 단위로 입력해야 합니다.')
        if not timedelta(0) < self.end_at - self.start_at <= MAX_DURATION:
            raise ValueError('종료 일시는 시작 일시보다 늦고 7일 이내여야 합니다.')
        return self

class UnmetTimeResponse(ResponseModel):
    start_at: NaiveDatetime
    end_at: NaiveDatetime
    environment: str | None
    missing_conditions: list[str]

class ScheduleResponse(ResponseModel):
    schedule_id: int
    goal_id: int | None
    title: str | None
    start_at: NaiveDatetime
    end_at: NaiveDatetime
    is_completed: bool
    unmet: list[UnmetTimeResponse]
