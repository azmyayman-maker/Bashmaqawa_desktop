"""
Pydantic validation schemas for Bashmaqawal ERP.
Provides input validation and serialization for API-like interactions.
"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import date, datetime
import re


# --- Project Schemas ---

class ProjectBase(BaseModel):
    """Base project schema with common fields."""
    name: str = Field(..., min_length=1, max_length=200)
    client_name: Optional[str] = None
    location: Optional[str] = None
    area_sqm: Optional[float] = Field(None, ge=0)
    price_per_meter: Optional[float] = Field(None, ge=0)
    
    @field_validator('area_sqm', 'price_per_meter')
    @classmethod
    def must_be_positive(cls, v):
        if v is not None and v < 0:
            raise ValueError('Value must be positive')
        return v


class ProjectCreate(ProjectBase):
    """Schema for creating a new project."""
    start_date: Optional[str] = None
    status: str = Field(default='Pending', pattern='^(Pending|Active|Completed|Paused)$')


class ProjectUpdate(BaseModel):
    """Schema for updating a project (all fields optional)."""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    client_name: Optional[str] = None
    location: Optional[str] = None
    area_sqm: Optional[float] = Field(None, ge=0)
    price_per_meter: Optional[float] = Field(None, ge=0)
    status: Optional[str] = Field(None, pattern='^(Pending|Active|Completed|Paused)$')


class ProjectResponse(ProjectBase):
    """Schema for project response with computed fields."""
    id: int
    start_date: Optional[str] = None
    status: str
    total_value: Optional[float] = None
    
    class Config:
        from_attributes = True
    
    @classmethod
    def from_orm_with_value(cls, obj):
        """Create response with computed total value."""
        data = {
            'id': obj.id,
            'name': obj.name,
            'client_name': obj.client_name,
            'location': obj.location,
            'area_sqm': obj.area_sqm,
            'price_per_meter': obj.price_per_meter,
            'start_date': obj.start_date,
            'status': obj.status,
            'total_value': obj.total_value if hasattr(obj, 'total_value') else None
        }
        return cls(**data)


# --- Worker Schemas ---

class WorkerBase(BaseModel):
    """Base worker schema."""
    name: str = Field(..., min_length=1, max_length=100)
    role: Optional[str] = None
    daily_rate: Optional[float] = Field(None, ge=0)
    phone: Optional[str] = None
    national_id: Optional[str] = None
    skill_level: str = Field(default='Helper', pattern='^(Helper|Skilled|Master)$')
    category_id: Optional[int] = None
    
    @field_validator('phone')
    @classmethod
    def validate_egyptian_phone(cls, v):
        """Validate Egyptian phone number format."""
        if v and not re.match(r'^01[0-9]{9}$', v):
            raise ValueError('Phone must be Egyptian format (01XXXXXXXXX)')
        return v
    
    @field_validator('national_id')
    @classmethod  
    def validate_national_id(cls, v):
        """Validate Egyptian national ID format."""
        if v and not re.match(r'^[0-9]{14}$', v):
            raise ValueError('National ID must be 14 digits')
        return v


class WorkerCreate(WorkerBase):
    """Schema for creating a new worker."""
    status: str = Field(default='Active', pattern='^(Active|Archived)$')


class WorkerUpdate(BaseModel):
    """Schema for updating a worker."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    role: Optional[str] = None
    daily_rate: Optional[float] = Field(None, ge=0)
    phone: Optional[str] = None
    skill_level: Optional[str] = Field(None, pattern='^(Helper|Skilled|Master)$')
    status: Optional[str] = Field(None, pattern='^(Active|Archived)$')


class WorkerResponse(WorkerBase):
    """Schema for worker response."""
    id: int
    status: str
    category_name: Optional[str] = None
    
    class Config:
        from_attributes = True


# --- Attendance Schemas ---

class AttendanceBase(BaseModel):
    """Base attendance schema."""
    worker_id: int
    project_id: Optional[int] = None
    date: str  # Format: YYYY-MM-DD
    status: str = Field(default='Present', pattern='^(Present|Absent|HalfDay|Leave)$')
    
    @field_validator('date')
    @classmethod
    def validate_date_format(cls, v):
        """Validate date format."""
        try:
            datetime.strptime(v, '%Y-%m-%d')
        except ValueError:
            raise ValueError('Date must be in YYYY-MM-DD format')
        return v


