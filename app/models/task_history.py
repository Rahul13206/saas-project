import uuid
import enum
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Enum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.models.base import Base
from app.models.project import TaskStatus

class TaskHistory(Base):
    __tablename__ = "task_history"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    changed_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    old_status = Column(Enum(TaskStatus, name="taskstatus_history"), nullable=True)
    new_status = Column(Enum(TaskStatus, name="taskstatus_history_new"), nullable=False)
    changed_at = Column(DateTime, default=datetime.utcnow)

    task = relationship("Task", backref="history")
    user = relationship("User")
