from src.data.repositories.base_repository import BaseRepository
from datetime import date

class TransactionRepository(BaseRepository):
    def get_recent(self, limit=10):
        query = """
            SELECT t.*, a.name as account_name 
            FROM transactions t
            JOIN accounts a ON t.account_id = a.id
            ORDER BY t.date DESC, t.id DESC LIMIT ?
        """
        return self.execute_query(query, (limit,))

    def get_by_project(self, project_id):
        return self.execute_query("SELECT * FROM transactions WHERE project_id = ?", (project_id,))

    def add(self, project_id, account_id, amount, category, t_type, description, date_str=None):
        if not date_str:
            date_str = str(date.today())
            
        query = """
            INSERT INTO transactions (project_id, account_id, amount, category, type, description, date)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        self.execute_non_query(query, (project_id, account_id, amount, category, t_type, description, date_str))
        return self.execute_scalar("SELECT last_insert_rowid()")

    def get_monthly_cashflow(self, months=6):
        query = """
            SELECT strftime('%Y-%m', date) as month,
                   SUM(CASE WHEN type = 'Income' THEN amount ELSE 0 END) as income,
                   SUM(CASE WHEN type = 'Expense' THEN amount ELSE 0 END) as expense
            FROM transactions
            WHERE date >= date('now', '-' || ? || ' months')
            GROUP BY month
            ORDER BY month ASC
        """
        return self.execute_query(query, (str(months),))
