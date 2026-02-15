"""
Scheduling Constraints for Resource Optimization.
Defines worker availability, project requirements, and scheduling rules.
"""
from dataclasses import dataclass, field
from typing import List, Optional, Set
from datetime import date, datetime, timedelta
import json


@dataclass
class WorkerConstraint:
    """
    Constraints for a single worker's availability and preferences.
    """
    worker_id: int
    worker_name: str
    
    # Availability constraints
    unavailable_dates: Set[date] = field(default_factory=set)
    max_hours_per_day: int = 8
    max_days_per_week: int = 6
    
    # Day-of-week restrictions (0=Monday, 6=Sunday)
    blocked_weekdays: Set[int] = field(default_factory=set)
    
    # Project preferences
    preferred_projects: List[int] = field(default_factory=list)
    excluded_projects: List[int] = field(default_factory=list)
    
    # Skill constraints
    skill_level: str = "Helper"  # Helper, Skilled, Master
    specializations: List[str] = field(default_factory=list)
    
    # Cost
    daily_rate: float = 0.0
    
    def is_available(self, check_date: date) -> bool:
        """Check if worker is available on a given date."""
        if check_date in self.unavailable_dates:
            return False
        if check_date.weekday() in self.blocked_weekdays:
            return False
        return True
    
    def can_work_on_project(self, project_id: int) -> bool:
        """Check if worker can work on a project."""
        if project_id in self.excluded_projects:
            return False
        return True
    
    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "worker_id": self.worker_id,
            "worker_name": self.worker_name,
            "unavailable_dates": [d.isoformat() for d in self.unavailable_dates],
            "max_hours_per_day": self.max_hours_per_day,
            "max_days_per_week": self.max_days_per_week,
            "blocked_weekdays": list(self.blocked_weekdays),
            "preferred_projects": self.preferred_projects,
            "excluded_projects": self.excluded_projects,
            "skill_level": self.skill_level,
            "specializations": self.specializations,
            "daily_rate": self.daily_rate
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'WorkerConstraint':
        """Create from dictionary."""
        return cls(
            worker_id=data["worker_id"],
            worker_name=data["worker_name"],
            unavailable_dates={date.fromisoformat(d) for d in data.get("unavailable_dates", [])},
            max_hours_per_day=data.get("max_hours_per_day", 8),
            max_days_per_week=data.get("max_days_per_week", 6),
            blocked_weekdays=set(data.get("blocked_weekdays", [])),
            preferred_projects=data.get("preferred_projects", []),
            excluded_projects=data.get("excluded_projects", []),
            skill_level=data.get("skill_level", "Helper"),
            specializations=data.get("specializations", []),
            daily_rate=data.get("daily_rate", 0.0)
        )


@dataclass
class ProjectConstraint:
    """
    Constraints for a project's worker requirements.
    """
    project_id: int
    project_name: str
    
    # Worker requirements
    min_workers: int = 1
    max_workers: int = 10
    required_workers: int = 2  # Optimal number
    
    # Skill requirements
    required_skills: List[str] = field(default_factory=list)
    min_skilled_workers: int = 0
    min_master_workers: int = 0
    
    # Timeline
    start_date: Optional[date] = None
    deadline: Optional[date] = None
    
    # Priority (higher = more important)
    priority: int = 1
    
    # Status
    is_active: bool = True
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "project_id": self.project_id,
            "project_name": self.project_name,
            "min_workers": self.min_workers,
            "max_workers": self.max_workers,
            "required_workers": self.required_workers,
            "required_skills": self.required_skills,
            "min_skilled_workers": self.min_skilled_workers,
            "min_master_workers": self.min_master_workers,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "priority": self.priority,
            "is_active": self.is_active
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'ProjectConstraint':
        """Create from dictionary."""
        return cls(
            project_id=data["project_id"],
            project_name=data["project_name"],
            min_workers=data.get("min_workers", 1),
            max_workers=data.get("max_workers", 10),
            required_workers=data.get("required_workers", 2),
            required_skills=data.get("required_skills", []),
            min_skilled_workers=data.get("min_skilled_workers", 0),
            min_master_workers=data.get("min_master_workers", 0),
            start_date=date.fromisoformat(data["start_date"]) if data.get("start_date") else None,
            deadline=date.fromisoformat(data["deadline"]) if data.get("deadline") else None,
            priority=data.get("priority", 1),
            is_active=data.get("is_active", True)
        )


@dataclass
class SchedulingObjective:
    """
    Optimization objective configuration.
    """
    # Weights for multi-objective optimization
    minimize_cost: float = 1.0
    maximize_utilization: float = 1.0
    balance_workload: float = 0.5
    respect_preferences: float = 0.3
    
    # Penalties
    overtime_penalty: float = 2.0
    understaffing_penalty: float = 10.0
    overstaffing_penalty: float = 1.0
    
    def to_dict(self) -> dict:
        return {
            "minimize_cost": self.minimize_cost,
            "maximize_utilization": self.maximize_utilization,
            "balance_workload": self.balance_workload,
            "respect_preferences": self.respect_preferences,
            "overtime_penalty": self.overtime_penalty,
            "understaffing_penalty": self.understaffing_penalty,
            "overstaffing_penalty": self.overstaffing_penalty
        }


@dataclass
class ScheduleEntry:
    """
    A single assignment in the schedule.
    """
    worker_id: int
    project_id: int
    date: date
    hours: int = 8
    
    worker_name: str = ""
    project_name: str = ""
    
    def to_dict(self) -> dict:
        return {
            "worker_id": self.worker_id,
            "project_id": self.project_id,
            "date": self.date.isoformat(),
            "hours": self.hours,
            "worker_name": self.worker_name,
            "project_name": self.project_name
        }


@dataclass
class ScheduleResult:
    """
    Result of schedule optimization.
    """
    success: bool
    message: str
    schedule: List[ScheduleEntry] = field(default_factory=list)
    
    # Metrics
    total_cost: float = 0.0
    utilization_rate: float = 0.0
    conflicts_resolved: int = 0
    solve_time_seconds: float = 0.0
    
    # Per-worker stats
    worker_assignments: dict = field(default_factory=dict)
    
    # Per-project stats
    project_coverage: dict = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        return {
            "success": self.success,
            "message": self.message,
            "schedule": [e.to_dict() for e in self.schedule],
            "total_cost": self.total_cost,
            "utilization_rate": self.utilization_rate,
            "conflicts_resolved": self.conflicts_resolved,
            "solve_time_seconds": self.solve_time_seconds,
            "worker_assignments": self.worker_assignments,
            "project_coverage": self.project_coverage
        }
    
    def get_schedule_for_date(self, target_date: date) -> List[ScheduleEntry]:
        """Get all assignments for a specific date."""
        return [e for e in self.schedule if e.date == target_date]
    
    def get_schedule_for_worker(self, worker_id: int) -> List[ScheduleEntry]:
        """Get all assignments for a specific worker."""
        return [e for e in self.schedule if e.worker_id == worker_id]
    
    def get_schedule_for_project(self, project_id: int) -> List[ScheduleEntry]:
        """Get all assignments for a specific project."""
        return [e for e in self.schedule if e.project_id == project_id]
