from PySide6.QtCore import Signal, Slot
from src.presentation.viewmodels.base_viewmodel import BaseViewModel
from src.app.container import container

class ProjectViewModel(BaseViewModel):
    projects_changed = Signal(list)  # Emits list of dicts
    
    def __init__(self):
        super().__init__()
        self.repository = container.resolve('ProjectRepository')
        self._projects = []

    def load_projects(self):
        """Fetches all projects from DB and updates view."""
        self.is_busy = True
        try:
            self._projects = self.repository.get_all()
            self.projects_changed.emit(self._projects)
        except Exception as e:
            self.error_occurred.emit(str(e))
        finally:
            self.is_busy = False

    def filter_projects(self, status=None, search_text=""):
        """Filters in-memory projects."""
        filtered = self._projects
        
        if status and status != "All":
            filtered = [p for p in filtered if p['status'] == status]
            
        if search_text:
            search_text = search_text.lower()
            filtered = [p for p in filtered if search_text in p['name'].lower() or search_text in p['client_name'].lower()]
            
        self.projects_changed.emit(filtered)

    def add_project(self, data):
        """Adds a new project."""
        self.is_busy = True
        try:
            self.repository.add(
                data['name'], 
                data['client_name'], 
                data['location'], 
                float(data['area_sqm']), 
                float(data['price_per_meter']), 
                data['status']
            )
            self.load_projects()  # Reload to show new
        except Exception as e:
            self.error_occurred.emit(f"Failed to add project: {str(e)}")
        finally:
            self.is_busy = False
    
    def delete_project(self, project_id):
        try:
            self.repository.delete(project_id)
            self.load_projects()
        except Exception as e:
            self.error_occurred.emit(f"Failed to delete: {str(e)}")

    def get_stats(self):
        """Returns tuple: (total_projects, active_count, completed_count)"""
        total = len(self._projects)
        active = sum(1 for p in self._projects if p['status'] == 'Active')
        completed = sum(1 for p in self._projects if p['status'] == 'Completed')
        return total, active, completed
