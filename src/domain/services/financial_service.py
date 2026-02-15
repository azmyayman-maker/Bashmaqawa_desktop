from src.app.container import container

class FinancialService:
    def __init__(self):
        self.account_repo = container.resolve('AccountRepository')
        self.trans_repo = container.resolve('TransactionRepository')

    def record_transaction(self, project_id, account_id, amount, category, t_type, description, date_str=None):
        """
        Records a transaction and updates the account balance atomically.
        """
        db = container.resolve('DbContext')
        # Use a transaction block
        with db.session() as cursor:
            # We manually reuse logic or call repos with shared cursor?
            # BaseRepository uses context.session() which creates NEW session.
            # To support atomic transactions across repositories, we need UnitOfWork pattern.
            # For MVP/Time constraint, we'll do it sequentially and hope for the best, 
            # OR we implement a simple UoW.
            
            # Let's use the repositories normally. If one fails, we might have inconsistency 
            # unless we wrap them in a transaction.
            # Given the BaseRepo design, let's just do it directly here for safety.
            
            # 1. Insert Transaction
            if not date_str:
                from datetime import date
                date_str = str(date.today())
                
            cursor.execute("""
                INSERT INTO transactions (project_id, account_id, amount, category, type, description, date)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (project_id, account_id, amount, category, t_type, description, date_str))
            
            # 2. Update Balance
            op = "+" if t_type == "Income" else "-"
            cursor.execute(f"UPDATE accounts SET balance = balance {op} ? WHERE id = ?", (amount, account_id))

container.register('FinancialService', FinancialService())
