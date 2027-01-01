from typing import NamedTuple

DAY_MINUTES = 24 * 60

class Block(NamedTuple):
    start_minute: int
    end_minute: int
    environment_id: int
    is_exception: bool = False

def apply_exceptions(weekly, exceptions):
    """반복 시간표에서 예외와 겹치는 구간만 잘라 내고 예외를 끼워 넣는다."""
    blocks = list(weekly)
    for exception in exceptions:
        remaining = []
        for block in blocks:
            if block.start_minute < exception.start_minute:
                remaining.append(block._replace(end_minute=min(block.end_minute, exception.start_minute)))
            if block.end_minute > exception.end_minute:
                remaining.append(block._replace(start_minute=max(block.start_minute, exception.end_minute)))
        blocks = remaining
    return sorted([*blocks, *exceptions])

def is_satisfied(expression, condition_ids):
    """condition_ids만 참일 때 조건식이 참인지 계산한다."""
    if 'condition_id' in expression:
        return expression['condition_id'] in condition_ids
    if expression['op'] == 'AND':
        return all(is_satisfied(arg, condition_ids) for arg in expression['args'])
    raise ValueError(f'지원하지 않는 연산입니다: {expression["op"]}')

def find_available_ranges(blocks, expression, conditions_by_environment):
    """조건식을 만족하는 구간을 찾고, 환경이 달라도 바로 이어지면 하나로 합친다."""
    if expression is None:
        # 필요한 조건이 없는 목표는 환경과 관계없이 언제든 할 수 있다.
        return [(0, DAY_MINUTES)]

    ranges = []
    for block in blocks:
        if not is_satisfied(expression, conditions_by_environment[block.environment_id]):
            continue
        if ranges and ranges[-1][1] == block.start_minute:
            ranges[-1] = (ranges[-1][0], block.end_minute)
        else:
            ranges.append((block.start_minute, block.end_minute))
    return ranges

def find_unmet_ranges(blocks, expression, conditions_by_environment, start_minute, end_minute):
    """지정한 구간에서 조건식을 만족하지 않는 부분을 환경과 함께 찾는다. 환경이 없는 부분은 None."""
    if expression is None:
        return []

    unmet, cursor = [], start_minute
    for block in blocks:
        start, end = max(block.start_minute, start_minute), min(block.end_minute, end_minute)
        if start >= end:
            continue
        if cursor < start:
            unmet.append((cursor, start, None))
        if not is_satisfied(expression, conditions_by_environment[block.environment_id]):
            unmet.append((start, end, block.environment_id))
        cursor = end
    if cursor < end_minute:
        unmet.append((cursor, end_minute, None))
    return unmet
