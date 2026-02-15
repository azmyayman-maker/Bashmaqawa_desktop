"""
Async Database Manager for Bashmaqawal ERP.
Runs heavy database operations in QThread to keep UI responsive.
"""
from PySide6.QtCore import QThread, Signal, QObject
from sqlalchemy.orm import Session
from typing import Callable, Any, Optional, List
from .models import (
    get_session, get_engine, init_new_tables,
    Project, Worker, Attendance, Transaction, Account,
    Document, SafetyViolation, ScheduleConstraint, BIMModel
)


class DatabaseWorker(QThread):
    """
    QThread worker for executing database operations asynchronously.
    Emits result_ready with the operation result or error_occurred on failure.
    """
    result_ready = Signal(object)
    error_occurred = Signal(str)
    
    def __init__(self, operation: Callable, *args, **kwargs):
        super().__init__()
        self.operation = operation
        self.args = args
        self.kwargs = kwargs
    
    def run(self):
        """Execute the database operation in background thread."""
        try:
            result = self.operation(*self.args, **self.kwargs)
            self.result_ready.emit(result)
        except Exception as e:
            self.error_occurred.emit(str(e))


class AsyncDatabaseManager(QObject):
    """
    Async wrapper around database operations.
    All methods return immediately and call callbacks when complete.
    """
    
    def __init__(self, db_path: str = "bashmaqawal.db"):
        super().__init__()
        self.db_path = db_path
        self._active_workers: List[DatabaseWorker] = []
        
        # Initialize new tables on first use
        init_new_tables(db_path)
    
    def _get_session(self) -> Session:
        """Create a new session (called in worker thread)."""
        return get_session(self.db_path)
    
    def run_async(self, operation: Callable, callback: Callable, 
                  error_callback: Optional[Callable] = None, *args) -> DatabaseWorker:
        """
        Run a database operation asynchronously.
        
        Args:
            operation: Function to execute (receives session as first arg)
            callback: Called with result on success
            error_callback: Called with error message on failure
            *args: Additional arguments passed to operation
        
        Returns:
            DatabaseWorker thread instance
        """
        def wrapped_operation(*args):
            session = self._get_session()
            try:
                result = operation(session, *args)
                session.commit()
                return result
            except Exception as e:
                session.rollback()
                raise e
            finally:
                session.close()
        
        worker = DatabaseWorker(wrapped_operation, *args)
        worker.result_ready.connect(callback)
        if error_callback:
            worker.error_occurred.connect(error_callback)
        else:
            worker.error_occurred.connect(self._default_error_handler)
        
        # Keep reference to prevent garbage collection
        self._active_workers.append(worker)
        worker.finished.connect(lambda: self._cleanup_worker(worker))
        
        worker.start()
        return worker
    
    def _cleanup_worker(self, worker: DatabaseWorker):
        """Remove finished worker from active list."""
        if worker in self._active_workers:
            self._active_workers.remove(worker)
    
    def _default_error_handler(self, error_msg: str):
        """Default error handler - prints to console."""
        print(f"[AsyncDB Error] {error_msg}")
    
    # --- Convenience Methods for Common Operations ---
    
    def get_all_projects_async(self, callback: Callable):
        """Fetch all projects asynchronously."""
        def operation(session):
            return session.query(Project).all()
        return self.run_async(operation, callback)
    
    def get_active_projects_async(self, callback: Callable):
        """Fetch active projects asynchronously."""
        def operation(session):
            return session.query(Project).filter(Project.status == 'Active').all()
        return self.run_async(operation, callback)
    
    def get_all_workers_async(self, callback: Callable):
        """Fetch all active workers asynchronously."""
        def operation(session):
            return session.query(Worker).filter(Worker.status == 'Active').all()
        return self.run_async(operation, callback)
    
    def get_attendance_by_date_async(self, date_str: str, callback: Callable):
        """Fetch attendance for a specific date asynchronously."""
        def operation(session, date_str):
            return session.query(Attendance).filter(Attendance.date == date_str).all()
        return self.run_async(operation, callback, None, date_str)
    
    def add_safety_violation_async(self, violation_data: dict, callback: Callable):
        """Add a safety violation record asynchronously."""
        def operation(session, data):
            violation = SafetyViolation(**data)
            session.add(violation)
            session.flush()
            return violation.id
        return self.run_async(operation, callback, None, violation_data)
    
    def get_unresolved_violations_async(self, callback: Callable):
        """Fetch unresolved safety violations asynchronously."""
        def operation(session):
            return session.query(SafetyViolation).filter(
                SafetyViolation.resolved == 0
            ).all()
        return self.run_async(operation, callback)
    
    def add_document_async(self, doc_data: dict, callback: Callable):
        """Add a document record asynchronously."""
        def operation(session, data):
            doc = Document(**data)
            session.add(doc)
            session.flush()
            return doc.id
        return self.run_async(operation, callback, None, doc_data)
    
    def get_unindexed_documents_async(self, callback: Callable):
        """Fetch documents not yet indexed in vector store."""
        def operation(session):
            return session.query(Document).filter(Document.indexed == 0).all()
        return self.run_async(operation, callback)
    
    def mark_document_indexed_async(self, doc_id: int, callback: Callable):
        """Mark a document as indexed."""
        def operation(session, doc_id):
            doc = session.query(Document).filter(Document.id == doc_id).first()
            if doc:
                doc.indexed = 1
            return True
        return self.run_async(operation, callback, None, doc_id)
    
    def get_schedule_constraints_async(self, worker_ids: Optional[List[int]], callback: Callable):
        """Fetch schedule constraints for specified workers."""
        def operation(session, worker_ids):
            query = session.query(ScheduleConstraint)
            if worker_ids:
                query = query.filter(ScheduleConstraint.worker_id.in_(worker_ids))
            return query.all()
        return self.run_async(operation, callback, None, worker_ids)
    
    def save_optimized_schedule_async(self, schedule: List[dict], callback: Callable):
        """Save optimized schedule as attendance records."""
        def operation(session, schedule):
            for entry in schedule:
                attendance = Attendance(
                    worker_id=entry['worker_id'],
                    project_id=entry['project_id'],
                    date=entry['date'],
                    status='Scheduled'  # Special status for optimizer-generated
                )
                session.add(attendance)
            return len(schedule)
        return self.run_async(operation, callback, None, schedule)


