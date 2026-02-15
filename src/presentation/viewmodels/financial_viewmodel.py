from PySide6.QtCore import Signal
from src.presentation.viewmodels.base_viewmodel import BaseViewModel
from src.app.container import container

class FinancialViewModel(BaseViewModel):
    accounts_changed = Signal(list)
    transactions_changed = Signal(list)
    cashflow_changed = Signal(list)
    
    def __init__(self):
        super().__init__()
        self.account_repo = container.resolve('AccountRepository')
        self.trans_repo = container.resolve('TransactionRepository')
        self.fin_service = container.resolve('FinancialService')
        
    def load_data(self):
        self.is_busy = True
        try:
            accounts = self.account_repo.get_all()
            self.accounts_changed.emit(accounts)
            
            transactions = self.trans_repo.get_recent(20)
            self.transactions_changed.emit(transactions)
            
            cashflow = self.trans_repo.get_monthly_cashflow()
            self.cashflow_changed.emit(cashflow)
        except Exception as e:
            self.error_occurred.emit(str(e))
        finally:
            self.is_busy = False

    def add_transaction(self, data):
        self.is_busy = True
        try:
            self.fin_service.record_transaction(
                data.get('project_id'),
                data['account_id'],
                float(data['amount']),
                data['category'],
                data['type'],
                data['description']
            )
            self.load_data() # Reload
        except Exception as e:
            self.error_occurred.emit(f"Failed: {str(e)}")
        finally:
            self.is_busy = False
