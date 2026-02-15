"""
SQLAlchemy ORM Models for Bashmaqawal ERP.
Provides type-safe database access with relationship mapping.
"""
from sqlalchemy import Column, Integer, String, Float, ForeignKey, Text, create_engine
from sqlalchemy.orm import relationship, declarative_base, sessionmaker
from typing import Optional

Base = declarative_base()


class WorkerCategory(Base):
    """Worker category for grouping workers by trade."""
    __tablename__ = 'worker_categories'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    description = Column(Text)
    
    workers = relationship("Worker", back_populates="category")
    
    def __repr__(self):
        return f"<WorkerCategory(id={self.id}, name='{self.name}')>"


class Project(Base):
    """Construction project entity."""
    __tablename__ = 'projects'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    client_name = Column(String)
    location = Column(String)
    area_sqm = Column(Float)
    price_per_meter = Column(Float)
    start_date = Column(String)
    status = Column(String, default='Pending')  # Pending, Active, Completed, Paused
    
    attendance_records = relationship("Attendance", back_populates="project")
    transactions = relationship("Transaction", back_populates="project")
    cost_centers = relationship("CostCenter", back_populates="project")
    
    @property
    def total_value(self) -> float:
        """Calculate total project value."""
        if self.area_sqm and self.price_per_meter:
            return self.area_sqm * self.price_per_meter
        return 0.0
    
    def __repr__(self):
        return f"<Project(id={self.id}, name='{self.name}', status='{self.status}')>"


class Worker(Base):
    """Worker/employee entity."""
    __tablename__ = 'workers'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    role = Column(String)
    daily_rate = Column(Float)
    phone = Column(String)
    national_id = Column(String)
    skill_level = Column(String, default='Helper')  # Helper, Skilled, Master
    status = Column(String, default='Active')  # Active, Archived
    category_id = Column(Integer, ForeignKey('worker_categories.id'))
    
    category = relationship("WorkerCategory", back_populates="workers")
    attendance_records = relationship("Attendance", back_populates="worker")
    advances = relationship("WorkerAdvance", back_populates="worker", cascade="all, delete-orphan")
    deductions = relationship("WorkerDeduction", back_populates="worker", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Worker(id={self.id}, name='{self.name}', role='{self.role}')>"


class WorkerAdvance(Base):
    """Advance payment to worker."""
    __tablename__ = 'worker_advances'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    worker_id = Column(Integer, ForeignKey('workers.id', ondelete='CASCADE'), nullable=False)
    amount = Column(Float, nullable=False)
    reason = Column(Text)
    date = Column(String)  # SQLite date format
    
    worker = relationship("Worker", back_populates="advances")
    
    def __repr__(self):
        return f"<WorkerAdvance(id={self.id}, amount={self.amount})>"


class WorkerDeduction(Base):
    """Deduction from worker payment."""
    __tablename__ = 'worker_deductions'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    worker_id = Column(Integer, ForeignKey('workers.id', ondelete='CASCADE'), nullable=False)
    amount = Column(Float, nullable=False)
    reason = Column(Text)
    date = Column(String)
    
    worker = relationship("Worker", back_populates="deductions")
    
    def __repr__(self):
        return f"<WorkerDeduction(id={self.id}, amount={self.amount})>"


class Attendance(Base):
    """Daily attendance record."""
    __tablename__ = 'attendance'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    worker_id = Column(Integer, ForeignKey('workers.id', ondelete='CASCADE'), nullable=False)
    project_id = Column(Integer, ForeignKey('projects.id', ondelete='SET NULL'))
    date = Column(String, nullable=False)
    status = Column(String, default='Present')  # Present, Absent, HalfDay, Leave
    
    worker = relationship("Worker", back_populates="attendance_records")
    project = relationship("Project", back_populates="attendance_records")
    
    def __repr__(self):
        return f"<Attendance(worker_id={self.worker_id}, date='{self.date}', status='{self.status}')>"


class Account(Base):
    """Financial account (bank, wallet, cash box)."""
    __tablename__ = 'accounts'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    type = Column(String)  # CashBox, Bank, Wallet
    balance = Column(Float, default=0.0)
    details = Column(Text)
    parent_id = Column(Integer, ForeignKey('accounts.id'))
    category = Column(String, default='Asset')  # Asset, Liability, Equity
    
    transactions = relationship("Transaction", back_populates="account")
    
    def __repr__(self):
        return f"<Account(id={self.id}, name='{self.name}', balance={self.balance})>"


class CostCenter(Base):
    """Cost center for project expense tracking."""
    __tablename__ = 'cost_centers'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey('projects.id', ondelete='CASCADE'), nullable=False)
    name = Column(String, nullable=False)
    budget = Column(Float, default=0)
    
    project = relationship("Project", back_populates="cost_centers")
    transactions = relationship("Transaction", back_populates="cost_center")
    
    def __repr__(self):
        return f"<CostCenter(id={self.id}, name='{self.name}')>"


