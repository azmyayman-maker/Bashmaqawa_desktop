"""
Database Tools for Qwen AI Function Calling.
Provides high-level database access methods for specialized agents.
"""
import sqlite3
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta


class DatabaseTools:
    """
    High-level database access methods for AI agents.
    All methods return structured data ready for AI consumption.
    """
    
    def __init__(self, db_path: str = "bashmaqawal.db"):
        """
        Initialize database tools.
        
        Args:
            db_path: Path to SQLite database
        """
        self.db_path = db_path
    
    def _execute_query(self, sql: str, params: tuple = ()) -> List[Dict[str, Any]]:
        """
        Execute SQL query and return results as list of dicts.
        
        Args:
            sql: SQL query
            params: Query parameters
            
        Returns:
            List of result rows as dictionaries
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()
    
    # ==================== Worker/HR Tools ====================
    
    def get_worker_info(self, worker_name: str, include_sensitive: bool = False) -> Optional[Dict[str, Any]]:
        """
        Get worker information by name.
        
        Args:
            worker_name: Worker name (partial match supported)
            include_sensitive: Include IBAN and national ID
            
        Returns:
            Worker info dict or None if not found
        """
        if include_sensitive:
            sql = """
                SELECT id, name, role, daily_rate, phone, iban, national_id, 
                       skill_level, status, category_id
                FROM workers 
                WHERE name LIKE ?
                LIMIT 1
            """
        else:
            sql = """
                SELECT id, name, role, daily_rate, phone, skill_level, status
                FROM workers 
                WHERE name LIKE ?
                LIMIT 1
            """
        
        results = self._execute_query(sql, (f'%{worker_name}%',))
        return results[0] if results else None
    
    def get_absent_workers(self, days_ago: int = 7) -> List[Dict[str, Any]]:
        """
        Get workers who were absent in the last N days.
        
        Args:
            days_ago: Number of days to look back
            
        Returns:
            List of absent worker records with dates
        """
        sql = """
            SELECT w.name, w.role, a.date, a.status
            FROM attendance a
            JOIN workers w ON a.worker_id = w.id
            WHERE a.status = 'Absent' 
              AND a.date >= date('now', ? || ' days')
            ORDER BY a.date DESC
        """
        
        return self._execute_query(sql, (f'-{days_ago}',))
    
    def get_worker_attendance_count(self, worker_name: str, days_ago: int = 30) -> int:
        """
        Count work days for a worker in the last N days.
        
        Args:
            worker_name: Worker name
            days_ago: Number of days to look back
            
        Returns:
            Number of work days
        """
        sql = """
            SELECT COUNT(*) as count
            FROM attendance a
            JOIN workers w ON a.worker_id = w.id
            WHERE w.name LIKE ?
              AND a.status IN ('Present', 'HalfDay')
              AND a.date >= date('now', ? || ' days')
        """
        
        results = self._execute_query(sql, (f'%{worker_name}%', f'-{days_ago}'))
        return results[0]['count'] if results else 0
    
    def get_all_active_workers(self) -> List[Dict[str, Any]]:
        """Get all active workers with basic info."""
        sql = """
            SELECT id, name, role, daily_rate, phone, skill_level
            FROM workers
            WHERE status = 'Active'
            ORDER BY name
        """
        return self._execute_query(sql)
    
    # ==================== Financial Tools ====================
    
    def get_account_balance(self, account_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get account balance(s).
        
        Args:
            account_name: Specific account name (returns all if None)
            
        Returns:
            List of account balances
        """
        if account_name:
            sql = "SELECT name, type, balance FROM accounts WHERE name LIKE ?"
            return self._execute_query(sql, (f'%{account_name}%',))
        else:
            sql = "SELECT name, type, balance FROM accounts ORDER BY type, name"
            return self._execute_query(sql)
    
    def get_unpaid_invoices(self) -> Dict[str, Any]:
        """
        Get summary of unpaid invoices.
        
        Returns:
            Dict with 'total', 'count', and 'invoices' list
        """
        sql = """
            SELECT 
                SUM(amount) as total,
                COUNT(*) as count
            FROM transactions
            WHERE type = 'Expense' 
              AND category = 'Invoice'
              AND date >= date('now', '-90 days')
        """
        
        summary = self._execute_query(sql)[0]
        
        # Get individual invoices
        sql_detail = """
            SELECT amount, description, date, project_id
            FROM transactions
            WHERE type = 'Expense' 
              AND category = 'Invoice'
              AND date >= date('now', '-90 days')
            ORDER BY date DESC
            LIMIT 10
        """
        
        invoices = self._execute_query(sql_detail)
        
        return {
            'total': summary['total'] or 0,
            'count': summary['count'] or 0,
            'invoices': invoices
        }
    
    def get_cash_flow(self, days_ago: int = 30) -> Dict[str, Any]:
        """
        Get cash flow summary (income vs expense).
        
        Args:
            days_ago: Number of days to analyze
            
        Returns:
            Dict with 'income', 'expense', 'net', and 'transactions'
        """
        sql = """
            SELECT 
                type,
                SUM(amount) as total,
                COUNT(*) as count
            FROM transactions
            WHERE date >= date('now', ? || ' days')
            GROUP BY type
        """
        
        results = self._execute_query(sql, (f'-{days_ago}',))
        
        income = 0
        expense = 0
        
        for row in results:
            if row['type'] == 'Income':
                income = row['total']
            elif row['type'] == 'Expense':
                expense = row['total']
        
        return {
            'income': income,
            'expense': expense,
            'net': income - expense,
            'period_days': days_ago,
            'breakdown': results
        }
    
    # ==================== Project Tools ====================
    
    def get_active_projects(self) -> List[Dict[str, Any]]:
        """Get all active projects."""
        sql = """
            SELECT id, name, client_name, location, status, start_date,
                   area_sqm, price_per_meter
            FROM projects
            WHERE status IN ('Active', 'Pending')
            ORDER BY start_date DESC
        """
        return self._execute_query(sql)
    
    def get_project_info(self, project_name: str) -> Optional[Dict[str, Any]]:
        """
        Get project information by name.
        
        Args:
            project_name: Project name (partial match supported)
            
        Returns:
            Project info dict or None if not found
        """
        sql = """
            SELECT id, name, client_name, location, status, start_date,
                   area_sqm, price_per_meter
            FROM projects
            WHERE name LIKE ?
            LIMIT 1
        """
        
        results = self._execute_query(sql, (f'%{project_name}%',))
        return results[0] if results else None
    
    def get_workers_on_project(self, project_name: str, days_ago: int = 7) -> List[Dict[str, Any]]:
        """
        Get workers assigned to a project in the last N days.
        
        Args:
            project_name: Project name
            days_ago: Number of days to look back
            
        Returns:
            List of workers with their roles
        """
        sql = """
            SELECT DISTINCT w.name, w.role, w.skill_level, COUNT(a.id) as days_worked
            FROM attendance a
            JOIN workers w ON a.worker_id = w.id
            JOIN projects p ON a.project_id = p.id
            WHERE p.name LIKE ?
              AND a.date >= date('now', ? || ' days')
              AND a.status IN ('Present', 'HalfDay')
            GROUP BY w.id, w.name, w.role, w.skill_level
            ORDER BY days_worked DESC
        """
        
        return self._execute_query(sql, (f'%{project_name}%', f'-{days_ago}'))
    
    def get_project_expenses(self, project_name: str) -> Dict[str, Any]:
        """
        Get total expenses for a project.
        
        Args:
            project_name: Project name
            
        Returns:
            Dict with 'total', 'count', and 'expenses' list
        """
        # First get project ID
        project = self.get_project_info(project_name)
        if not project:
            return {'total': 0, 'count': 0, 'expenses': []}
        
        project_id = project['id']
        
        sql = """
            SELECT 
                SUM(amount) as total,
                COUNT(*) as count
            FROM transactions
            WHERE project_id = ? AND type = 'Expense'
        """
        
        summary = self._execute_query(sql, (project_id,))[0]
        
        # Get expense details
        sql_detail = """
            SELECT amount, category, description, date
            FROM transactions
            WHERE project_id = ? AND type = 'Expense'
            ORDER BY date DESC
            LIMIT 20
        """
        
        expenses = self._execute_query(sql_detail, (project_id,))
        
        return {
            'total': summary['total'] or 0,
            'count': summary['count'] or 0,
            'expenses': expenses,
            'project_name': project['name']
        }
    
    # ==================== General Tools ====================
    
    def execute_safe_sql(self, sql: str) -> List[Dict[str, Any]]:
        """
        Execute arbitrary read-only SQL (for advanced use).
        
        Args:
            sql: SQL query (must be SELECT only)
            
        Returns:
            Query results
            
        Raises:
            ValueError: If SQL is not a SELECT statement
        """
        if not sql.strip().upper().startswith('SELECT'):
            raise ValueError("Only SELECT queries are allowed")
        
        return self._execute_query(sql)
