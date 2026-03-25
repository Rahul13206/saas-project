import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
from datetime import datetime, timedelta
import uuid

from app.models.base import Base
from app.core.database import get_db
from app.core.security import get_password_hash, create_access_token
from app.models.user import User, UserRole
from app.models.organization import Organization, OrganizationMember, OrgRole
from app.models.project import Project, Task, ProjectStatus, TaskStatus, TaskPriority
from app.models.time_tracking import TimeLog
from unittest import mock

# Mock Redis
mock_redis = mock.MagicMock()
mock_redis.get.return_value = None
mock.patch("redis.Redis.from_url", return_value=mock_redis).start()

# Mock Celery delay method to prevent queuing
mock.patch("celery.app.task.Task.delay", return_value=None).start()

from main import app

# Setup test database
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="session")
def db_engine():
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def db(db_engine):
    connection = db_engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()

@pytest.fixture(scope="function")
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()

@pytest.fixture
def test_user(db):
    user = User(
        email="test@example.com",
        full_name="Test User",
        hashed_password=get_password_hash("testpassword"),
        is_active=True,
        is_verified=True,
        role=UserRole.employee
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@pytest.fixture
def auth_headers(test_user):
    token = create_access_token(subject=test_user.id)
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def admin_user(db):
    user = User(
        email="admin@example.com",
        full_name="Admin User",
        hashed_password=get_password_hash("adminpassword"),
        is_active=True,
        is_verified=True,
        role=UserRole.admin
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@pytest.fixture
def admin_headers(admin_user):
    token = create_access_token(subject=admin_user.id)
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def test_org(db, test_user):
    org = Organization(
        name="Test Org",
        description="A test organization",
        owner_id=test_user.id
    )
    db.add(org)
    db.commit()
    db.refresh(org)
    
    member = OrganizationMember(
        org_id=org.id,
        user_id=test_user.id,
        role=OrgRole.admin
    )
    db.add(member)
    db.commit()
    return org

@pytest.fixture
def test_project(db, test_org, test_user):
    project = Project(
        org_id=test_org.id,
        name="Test Project",
        status=ProjectStatus.active,
        created_by=test_user.id
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project

@pytest.fixture
def test_task(db, test_project, test_user):
    task = Task(
        project_id=test_project.id,
        title="Test Task",
        assigned_to=test_user.id,
        created_by=test_user.id,
        status=TaskStatus.todo,
        priority=TaskPriority.medium,
        deadline=datetime.utcnow() + timedelta(days=2)
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task
