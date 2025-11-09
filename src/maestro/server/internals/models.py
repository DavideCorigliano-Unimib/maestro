import threading

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from sqlalchemy.sql import func

from datetime import datetime

Base = declarative_base()


class DagORM(Base):
    __tablename__ = "dags"

    id = Column(String, primary_key=True)
    definition = Column(Text)
    dag_filepath = Column(String)
    created_at = Column(DateTime, server_default=func.now())
    executions = relationship(
        "ExecutionORM", back_populates="dag", cascade="all, delete-orphan"
    )


class ExecutionORM(Base):
    __tablename__ = "executions"

    id = Column(String, primary_key=True)
    dag_id = Column(String, ForeignKey("dags.id"), primary_key=True)
    status = Column(String)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    thread_id = Column(String)
    pid = Column(Integer)
    dag = relationship("DagORM", back_populates="executions")
    tasks = relationship(
        "TaskORM", back_populates="execution", cascade="all, delete-orphan"
    )


class TaskORM(Base):
    __tablename__ = "tasks"

    id = Column(String, primary_key=True)
    dag_id = Column(String, ForeignKey("dags.id"), primary_key=True)
    execution_id = Column(String, ForeignKey("executions.id"), primary_key=True)
    task_type = Column(String, nullable=True)
    status = Column(String)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    thread_id = Column(String)
    insertion_order = Column(Integer)
    execution = relationship("ExecutionORM", back_populates="tasks")


class LogORM(Base):
    __tablename__ = "logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dag_id = Column(String, ForeignKey("dags.id"))
    execution_id = Column(String)
    task_id = Column(String)
    level = Column(String)
    message = Column(Text)
    timestamp = Column(DateTime, server_default=func.now())
    thread_id = Column(String)


class OutputORM(Base):
    __tablename__ = "outputs"

    id = Column(String, primary_key=True)

    # riferimenti alla task
    task_id = Column(String, ForeignKey("tasks.id"), nullable=False)
    task_type = Column(String, nullable=True)

    # 👇 nuove colonne
    dag_id = Column(String, nullable=True)
    execution_id = Column(String, nullable=True)

    # contenuto
    output = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.now)

    def __repr__(self):
        return f"<Output(task_id={self.task_id}, type={self.task_type}, output={self.output[:30]}...)>"


def create_db_engine(db_path="maestro.db"):
    return create_engine(f"sqlite:///{db_path}")


def create_session(engine):
    Session = sessionmaker(bind=engine)
    return Session()


def init_db(engine):
    Base.metadata.create_all(engine)


def create_db_engine(db_path="maestro.db"):
    return create_engine(f"sqlite:///{db_path}")


def create_session(engine):
    Session = sessionmaker(bind=engine)
    return Session()


def init_db(engine):
    Base.metadata.create_all(engine)