# --- Synchronous fallback for simple operations ---

class SyncDatabaseManager:
    """
    Synchronous database manager for simple/quick operations.
    Use AsyncDatabaseManager for heavy queries.
    """
    
    def __init__(self, db_path: str = "bashmaqawal.db"):
        self.db_path = db_path
        init_new_tables(db_path)
    
    def get_session(self) -> Session:
        return get_session(self.db_path)
    
    def add_document(self, filename: str, filepath: str, 
                     doc_type: str = None, project_id: int = None) -> int:
        """Add a document record synchronously."""
        from datetime import datetime
        session = self.get_session()
        try:
            doc = Document(
                filename=filename,
                filepath=filepath,
                doc_type=doc_type,
                project_id=project_id,
                upload_date=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                indexed=0
            )
            session.add(doc)
            session.commit()
            return doc.id
        finally:
            session.close()
    
    def add_safety_violation(self, violation_type: str, confidence: float,
                             image_path: str = None, worker_id: int = None,
                             project_id: int = None) -> int:
        """Add a safety violation synchronously."""
        from datetime import datetime
        session = self.get_session()
        try:
            violation = SafetyViolation(
                worker_id=worker_id,
                project_id=project_id,
                violation_type=violation_type,
                confidence=confidence,
                image_path=image_path,
                detected_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                resolved=0
            )
            session.add(violation)
            session.commit()
            return violation.id
        finally:
            session.close()
    
    def get_all_violations(self, resolved: bool = None) -> List[SafetyViolation]:
        """Get safety violations with optional filter."""
        session = self.get_session()
        try:
            query = session.query(SafetyViolation)
            if resolved is not None:
                query = query.filter(SafetyViolation.resolved == (1 if resolved else 0))
            return query.all()
        finally:
            session.close()