class AttendanceCreate(AttendanceBase):
    """Schema for creating attendance record."""
    pass


class AttendanceBatchCreate(BaseModel):
    """Schema for batch attendance creation."""
    records: List[AttendanceCreate]


class AttendanceResponse(AttendanceBase):
    """Schema for attendance response."""
    id: int
    worker_name: Optional[str] = None
    project_name: Optional[str] = None
    
    class Config:
        from_attributes = True


# --- Financial Schemas ---

class TransactionBase(BaseModel):
    """Base transaction schema."""
    amount: float = Field(..., gt=0)
    category: Optional[str] = None
    type: str = Field(..., pattern='^(Income|Expense)$')
    description: Optional[str] = None
    date: str
    
    @field_validator('date')
    @classmethod
    def validate_date(cls, v):
        try:
            datetime.strptime(v, '%Y-%m-%d')
        except ValueError:
            raise ValueError('Date must be in YYYY-MM-DD format')
        return v


class TransactionCreate(TransactionBase):
    """Schema for creating a transaction."""
    project_id: Optional[int] = None
    account_id: int
    cost_center_id: Optional[int] = None


class TransactionResponse(TransactionBase):
    """Schema for transaction response."""
    id: int
    project_id: Optional[int] = None
    account_id: int
    project_name: Optional[str] = None
    account_name: Optional[str] = None
    
    class Config:
        from_attributes = True


# --- Safety Violation Schemas (Feature 2: PPE Detection) ---

class SafetyViolationBase(BaseModel):
    """Base safety violation schema."""
    worker_id: Optional[int] = None
    project_id: Optional[int] = None
    violation_type: str = Field(..., pattern='^(no_helmet|no_vest|no_gloves|no_boots)$')
    confidence: float = Field(..., ge=0, le=1)
    image_path: Optional[str] = None


class SafetyViolationCreate(SafetyViolationBase):
    """Schema for creating a safety violation."""
    detected_at: Optional[str] = None


class SafetyViolationResponse(SafetyViolationBase):
    """Schema for safety violation response."""
    id: int
    detected_at: str
    resolved: bool
    worker_name: Optional[str] = None
    project_name: Optional[str] = None
    
    class Config:
        from_attributes = True


# --- Document Schemas (Feature 1: RAG) ---

class DocumentBase(BaseModel):
    """Base document schema."""
    filename: str
    doc_type: Optional[str] = Field(None, pattern='^(contract|blueprint|invoice|report|other)$')
    project_id: Optional[int] = None


class DocumentCreate(DocumentBase):
    """Schema for creating a document record."""
    filepath: str


class DocumentResponse(DocumentBase):
    """Schema for document response."""
    id: int
    filepath: str
    upload_date: str
    indexed: bool
    
    class Config:
        from_attributes = True


# --- Schedule Constraint Schemas (Feature 3: Optimizer) ---

class ScheduleConstraintBase(BaseModel):
    """Base schedule constraint schema."""
    worker_id: int
    constraint_type: str = Field(..., pattern='^(unavailable|preferred_project|max_hours|skill_required)$')
    value: str  # JSON-encoded


class ScheduleConstraintCreate(ScheduleConstraintBase):
    """Schema for creating a schedule constraint."""
    start_date: Optional[str] = None
    end_date: Optional[str] = None


class ScheduleConstraintResponse(ScheduleConstraintBase):
    """Schema for constraint response."""
    id: int
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    worker_name: Optional[str] = None
    
    class Config:
        from_attributes = True


# --- Optimization Request/Response ---

class OptimizationRequest(BaseModel):
    """Request schema for resource optimization."""
    start_date: str
    end_date: str
    project_ids: Optional[List[int]] = None  # None = all active projects
    worker_ids: Optional[List[int]] = None   # None = all active workers
    objective: str = Field(default='minimize_cost', pattern='^(minimize_cost|maximize_utilization|balance_workload)$')


class OptimizationResult(BaseModel):
    """Response schema for optimization result."""
    success: bool
    message: str
    schedule: Optional[List[dict]] = None  # [{worker_id, project_id, date}, ...]
    metrics: Optional[dict] = None  # {total_cost, utilization_rate, etc.}
