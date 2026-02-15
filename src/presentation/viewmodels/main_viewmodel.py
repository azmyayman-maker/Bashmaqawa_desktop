from src.presentation.viewmodels.base_viewmodel import BaseViewModel
from src.app.container import container
from src.data.db_context import DbContext
from src.data.repositories.project_repository import ProjectRepository
from src.data.repositories.account_repository import AccountRepository
from src.data.repositories.transaction_repository import TransactionRepository
import src.domain.services.financial_service # Auto-register service

class MainViewModel(BaseViewModel):
    def __init__(self):
        super().__init__()
        self.init_services()
    
    def init_services(self):
        """Initialize core services and register to DI Container."""
        db_context = DbContext()
        project_repo = ProjectRepository(db_context)
        account_repo = AccountRepository(db_context)
        trans_repo = TransactionRepository(db_context)
        
        container.register('DbContext', db_context)
        container.register('ProjectRepository', project_repo)
        container.register('AccountRepository', account_repo)
        container.register('TransactionRepository', trans_repo)
        
        # Worker Repo
        from src.data.repositories.worker_repository import WorkerRepository
        container.register('WorkerRepository', WorkerRepository(db_context))
        
        # Initialize AI Services (Lazy load to speed up startup?)
        # For now, eager load
        try:
            from src.infrastructure.ai.rag_service import RAGService
            from src.infrastructure.ai.vision_service import VisionService
            container.register('RAGService', RAGService())
            container.register('VisionService', VisionService())
        except Exception as e:
            print(f"Warning: AI Services failed to load: {e}")
        
        # Test connection
        try:
            db_context.get_connection().close()
            print("Database Connected Successfully")
        except Exception as e:
            self.error_occurred.emit(f"DB Error: {str(e)}")
