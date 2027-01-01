import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from db_connect import Base, build_engine, get_db
from main import app

class ApiTestCase(unittest.TestCase):
    """테스트마다 임시 SQLite 파일을 사용하므로 개발용 DB를 건드리지 않는다."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        engine = build_engine(f'sqlite:///{Path(directory.name) / "test.db"}')
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        self.Session = sessionmaker(bind=engine, autoflush=False)

        def get_test_db():
            with self.Session() as db:
                yield db

        app.dependency_overrides[get_db] = get_test_db
        self.addCleanup(app.dependency_overrides.clear)
        self.client = TestClient(app)

    def call(self, method, path, status, **body):
        response = self.client.request(method, path, json=body or None)
        self.assertEqual(response.status_code, status, response.text)
        return response.json() if response.content else None

    def post(self, path, status=201, **body):
        return self.call('POST', path, status, **body)

    def put(self, path, status=200, **body):
        return self.call('PUT', path, status, **body)

    def delete(self, path, status=204):
        return self.call('DELETE', path, status)

    def get(self, path, status=200):
        return self.call('GET', path, status)

def all_of(*conditions):
    return {'op': 'AND', 'args': [{'condition_id': c['condition_id']} for c in conditions]}
