import sqlite3
import random
import os
from datetime import datetime, timedelta

DB_NAME = "bashmaqawal.db"

def init_db():
    start_db = False
    if not os.path.exists(DB_NAME):
        start_db = True
        
    with get_connection() as conn:
        cursor = conn.cursor()

        # --- Worker Categories Table (فئات العمال) ---
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS worker_categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT
            )
        ''')

        # --- Projects Table (Al-Shoghlana) ---
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                client_name TEXT,
                location TEXT,
                area_sqm REAL,
                price_per_meter REAL,
                start_date TEXT,
                status TEXT DEFAULT 'Pending' -- Pending, Active, Completed, Paused
            )
        ''')

        # --- Workers Table (Al-Omala) - Extended ---
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS workers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                role TEXT,
                daily_rate REAL,
                phone TEXT,
                national_id TEXT,
                skill_level TEXT DEFAULT 'Helper',
                status TEXT DEFAULT 'Active',
                category_id INTEGER REFERENCES worker_categories(id)
            )
        ''')
        
        # Migration: Add new columns if they don't exist
        try:
            cursor.execute("SELECT national_id FROM workers LIMIT 1")
        except sqlite3.OperationalError:
            cursor.execute("ALTER TABLE workers ADD COLUMN national_id TEXT")
            cursor.execute("ALTER TABLE workers ADD COLUMN skill_level TEXT DEFAULT 'Helper'")
            cursor.execute("ALTER TABLE workers ADD COLUMN status TEXT DEFAULT 'Active'")
            cursor.execute("ALTER TABLE workers ADD COLUMN category_id INTEGER REFERENCES worker_categories(id)")

        # --- Worker Advances Table (السلف) ---
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS worker_advances (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                worker_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                reason TEXT,
                date TEXT DEFAULT (date('now')),
                FOREIGN KEY(worker_id) REFERENCES workers(id) ON DELETE CASCADE
            )
        ''')

        # --- Worker Deductions Table (الخصومات) ---
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS worker_deductions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                worker_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                reason TEXT,
                date TEXT DEFAULT (date('now')),
                FOREIGN KEY(worker_id) REFERENCES workers(id) ON DELETE CASCADE
            )
        ''')

        # --- Attendance Records Table (سجل الحضور) ---
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                worker_id INTEGER NOT NULL,
                project_id INTEGER,
                date TEXT NOT NULL,
                status TEXT DEFAULT 'Present',
                FOREIGN KEY(worker_id) REFERENCES workers(id) ON DELETE CASCADE,
                FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE SET NULL
            )
        ''')

        # --- Cost Centers Table (مراكز التكلفة) ---
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS cost_centers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                budget REAL DEFAULT 0,
                FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
            )
        ''')
        
        # --- Accounts Table (Financials) - Extended with Chart of Accounts ---
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT,
                balance REAL DEFAULT 0.0,
                details TEXT,
                parent_id INTEGER REFERENCES accounts(id),
                category TEXT DEFAULT 'Asset'
            )
        ''')
        
        # Migration: Add new columns if they don't exist
        try:
            cursor.execute("SELECT parent_id FROM accounts LIMIT 1")
        except sqlite3.OperationalError:
            cursor.execute("ALTER TABLE accounts ADD COLUMN parent_id INTEGER REFERENCES accounts(id)")
            cursor.execute("ALTER TABLE accounts ADD COLUMN category TEXT DEFAULT 'Asset'")

        # --- Transactions/Expenses (Masareef) - Extended ---
        try:
            cursor.execute("SELECT account_id FROM transactions LIMIT 1")
        except sqlite3.OperationalError:
            cursor.execute("DROP TABLE IF EXISTS transactions")
            
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER,
                account_id INTEGER,
                amount REAL,
                category TEXT,
                type TEXT,
                description TEXT,
                date TEXT,
                cost_center_id INTEGER,
                modified_at TEXT,
                FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE SET NULL,
                FOREIGN KEY(account_id) REFERENCES accounts(id) ON DELETE CASCADE,
                FOREIGN KEY(cost_center_id) REFERENCES cost_centers(id) ON DELETE SET NULL
            )
        ''')
        
        # Migration: Add new columns if they don't exist
        try:
            cursor.execute("SELECT cost_center_id FROM transactions LIMIT 1")
        except sqlite3.OperationalError:
            cursor.execute("ALTER TABLE transactions ADD COLUMN cost_center_id INTEGER REFERENCES cost_centers(id)")
            cursor.execute("ALTER TABLE transactions ADD COLUMN modified_at TEXT")
        
        # Check for seed data
        cursor.execute('SELECT count(*) FROM projects')
        if cursor.fetchone()[0] == 0:
            seed_data(cursor)
        
        # Check for Accounts seed data
        cursor.execute('SELECT count(*) FROM accounts')
        if cursor.fetchone()[0] == 0:
            seed_accounts(cursor)
        
        # Check for Worker Categories seed data
        cursor.execute('SELECT count(*) FROM worker_categories')
        if cursor.fetchone()[0] == 0:
            seed_worker_categories(cursor)
        
        # ========================================
        # PERFORMANCE INDEXES
        # For faster query performance
        # ========================================
        
        # Transactions indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(date)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_transactions_type ON transactions(type)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_transactions_account ON transactions(account_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_transactions_project ON transactions(project_id)")
        
        # Attendance indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_attendance_date ON attendance(date)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_attendance_worker ON attendance(worker_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_attendance_project ON attendance(project_id)")
        
        # Workers indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_workers_status ON workers(status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_workers_category ON workers(category_id)")
        
        # Projects indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_projects_status ON projects(status)")
        
        # Audit log indexes (for security module)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_audit_timestamp 
            ON audit_log(timestamp) WHERE 1=1
        """)
        
        conn.commit()

def seed_worker_categories(cursor):
    """Seed default worker categories."""
    categories = [
        ("محارة", "أعمال المحارة والتلييس"),
        ("سباكة", "أعمال السباكة والصرف"),
        ("كهرباء", "أعمال الكهرباء والتمديدات"),
        ("نجارة", "أعمال النجارة والفورم"),
        ("حدادة", "أعمال الحدادة والتسليح"),
        ("دهانات", "أعمال الدهانات والتشطيب"),
        ("سيراميك", "أعمال السيراميك والبورسلين"),
        ("عامل", "عمال نقل ومساعدين")
    ]
    cursor.executemany('INSERT INTO worker_categories (name, description) VALUES (?,?)', categories)

def seed_accounts(cursor):
    accounts = [
        ("الخزنة الرئيسية", "CashBox", 50000, "المكتب", None, "Asset"),
        ("البنك الأهلي", "Bank", 150000, "123456789", None, "Asset"),
        ("فودافون كاش", "Wallet", 5000, "010xxxxxxxxx", None, "Asset")
    ]
    cursor.executemany('INSERT INTO accounts (name, type, balance, details, parent_id, category) VALUES (?,?,?,?,?,?)', accounts)

def seed_data(cursor):
    # Arabic Seed Data
    projects = [
        ("فيلا التجمع الخامس", "أحمد عز", "التجمع الخامس", 450, 60, "2024-01-10", "Active"),
        ("مول العاصمة الإدارية", "شركة إعمار", "العاصمة الإدارية", 1200, 55, "2023-11-20", "Active"),
        ("تشطيب شقة الدقي", "د. محمد", "الدقي", 120, 75, "2024-02-01", "Pending"),
        ("واجهة عمارة المعادي", "الحاج إبراهيم", "المعادي", 800, 80, "2023-12-05", "Completed")
    ]
    cursor.executemany('INSERT INTO projects (name, client_name, location, area_sqm, price_per_meter, start_date, status) VALUES (?,?,?,?,?,?,?)', projects)
    
    workers = [
        ("محمود السيراميك", "Sanay3y", 250, "0100000001"),
        ("سيد الأسمنت", "Ommal", 120, "0100000002"),
        ("علي البنا", "Sanay3y", 220, "0100000003"),
        ("حسن شيال", "Ommal", 100, "0100000004")
    ]
    cursor.executemany('INSERT INTO workers (name, role, daily_rate, phone) VALUES (?,?,?,?)', workers)
    
    # Seed Transactions
    transactions = [
        (1, 1, 1000, "Material", "Expense", "شراء أسمنت", "2024-01-15"),
        (1, 1, 50000, "Deposit", "Income", "دفعة مقدمة", "2024-01-10"),
        (2, 2, 2000, "Wages", "Expense", "يوميات عمال", "2023-11-25")
    ]
    cursor.executemany('INSERT INTO transactions (project_id, account_id, amount, category, type, description, date) VALUES (?,?,?,?,?,?,?)', transactions)
    
    print("تم إضافة بيانات تجريبية بنجاح")

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn
