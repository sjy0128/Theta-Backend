import os
from pathlib import Path

from sqlalchemy import URL, create_engine, event
from sqlalchemy.orm import sessionmaker, declarative_base

from dotenv import load_dotenv

load_dotenv()

def get_database_url():
    # DB_HOST가 있으면 MySQL, 없으면 별도 서버가 필요 없는 SQLite를 사용한다.
    if os.getenv('DB_HOST'):
        return URL.create(
            'mysql+pymysql',
            username=os.getenv('DB_USER'),
            password=os.getenv('DB_PASSWORD'),
            host=os.getenv('DB_HOST'),
            port=int(os.getenv('DB_PORT') or 3306),
            database=os.getenv('DB_DATABASE')
        )

    return URL.create('sqlite', database=str(Path(__file__).parent / 'theta.db'))

def build_engine(url):
    engine = create_engine(url)

    if engine.dialect.name == 'sqlite':
        # SQLite는 연결마다 외래 키 검사를 직접 켜야 한다.
        @event.listens_for(engine, 'connect')
        def enable_foreign_keys(connection, _):
            connection.execute('PRAGMA foreign_keys=ON')

    return engine

engine = build_engine(get_database_url())

Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = Session()
    try:
        yield db
    finally:
        db.close()
