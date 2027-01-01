# Theta Backend

목표에 필요한 조건을 갖춘 시간을 찾아 일정을 계획하는 서비스 Theta의 API 서버입니다.

프론트엔드: [Theta-Frontend](https://github.com/sjy0128/Theta-Frontend)

## 하는 일

- 분류, 목표, 조건, 환경, 시간표, 일정을 저장합니다.
- 매주 반복하는 시간표에 날짜별 예외를 먼저 적용한 뒤, 목표의 조건을 모두 만족하는 시간대를 계산합니다.
- 조건이 부족한 시간에 일정을 저장하려 하면 부족한 조건을 알려 줍니다.
- 시간표가 바뀌어 조건이 부족해지는 일정을 찾아 줍니다.

## 실행 방법

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m uvicorn main:app --port 8000
```

API 문서는 `http://127.0.0.1:8000/docs`에서 볼 수 있습니다.

따로 설정하지 않으면 SQLite 파일(`theta.db`)을 사용합니다. MySQL을 쓰려면 `.env.example`을 `.env`로 복사해 접속 정보를 채웁니다.

## 테스트

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m unittest discover -s tests
```

## 사용 기술

FastAPI, SQLAlchemy, Pydantic, SQLite / MySQL
