from src.data.repositories.base_repository import BaseRepository

class WorkerRepository(BaseRepository):
    def get_all(self):
        return self.execute_query("SELECT * FROM workers WHERE status = 'Active' OR status IS NULL")

    def get_by_id(self, worker_id):
        result = self.execute_query("SELECT * FROM workers WHERE id = ?", (worker_id,))
        return result[0] if result else None
    
    def add(self, name, role, daily_rate, phone, national_id=None, skill_level='Helper'):
        query = """
            INSERT INTO workers (name, role, daily_rate, phone, national_id, skill_level, status)
            VALUES (?, ?, ?, ?, ?, ?, 'Active')
        """
        self.execute_non_query(query, (name, role, daily_rate, phone, national_id, skill_level))

    def update(self, worker_id, name, role, daily_rate, phone, national_id, skill_level):
        query = """
            UPDATE workers 
            SET name = ?, role = ?, daily_rate = ?, phone = ?, national_id = ?, skill_level = ?
            WHERE id = ?
        """
        self.execute_non_query(query, (name, role, daily_rate, phone, national_id, skill_level, worker_id))

    def delete(self, worker_id):
        # Soft delete
        self.execute_non_query("UPDATE workers SET status = 'Archive' WHERE id = ?", (worker_id,))

    # Expense related (Advance/Deduction) could go here or in FinancialRepo.
    # Let's put basic specialized worker finance here.
    def add_advance(self, worker_id, amount, reason=""):
        self.execute_non_query("""
            INSERT INTO worker_advances (worker_id, amount, reason, date) 
            VALUES (?, ?, ?, date('now'))
        """, (worker_id, amount, reason))

    def get_advances_total(self, worker_id):
        return self.execute_scalar("SELECT COALESCE(SUM(amount), 0) FROM worker_advances WHERE worker_id = ?", (worker_id,))
