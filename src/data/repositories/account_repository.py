from src.data.repositories.base_repository import BaseRepository

class AccountRepository(BaseRepository):
    def get_all(self):
        return self.execute_query("SELECT * FROM accounts")

    def get_by_category(self, category):
        return self.execute_query("SELECT * FROM accounts WHERE category = ?", (category,))

    def get_by_id(self, account_id):
        result = self.execute_query("SELECT * FROM accounts WHERE id = ?", (account_id,))
        return result[0] if result else None
        
    def add(self, name, acc_type, balance, details, category='Asset'):
        query = """
            INSERT INTO accounts (name, type, balance, details, category)
            VALUES (?, ?, ?, ?, ?)
        """
        self.execute_non_query(query, (name, acc_type, balance, details, category))
        
    def update_balance(self, account_id, amount, is_credit=True):
        """
        Updates balance. 
        is_credit=True means adding to balance (Income).
        is_credit=False means subtracting (Expense).
        """
        op = "+" if is_credit else "-"
        query = f"UPDATE accounts SET balance = balance {op} ? WHERE id = ?"
        self.execute_non_query(query, (amount, account_id))

    def delete(self, account_id):
        # Validation checks should be in Service/VM or here?
        # For simple repo, just try delete. SQLite will error if FK constraint.
        self.execute_non_query("DELETE FROM accounts WHERE id = ?", (account_id,))
