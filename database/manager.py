import sqlite3
from contextlib import contextmanager
from database.schema import get_connection
from datetime import datetime

class DatabaseManager:
    @contextmanager
    def get_cursor(self):
        """Context manager for safe database access with auto-commit/rollback."""
        conn = get_connection()
        try:
            yield conn.cursor()
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    # ============================================================
    # PROJECTS CRUD
    # ============================================================
    def get_all_projects(self):
        with self.get_cursor() as cursor:
            cursor.execute("SELECT * FROM projects")
            return cursor.fetchall()
            
    def get_active_projects(self):
        with self.get_cursor() as cursor:
            cursor.execute("SELECT id, name FROM projects WHERE status = 'Active'")
            return cursor.fetchall()

    def get_project_by_id(self, project_id):
        with self.get_cursor() as cursor:
            cursor.execute("SELECT * FROM projects WHERE id = ?", (project_id,))
            return cursor.fetchone()

    def add_project(self, name, client, location, area, price, status):
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO projects (name, client_name, location, area_sqm, price_per_meter, start_date, status)
                VALUES (?, ?, ?, ?, ?, date('now'), ?)
            """, (name, client, location, area, price, status))
    
    def update_project(self, project_id, name, client, location, area, price, status):
        """Update an existing project."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                UPDATE projects 
                SET name = ?, client_name = ?, location = ?, area_sqm = ?, price_per_meter = ?, status = ?
                WHERE id = ?
            """, (name, client, location, area, price, status, project_id))
    
    def delete_project(self, project_id):
        """Delete a project (transactions will be SET NULL via FK)."""
        with self.get_cursor() as cursor:
            cursor.execute("DELETE FROM projects WHERE id = ?", (project_id,))

    def update_project_status(self, project_id, status):
        """Update only the status of a project."""
        with self.get_cursor() as cursor:
            cursor.execute("UPDATE projects SET status = ? WHERE id = ?", (status, project_id))

    # ============================================================
    # WORKERS CRUD
    # ============================================================
    def get_all_workers(self):
        with self.get_cursor() as cursor:
            cursor.execute("SELECT * FROM workers WHERE status = 'Active' OR status IS NULL")
            return cursor.fetchall()
    
    def get_all_workers_including_archived(self):
        with self.get_cursor() as cursor:
            cursor.execute("SELECT * FROM workers")
            return cursor.fetchall()

    def get_worker_by_id(self, worker_id):
        with self.get_cursor() as cursor:
            cursor.execute("SELECT * FROM workers WHERE id = ?", (worker_id,))
            return cursor.fetchone()

    def add_worker(self, name, role, rate, phone, national_id=None, skill_level='Helper', status='Active', category_id=None):
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO workers (name, role, daily_rate, phone, national_id, skill_level, status, category_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (name, role, rate, phone, national_id, skill_level, status, category_id))
    
    def update_worker(self, worker_id, name, role, rate, phone, national_id=None, skill_level='Helper', status='Active', category_id=None):
        """Update an existing worker."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                UPDATE workers 
                SET name = ?, role = ?, daily_rate = ?, phone = ?, national_id = ?, skill_level = ?, status = ?, category_id = ?
                WHERE id = ?
            """, (name, role, rate, phone, national_id, skill_level, status, category_id, worker_id))
    
    def delete_worker(self, worker_id):
        """Archive a worker (soft delete) instead of hard delete."""
        with self.get_cursor() as cursor:
            cursor.execute("UPDATE workers SET status = 'Archive' WHERE id = ?", (worker_id,))

    # ============================================================
    # WORKER CATEGORIES CRUD
    # ============================================================
    def get_all_worker_categories(self):
        with self.get_cursor() as cursor:
            cursor.execute("SELECT * FROM worker_categories")
            return cursor.fetchall()
    
    def add_worker_category(self, name, description=''):
        with self.get_cursor() as cursor:
            cursor.execute("INSERT INTO worker_categories (name, description) VALUES (?, ?)", (name, description))
    
    def update_worker_category(self, cat_id, name, description=''):
        with self.get_cursor() as cursor:
            cursor.execute("UPDATE worker_categories SET name = ?, description = ? WHERE id = ?", (name, description, cat_id))
    
    def delete_worker_category(self, cat_id):
        """Delete a category. Workers with this category will have NULL category_id."""
        with self.get_cursor() as cursor:
            cursor.execute("UPDATE workers SET category_id = NULL WHERE category_id = ?", (cat_id,))
            cursor.execute("DELETE FROM worker_categories WHERE id = ?", (cat_id,))

    # ============================================================
    # WORKER ADVANCES (السلف)
    # ============================================================
    def get_worker_advances(self, worker_id):
        with self.get_cursor() as cursor:
            cursor.execute("SELECT * FROM worker_advances WHERE worker_id = ? ORDER BY date DESC", (worker_id,))
            return cursor.fetchall()
    
    def add_worker_advance(self, worker_id, amount, reason=''):
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO worker_advances (worker_id, amount, reason, date) 
                VALUES (?, ?, ?, date('now'))
            """, (worker_id, amount, reason))
    
    def delete_worker_advance(self, advance_id):
        with self.get_cursor() as cursor:
            cursor.execute("DELETE FROM worker_advances WHERE id = ?", (advance_id,))

    # ============================================================
    # WORKER DEDUCTIONS (الخصومات)
    # ============================================================
    def get_worker_deductions(self, worker_id):
        with self.get_cursor() as cursor:
            cursor.execute("SELECT * FROM worker_deductions WHERE worker_id = ? ORDER BY date DESC", (worker_id,))
            return cursor.fetchall()
    
    def add_worker_deduction(self, worker_id, amount, reason=''):
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO worker_deductions (worker_id, amount, reason, date) 
                VALUES (?, ?, ?, date('now'))
            """, (worker_id, amount, reason))
    
    def delete_worker_deduction(self, deduction_id):
        with self.get_cursor() as cursor:
            cursor.execute("DELETE FROM worker_deductions WHERE id = ?", (deduction_id,))

    # ============================================================
    # ATTENDANCE (سجل الحضور)
    # ============================================================
    def check_attendance_exists(self, worker_id, date_str):
        """Check if attendance record already exists for worker on date."""
        with self.get_cursor() as cursor:
            cursor.execute("SELECT id, status FROM attendance WHERE worker_id = ? AND date = ?", (worker_id, date_str))
            return cursor.fetchone()
            
    def record_attendance(self, worker_id, project_id, date_str, status='Present'):
        with self.get_cursor() as cursor:
            # Check if attendance already exists for this date
            cursor.execute("SELECT id FROM attendance WHERE worker_id = ? AND date = ?", (worker_id, date_str))
            existing = cursor.fetchone()
            if existing:
                cursor.execute("UPDATE attendance SET status = ?, project_id = ? WHERE id = ?", (status, project_id, existing[0]))
            else:
                cursor.execute("""
                    INSERT INTO attendance (worker_id, project_id, date, status) 
                    VALUES (?, ?, ?, ?)
                """, (worker_id, project_id, date_str, status))

    def update_attendance_log(self, log_id, new_status, new_project_id):
        """Update an existing attendance record."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                UPDATE attendance 
                SET status = ?, project_id = ? 
                WHERE id = ?
            """, (new_status, new_project_id, log_id))
    
    def get_attendance_by_worker(self, worker_id, start_date=None, end_date=None):
        with self.get_cursor() as cursor:
            if start_date and end_date:
                cursor.execute("""
                    SELECT a.*, p.name as project_name 
                    FROM attendance a
                    LEFT JOIN projects p ON a.project_id = p.id
                    WHERE a.worker_id = ? AND a.date BETWEEN ? AND ?
                    ORDER BY a.date DESC
                """, (worker_id, start_date, end_date))
            else:
                cursor.execute("""
                    SELECT a.*, p.name as project_name 
                    FROM attendance a
                    LEFT JOIN projects p ON a.project_id = p.id
                    WHERE a.worker_id = ?
                    ORDER BY a.date DESC
                """, (worker_id,))
            return cursor.fetchall()
    
    def batch_record_attendance(self, records):
        """Record multiple attendance entries at once.
        records: [(worker_id, project_id, date, status), ...]
        """
        with self.get_cursor() as cursor:
            for worker_id, project_id, date_str, status in records:
                cursor.execute("SELECT id FROM attendance WHERE worker_id = ? AND date = ?", (worker_id, date_str))
                existing = cursor.fetchone()
                if existing:
                    cursor.execute("UPDATE attendance SET status = ?, project_id = ? WHERE id = ?", (status, project_id, existing[0]))
                else:
                    cursor.execute("""
                        INSERT INTO attendance (worker_id, project_id, date, status) 
                        VALUES (?, ?, ?, ?)
                    """, (worker_id, project_id, date_str, status))
    
    def get_attendance_by_date(self, date_str):
        """Get all attendance records for a specific date with worker and project info."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT a.id, w.id as worker_id, w.name as worker_name, a.status, 
                       p.id as project_id, p.name as project_name
                FROM attendance a
                JOIN workers w ON a.worker_id = w.id
                LEFT JOIN projects p ON a.project_id = p.id
                WHERE a.date = ?
                ORDER BY w.name
            """, (date_str,))
            return cursor.fetchall()
    
    def get_monthly_attendance_stats(self, year, month):
        """Get attendance statistics for a specific month.
        Returns dict with dates as keys and status counts as values.
        """
        with self.get_cursor() as cursor:
            # Format month with leading zero
            month_str = f"{year}-{month:02d}"
            
            cursor.execute("""
                SELECT date, status, COUNT(*) as count
                FROM attendance
                WHERE strftime('%Y-%m', date) = ?
                GROUP BY date, status
                ORDER BY date
            """, (month_str,))
            
            results = cursor.fetchall()
            
            # Organize by date
            stats = {}
            for date_str, status, count in results:
                if date_str not in stats:
                    stats[date_str] = {'Present': 0, 'Absent': 0, 'HalfDay': 0, 'Overtime': 0, 'total': 0}
                stats[date_str][status] = count
                stats[date_str]['total'] += count
            
            return stats
    
    def get_worker_statement(self, worker_id):
        """Get complete financial statement for a worker: payments, advances, deductions."""
        with self.get_cursor() as cursor:
            # Get worker info
            cursor.execute("SELECT * FROM workers WHERE id = ?", (worker_id,))
            worker = cursor.fetchone()
            
            # Get all wage payments (from transactions)
            cursor.execute("""
                SELECT date, amount, description, 'Payment' as type
                FROM transactions 
                WHERE category = 'Wages' AND description LIKE ?
                ORDER BY date DESC
            """, (f"%{worker[1]}%",))  # worker[1] is name
            payments = cursor.fetchall()
            
            # Get advances
            cursor.execute("SELECT date, amount, reason, 'Advance' as type FROM worker_advances WHERE worker_id = ?", (worker_id,))
            advances = cursor.fetchall()
            
            # Get deductions
            cursor.execute("SELECT date, amount, reason, 'Deduction' as type FROM worker_deductions WHERE worker_id = ?", (worker_id,))
            deductions = cursor.fetchall()
            
            # Combine and sort by date
            all_records = list(payments) + list(advances) + list(deductions)
            all_records.sort(key=lambda x: x[0] or '', reverse=True)
            
            # Calculate totals
            total_payments = sum(p[1] for p in payments)
            total_advances = sum(a[1] for a in advances)
            total_deductions = sum(d[1] for d in deductions)
            
            return {
                'worker': worker,
                'records': all_records,
                'total_payments': total_payments,
                'total_advances': total_advances,
                'total_deductions': total_deductions,
                'net_owed': total_advances - total_deductions - total_payments
            }

    # ============================================================
    # ACCOUNTS CRUD
    # ============================================================
    def get_all_accounts(self):
        with self.get_cursor() as cursor:
            cursor.execute("SELECT * FROM accounts")
            return cursor.fetchall()
    
    def get_accounts_by_category(self, category):
        with self.get_cursor() as cursor:
            cursor.execute("SELECT * FROM accounts WHERE category = ?", (category,))
            return cursor.fetchall()

    def add_account(self, name, acc_type, balance, details, parent_id=None, category='Asset'):
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO accounts (name, type, balance, details, parent_id, category)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (name, acc_type, balance, details, parent_id, category))
    
    def update_account(self, account_id, name, acc_type, details, parent_id=None, category='Asset'):
        """Update account details (not balance - that's handled by transactions)."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                UPDATE accounts 
                SET name = ?, type = ?, details = ?, parent_id = ?, category = ?
                WHERE id = ?
            """, (name, acc_type, details, parent_id, category, account_id))
    
    def delete_account(self, account_id):
        """Delete an account. Fails if account has transactions or non-zero balance."""
        with self.get_cursor() as cursor:
            # Check balance
            cursor.execute("SELECT balance FROM accounts WHERE id = ?", (account_id,))
            balance = cursor.fetchone()
            if balance and balance[0] != 0:
                raise ValueError("لا يمكن حذف حساب برصيد غير صفري")
            
            # Check for transactions
            cursor.execute("SELECT COUNT(*) FROM transactions WHERE account_id = ?", (account_id,))
            trans_count = cursor.fetchone()[0]
            if trans_count > 0:
                raise ValueError(f"لا يمكن حذف حساب مرتبط بـ {trans_count} معاملة")
            
            cursor.execute("DELETE FROM accounts WHERE id = ?", (account_id,))

    # ============================================================
    # COST CENTERS (مراكز التكلفة)
    # ============================================================
    def get_cost_centers_by_project(self, project_id):
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT cc.*, 
                       COALESCE(SUM(CASE WHEN t.type = 'Expense' THEN t.amount ELSE 0 END), 0) as spent
                FROM cost_centers cc
                LEFT JOIN transactions t ON t.cost_center_id = cc.id
                WHERE cc.project_id = ?
                GROUP BY cc.id
            """, (project_id,))
            return cursor.fetchall()
    
    def add_cost_center(self, project_id, name, budget=0):
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO cost_centers (project_id, name, budget) 
                VALUES (?, ?, ?)
            """, (project_id, name, budget))
    
    def update_cost_center(self, center_id, name, budget):
        with self.get_cursor() as cursor:
            cursor.execute("UPDATE cost_centers SET name = ?, budget = ? WHERE id = ?", (name, budget, center_id))
    
    def delete_cost_center(self, center_id):
        """Delete cost center. Transactions will have NULL cost_center_id."""
        with self.get_cursor() as cursor:
            cursor.execute("DELETE FROM cost_centers WHERE id = ?", (center_id,))

    # ============================================================
    # TRANSACTIONS CRUD
    # ============================================================
    def get_transactions_by_project(self, project_id):
        with self.get_cursor() as cursor:
            cursor.execute("SELECT category, amount, type, date, description FROM transactions WHERE project_id = ?", (project_id,))
            return cursor.fetchall()
            
    def get_recent_transactions(self, limit=10):
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT t.id, t.description, t.amount, t.type, t.date, t.category, a.name 
                FROM transactions t
                JOIN accounts a ON t.account_id = a.id
                ORDER BY t.date DESC, t.id DESC LIMIT ?
            """, (limit,))
            return cursor.fetchall()

    def get_monthly_revenue(self, limit=6):
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT strftime('%Y-%m', date) as month, SUM(amount) 
                FROM transactions 
                WHERE type = 'Income' 
                GROUP BY month 
                ORDER BY month DESC LIMIT ?
            """, (limit,))
            return cursor.fetchall()

    def get_global_financial_summary(self):
        """Returns (total_income, total_expenses, net_profit)"""
        with self.get_cursor() as cursor:
            cursor.execute("SELECT type, SUM(amount) FROM transactions GROUP BY type")
            rows = cursor.fetchall()
            
            income = 0
            expense = 0
            for type_, amount in rows:
                if type_ == "Income": income = amount or 0
                if type_ == "Expense": expense = amount or 0
                
            return income, expense, income - expense

    def add_transaction(self, project_id, account_id, amount, category, t_type, description, date_str=None, cost_center_id=None):
        """Adds a transaction and updates the account balance atomically."""
        conn = get_connection()
        try:
            cursor = conn.cursor()
            
            # 1. Add Transaction
            if date_str:
                cursor.execute("""
                    INSERT INTO transactions (project_id, account_id, amount, category, type, description, date, cost_center_id)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (project_id, account_id, amount, category, t_type, description, date_str, cost_center_id))
            else:
                cursor.execute("""
                    INSERT INTO transactions (project_id, account_id, amount, category, type, description, date, cost_center_id)
                    VALUES (?, ?, ?, ?, ?, ?, date('now'), ?)
                """, (project_id, account_id, amount, category, t_type, description, cost_center_id))
            
            # 2. Update Account Balance
            if t_type == "Expense":
                cursor.execute("UPDATE accounts SET balance = balance - ? WHERE id = ?", (amount, account_id))
            else: # Income
                cursor.execute("UPDATE accounts SET balance = balance + ? WHERE id = ?", (amount, account_id))
                
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def update_transaction(self, trans_id, amount, category, t_type, description, cost_center_id=None):
        """Update a transaction and adjust account balance accordingly."""
        conn = get_connection()
        try:
            cursor = conn.cursor()
            
            # 1. Get original transaction details
            cursor.execute("SELECT account_id, amount, type FROM transactions WHERE id = ?", (trans_id,))
            original = cursor.fetchone()
            if not original:
                raise ValueError("المعاملة غير موجودة")
            
            orig_account_id, orig_amount, orig_type = original
            
            # 2. Reverse original balance effect
            if orig_type == "Expense":
                cursor.execute("UPDATE accounts SET balance = balance + ? WHERE id = ?", (orig_amount, orig_account_id))
            else:
                cursor.execute("UPDATE accounts SET balance = balance - ? WHERE id = ?", (orig_amount, orig_account_id))
            
            # 3. Apply new balance effect
            if t_type == "Expense":
                cursor.execute("UPDATE accounts SET balance = balance - ? WHERE id = ?", (amount, orig_account_id))
            else:
                cursor.execute("UPDATE accounts SET balance = balance + ? WHERE id = ?", (amount, orig_account_id))
            
            # 4. Update transaction
            cursor.execute("""
                UPDATE transactions 
                SET amount = ?, category = ?, type = ?, description = ?, cost_center_id = ?, modified_at = ?
                WHERE id = ?
            """, (amount, category, t_type, description, cost_center_id, datetime.now().isoformat(), trans_id))
            
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def delete_transaction(self, trans_id):
        """Delete a transaction and reverse its balance effect."""
        conn = get_connection()
        try:
            cursor = conn.cursor()
            
            # 1. Get transaction details
            cursor.execute("SELECT account_id, amount, type FROM transactions WHERE id = ?", (trans_id,))
            trans = cursor.fetchone()
            if not trans:
                raise ValueError("المعاملة غير موجودة")
            
            account_id, amount, t_type = trans
            
            # 2. Reverse balance effect
            if t_type == "Expense":
                cursor.execute("UPDATE accounts SET balance = balance + ? WHERE id = ?", (amount, account_id))
            else:
                cursor.execute("UPDATE accounts SET balance = balance - ? WHERE id = ?", (amount, account_id))
            
            # 3. Delete transaction
            cursor.execute("DELETE FROM transactions WHERE id = ?", (trans_id,))
            
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def process_worker_payment(self, worker_id, project_id, account_id, amount, description):
        """Wrapper to process a worker payment as an expense transaction."""
        self.add_transaction(project_id, account_id, amount, "Wages", "Expense", description)

    def get_account_transactions(self, account_id):
        """Fetches all transactions for a specific account."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT t.id, t.description, t.amount, t.type, t.date, t.category, '' as name
                FROM transactions t
                WHERE t.account_id = ?
                ORDER BY t.date DESC
            """, (account_id,))
            return cursor.fetchall()

    def get_transactions_by_date_range(self, start_date, end_date):
        """Fetches all transactions within a date range."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT t.id, t.description, t.amount, t.type, t.date, t.category, a.name
                FROM transactions t
                JOIN accounts a ON t.account_id = a.id
                WHERE t.date BETWEEN ? AND ?
                ORDER BY t.date DESC
            """, (start_date, end_date))
            return cursor.fetchall()

    # ============================================================
    # REPORTS
    # ============================================================
    def get_project_pnl(self, project_id):
        """Get Profit & Loss report for a project."""
        with self.get_cursor() as cursor:
            # Get project info
            cursor.execute("SELECT * FROM projects WHERE id = ?", (project_id,))
            project = cursor.fetchone()
            
            # Get all transactions for this project
            cursor.execute("""
                SELECT category, type, SUM(amount) as total
                FROM transactions
                WHERE project_id = ?
                GROUP BY category, type
            """, (project_id,))
            summary = cursor.fetchall()
            
            total_income = sum(row[2] for row in summary if row[1] == 'Income')
            total_expense = sum(row[2] for row in summary if row[1] == 'Expense')
            
            return {
                'project': project,
                'breakdown': summary,
                'total_income': total_income,
                'total_expense': total_expense,
                'net_profit': total_income - total_expense
            }
    
    def get_cash_flow_data(self, months=6):
        """Get cash flow data for the last N months (for charts)."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT strftime('%Y-%m', date) as month,
                       SUM(CASE WHEN type = 'Income' THEN amount ELSE 0 END) as income,
                       SUM(CASE WHEN type = 'Expense' THEN amount ELSE 0 END) as expense
                FROM transactions
                WHERE date >= date('now', '-' || ? || ' months')
                GROUP BY month
                ORDER BY month ASC
            """, (months,))
            return cursor.fetchall()
    
    def get_expense_by_category(self):
        """Get expense breakdown by category (for pie chart)."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT category, SUM(amount) as total
                FROM transactions
                WHERE type = 'Expense'
                GROUP BY category
                ORDER BY total DESC
            """, ())
            return cursor.fetchall()
    
    def get_dashboard_summary(self):
        """Get all dashboard summary data in one call."""
        with self.get_cursor() as cursor:
            # Total liquidity (sum of all account balances)
            cursor.execute("SELECT COALESCE(SUM(balance), 0) FROM accounts")
            total_liquidity = cursor.fetchone()[0]
            
            # Active projects count
            cursor.execute("SELECT COUNT(*) FROM projects WHERE status = 'Active'")
            active_projects = cursor.fetchone()[0]
            
            # Total workers
            cursor.execute("SELECT COUNT(*) FROM workers WHERE status = 'Active' OR status IS NULL")
            total_workers = cursor.fetchone()[0]
            
            # Total outstanding advances (receivables from workers)
            cursor.execute("SELECT COALESCE(SUM(amount), 0) FROM worker_advances")
            total_advances = cursor.fetchone()[0]
            
            return {
                'total_liquidity': total_liquidity,
                'active_projects': active_projects,
                'total_workers': total_workers,
                'total_advances': total_advances
            }

    def get_dashboard_trends(self):
        """Get comparison trends for current month vs last month."""
        with self.get_cursor() as cursor:
            # 1. Income Trend
            cursor.execute("""
                SELECT 
                    SUM(CASE WHEN strftime('%Y-%m', date) = strftime('%Y-%m', 'now') THEN amount ELSE 0 END) as cur,
                    SUM(CASE WHEN strftime('%Y-%m', date) = strftime('%Y-%m', 'now', '-1 month') THEN amount ELSE 0 END) as last
                FROM transactions WHERE type = 'Income'
            """)
            income_res = cursor.fetchone()
            inc_cur = income_res[0] or 0
            inc_last = income_res[1] or 0
            
            # 2. Expense Trend
            cursor.execute("""
                SELECT 
                    SUM(CASE WHEN strftime('%Y-%m', date) = strftime('%Y-%m', 'now') THEN amount ELSE 0 END) as cur,
                    SUM(CASE WHEN strftime('%Y-%m', date) = strftime('%Y-%m', 'now', '-1 month') THEN amount ELSE 0 END) as last
                FROM transactions WHERE type = 'Expense'
            """)
            exp_res = cursor.fetchone()
            exp_cur = exp_res[0] or 0
            exp_last = exp_res[1] or 0
            
            # Return percentage changes
            def calc_trend(curr, prev):
                if prev == 0: return 100 if curr > 0 else 0
                return ((curr - prev) / prev) * 100
            
            return {
                'income_trend': calc_trend(inc_cur, inc_last),
                'expense_trend': calc_trend(exp_cur, exp_last),
                'income_current': inc_cur,
                'expense_current': exp_cur
            }
            
    def get_project_financial_progress(self, limit=5):
        """Calculate progress based on (Total Income / Estimated Revenue)."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT p.id, p.name, p.area_sqm, p.price_per_meter,
                       COALESCE(SUM(t.amount), 0) as collected
                FROM projects p
                LEFT JOIN transactions t ON p.id = t.project_id AND t.type = 'Income'
                WHERE p.status = 'Active'
                GROUP BY p.id
                ORDER BY collected DESC
                LIMIT ?
            """, (limit,))
            
            projects = []
            for row in cursor.fetchall():
                pid, name, area, price, collected = row
                estimated_revenue = (area or 0) * (price or 0)
                
                progress = 0
                if estimated_revenue > 0:
                    progress = (collected / estimated_revenue) * 100
                    if progress > 100: progress = 100
                
                projects.append({
                    'name': name,
                    'progress': progress,
                    'collected': collected,
                    'total': estimated_revenue
                })
            
            return projects
