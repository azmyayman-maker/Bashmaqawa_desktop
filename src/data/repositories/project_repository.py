from src.data.repositories.base_repository import BaseRepository
from datetime import date

class ProjectRepository(BaseRepository):
    def get_all(self):
        return self.execute_query("SELECT * FROM projects")

    def get_active(self):
        return self.execute_query("SELECT * FROM projects WHERE status = 'Active'")

    def get_by_id(self, project_id: int):
        result = self.execute_query("SELECT * FROM projects WHERE id = ?", (project_id,))
        return result[0] if result else None

    def add(self, name, client, location, area, price, status):
        query = """
            INSERT INTO projects (name, client_name, location, area_sqm, price_per_meter, start_date, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        self.execute_non_query(query, (name, client, location, area, price, str(date.today()), status))

    def update(self, project_id, name, client, location, area, price, status):
        query = """
            UPDATE projects 
            SET name = ?, client_name = ?, location = ?, area_sqm = ?, price_per_meter = ?, status = ?
            WHERE id = ?
        """
        self.execute_non_query(query, (name, client, location, area, price, status, project_id))

    def update_status(self, project_id, status):
        self.execute_non_query("UPDATE projects SET status = ? WHERE id = ?", (status, project_id))

    def delete(self, project_id):
        self.execute_non_query("DELETE FROM projects WHERE id = ?", (project_id,))
