"""
Database Schema Extractor for Qwen AI Engine.
Generates simplified schema descriptions for Text-to-SQL generation.
"""
import sqlite3
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class TableSchema:
    """Schema information for a database table."""
    name: str
    columns: List[Tuple[str, str]]  # (column_name, column_type)
    primary_key: Optional[str]
    foreign_keys: List[Tuple[str, str, str]]  # (column, ref_table, ref_column)
    description: str = ""


class SchemaExtractor:
    """
    Extract and simplify database schema for AI consumption.
    Focuses on key tables: workers, projects, attendance, transactions, accounts.
    """
    
    def __init__(self, db_path: str = "bashmaqawal.db"):
        """
        Initialize schema extractor.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self._schema_cache: Optional[Dict[str, TableSchema]] = None
    
    def get_schema(self, force_refresh: bool = False) -> Dict[str, TableSchema]:
        """
        Get complete database schema.
        
        Args:
            force_refresh: Force re-extraction from database
            
        Returns:
            Dict mapping table names to TableSchema objects
        """
        if self._schema_cache and not force_refresh:
            return self._schema_cache
        
        schema = {}
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # Get all tables
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
            tables = [row[0] for row in cursor.fetchall()]
            
            for table_name in tables:
                schema[table_name] = self._extract_table_schema(cursor, table_name)
            
        finally:
            conn.close()
        
        self._schema_cache = schema
        return schema
    
    def _extract_table_schema(self, cursor: sqlite3.Cursor, table_name: str) -> TableSchema:
        """Extract schema for a single table."""
        # Get column information
        cursor.execute(f"PRAGMA table_info({table_name})")
        columns = [(row[1], row[2]) for row in cursor.fetchall()]
        
        # Get primary key
        cursor.execute(f"PRAGMA table_info({table_name})")
        pk = None
        for row in cursor.fetchall():
            if row[5] == 1:  # pk column
                pk = row[1]
                break
        
        # Get foreign keys
        cursor.execute(f"PRAGMA foreign_key_list({table_name})")
        foreign_keys = [(row[3], row[2], row[4]) for row in cursor.fetchall()]
        
        # Add descriptions for key tables
        description = self._get_table_description(table_name)
        
        return TableSchema(
            name=table_name,
            columns=columns,
            primary_key=pk,
            foreign_keys=foreign_keys,
            description=description
        )
    
    def _get_table_description(self, table_name: str) -> str:
        """Get human-readable description for common tables."""
        descriptions = {
            'workers': 'Worker/employee information including name, role, daily rate, phone, IBAN, national ID, and status',
            'projects': 'Construction project details including name, client, location, area, price per meter, and status',
            'attendance': 'Daily attendance records linking workers to projects with date and status (Present, Absent, HalfDay, Leave)',
            'transactions': 'Financial transactions (income/expense) with amount, category, type, description, and date',
            'accounts': 'Financial accounts (bank, wallet, cash box) with balance and account type',
            'worker_advances': 'Cash advances given to workers with amount, reason, and date',
            'worker_deductions': 'Deductions from worker payments with amount, reason, and date',
            'worker_categories': 'Worker trade categories (carpenter, electrician, plumber, etc.)',
            'cost_centers': 'Project cost centers for expense tracking with budget allocation',
        }
        return descriptions.get(table_name, f'Database table: {table_name}')
    
    def get_simplified_schema_text(self, include_tables: Optional[List[str]] = None) -> str:
        """
        Generate a simplified schema description for AI prompts.
        
        Args:
            include_tables: List of table names to include (includes all if None)
            
        Returns:
            Human-readable schema description
        """
        schema = self.get_schema()
        
        if include_tables:
            schema = {k: v for k, v in schema.items() if k in include_tables}
        
        lines = ["# Database Schema\n"]
        
        for table_name, table_schema in schema.items():
            lines.append(f"## {table_name}")
            if table_schema.description:
                lines.append(f"{table_schema.description}\n")
            
            lines.append("Columns:")
            for col_name, col_type in table_schema.columns:
                pk_marker = " (PRIMARY KEY)" if col_name == table_schema.primary_key else ""
                lines.append(f"  - {col_name}: {col_type}{pk_marker}")
            
            if table_schema.foreign_keys:
                lines.append("\nForeign Keys:")
                for col, ref_table, ref_col in table_schema.foreign_keys:
                    lines.append(f"  - {col} → {ref_table}.{ref_col}")
            
            lines.append("")  # Empty line between tables
        
        return "\n".join(lines)
    
    def get_example_queries(self) -> List[Tuple[str, str]]:
        """
        Get example natural language queries and their SQL equivalents.
        
        Returns:
            List of (natural_language, sql) tuples
        """
        examples = [
            # Worker queries
            ("Who was absent last week?",
             "SELECT w.name, a.date FROM attendance a JOIN workers w ON a.worker_id = w.id WHERE a.status = 'Absent' AND a.date >= date('now', '-7 days')"),
            
            ("Show Ahmed's contact information",
             "SELECT name, phone, role FROM workers WHERE name LIKE '%Ahmed%'"),
            
            ("What is the total number of workers?",
             "SELECT COUNT(*) as total_workers FROM workers WHERE status = 'Active'"),
            
            # Financial queries
            ("What is the total of unpaid invoices?",
             "SELECT SUM(amount) as unpaid_total FROM transactions WHERE type = 'Expense' AND category = 'Invoice' AND date >= date('now', '-30 days')"),
            
            ("Show cash flow for this month",
             "SELECT type, SUM(amount) as total FROM transactions WHERE date >= date('now', 'start of month') GROUP BY type"),
            
            ("What is the current balance of the bank account?",
             "SELECT name, balance FROM accounts WHERE type = 'Bank'"),
            
            # Project queries
            ("Which projects are currently active?",
             "SELECT name, client_name, location FROM projects WHERE status = 'Active'"),
            
            ("Show workers assigned to Site A",
             "SELECT DISTINCT w.name, w.role FROM attendance a JOIN workers w ON a.worker_id = w.id JOIN projects p ON a.project_id = p.id WHERE p.location LIKE '%Site A%' AND a.date >= date('now', '-7 days')"),
            
            # Attendance queries
            ("How many days did Mohamed work this month?",
             "SELECT COUNT(*) as days_worked FROM attendance a JOIN workers w ON a.worker_id = w.id WHERE w.name LIKE '%Mohamed%' AND a.status IN ('Present', 'HalfDay') AND a.date >= date('now', 'start of month')"),
        ]
        
        return examples
    
    def get_key_tables(self) -> List[str]:
        """Get list of most important tables for the AI."""
        return [
            'workers',
            'projects',
            'attendance',
            'transactions',
            'accounts',
            'worker_advances',
            'worker_deductions',
            'worker_categories'
        ]
