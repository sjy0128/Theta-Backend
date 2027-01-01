import re
from datetime import date
from typing import Annotated

from pydantic import BeforeValidator, Field, PlainSerializer, model_validator

from common import RequestModel, ResponseModel

def parse_clock(value):
    if not isinstance(value, str) or not re.fullmatch(r'([01]\d|2[0-3]):[0-5]\d|24:00', value):
        raise ValueError('시각은 00:00~24:00 형식이어야 합니다.')
    hour, minute = value.split(':')
    return int(hour) * 60 + int(minute)

def format_clock(minute):
    return f'{minute // 60:02}:{minute % 60:02}'

# API에서는 "HH:MM"을 쓰고 내부에서는 자정부터의 분으로 다룬다.
ClockInput = Annotated[int, BeforeValidator(parse_clock, json_schema_input_type=str)]
ClockOutput = Annotated[int, PlainSerializer(format_clock, return_type=str)]

class TimeRangeRequest(RequestModel):
    start_time: ClockInput
    end_time: ClockInput
    environment_id: int

    @model_validator(mode='after')
    def check_order(self):
        if self.start_time >= self.end_time:
            raise ValueError('종료 시각은 시작 시각보다 늦어야 합니다.')
        return self

class WeeklyTimetableRequest(TimeRangeRequest):
    weekday: int = Field(ge=0, le=6)

class WeeklyTimetableCreateRequest(TimeRangeRequest):
    weekdays: set[Annotated[int, Field(ge=0, le=6)]] = Field(min_length=1)

class TimetableExceptionRequest(TimeRangeRequest):
    exception_date: date

class TimeRangeResponse(ResponseModel):
    start_time: ClockOutput = Field(validation_alias='start_minute')
    end_time: ClockOutput = Field(validation_alias='end_minute')

class WeeklyTimetableResponse(TimeRangeResponse):
    weekly_timetable_id: int
    weekday: int
    environment_id: int

class TimetableExceptionResponse(TimeRangeResponse):
    timetable_exception_id: int
    exception_date: date
    environment_id: int

class TimetableBlockResponse(TimeRangeResponse):
    date: date
    environment_id: int
    is_exception: bool

class AvailableTimeResponse(TimeRangeResponse):
    date: date
