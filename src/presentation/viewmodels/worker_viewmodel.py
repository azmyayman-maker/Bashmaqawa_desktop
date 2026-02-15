from PySide6.QtCore import Signal
from src.presentation.viewmodels.base_viewmodel import BaseViewModel
from src.app.container import container

class WorkerViewModel(BaseViewModel):
    workers_changed = Signal(list)
    
    def __init__(self):
        super().__init__()
        self.repository = container.resolve('WorkerRepository')
        self._workers = []

    def load_workers(self):
        self.is_busy = True
        try:
            self._workers = self.repository.get_all()
            self.workers_changed.emit(self._workers)
        except Exception as e:
            self.error_occurred.emit(str(e))
        finally:
            self.is_busy = False

    def add_worker(self, data):
        self.is_busy = True
        try:
            self.repository.add(
                data['name'],
                data['role'],
                float(data['daily_rate']),
                data['phone'],
                data.get('national_id'),
                data.get('skill_level', 'Helper')
            )
            self.load_workers()
        except Exception as e:
            self.error_occurred.emit(str(e))
        finally:
            self.is_busy = False

    def delete_worker(self, worker_id):
        try:
            self.repository.delete(worker_id)
            self.load_workers()
        except Exception as e:
            self.error_occurred.emit(str(e))