class Transaction(Base):
    """Financial transaction (income/expense)."""
    __tablename__ = 'transactions'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey('projects.id', ondelete='SET NULL'))
    account_id = Column(Integer, ForeignKey('accounts.id', ondelete='CASCADE'))
    amount = Column(Float)
    category = Column(String)  # Material, Wages, Deposit, etc.
    type = Column(String)  # Income, Expense
    description = Column(Text)
    date = Column(String)
    cost_center_id = Column(Integer, ForeignKey('cost_centers.id', ondelete='SET NULL'))
    modified_at = Column(String)
    
    project = relationship("Project", back_populates="transactions")
    account = relationship("Account", back_populates="transactions")
    cost_center = relationship("CostCenter", back_populates="transactions")
    
    def __repr__(self):
        return f"<Transaction(id={self.id}, amount={self.amount}, type='{self.type}')>"


# --- New Tables for Next-Gen Features ---

class Document(Base):
    """Uploaded document for RAG system."""
    __tablename__ = 'documents'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String, nullable=False)
    filepath = Column(String, nullable=False)
    doc_type = Column(String)  # contract, blueprint, invoice
    project_id = Column(Integer, ForeignKey('projects.id', ondelete='SET NULL'))
    upload_date = Column(String)
    indexed = Column(Integer, default=0)  # 0=not indexed, 1=indexed in vector store
    
    def __repr__(self):
        return f"<Document(id={self.id}, filename='{self.filename}')>"


class SafetyViolation(Base):
    """PPE safety violation record."""
    __tablename__ = 'safety_violations'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    worker_id = Column(Integer, ForeignKey('workers.id', ondelete='SET NULL'))
    project_id = Column(Integer, ForeignKey('projects.id', ondelete='SET NULL'))
    violation_type = Column(String, nullable=False)  # no_helmet, no_vest
    confidence = Column(Float)
    image_path = Column(String)
    detected_at = Column(String)
    resolved = Column(Integer, default=0)  # 0=unresolved, 1=resolved
    
    def __repr__(self):
        return f"<SafetyViolation(id={self.id}, type='{self.violation_type}')>"


class ScheduleConstraint(Base):
    """Worker scheduling constraint for optimizer."""
    __tablename__ = 'schedule_constraints'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    worker_id = Column(Integer, ForeignKey('workers.id', ondelete='CASCADE'), nullable=False)
    constraint_type = Column(String, nullable=False)  # unavailable, preferred_project, max_hours
    value = Column(Text)  # JSON-encoded constraint data
    start_date = Column(String)
    end_date = Column(String)
    
    def __repr__(self):
        return f"<ScheduleConstraint(id={self.id}, worker_id={self.worker_id}, type='{self.constraint_type}')>"


class BIMModel(Base):
    """BIM model file reference."""
    __tablename__ = 'bim_models'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey('projects.id', ondelete='CASCADE'), nullable=False)
    filename = Column(String, nullable=False)
    filepath = Column(String, nullable=False)
    upload_date = Column(String)
    
    def __repr__(self):
        return f"<BIMModel(id={self.id}, filename='{self.filename}')>"


# --- Database Engine Factory ---

def get_engine(db_path: str = "bashmaqawal.db"):
    """Create SQLAlchemy engine for the database."""
    return create_engine(f"sqlite:///{db_path}", echo=False)


def get_session(db_path: str = "bashmaqawal.db"):
    """Create a new database session."""
    engine = get_engine(db_path)
    Session = sessionmaker(bind=engine)
    return Session()


def init_new_tables(db_path: str = "bashmaqawal.db"):
    """Initialize only the new tables (documents, safety_violations, etc.)."""
    engine = get_engine(db_path)
    # Only create tables that don't exist
    Base.metadata.create_all(engine, checkfirst=True)
