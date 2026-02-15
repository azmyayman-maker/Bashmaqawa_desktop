"""
Enhanced Authentication and Authorization System for Bashmaqawal ERP.
Provides user roles, permissions, and audit logging.
"""
import hashlib
import sqlite3
from datetime import datetime
from config import load_config, save_config
from database.schema import get_connection


# ============================================
# USER ROLES AND PERMISSIONS
# ============================================

class UserRole:
    """User role constants."""
    ADMIN = "admin"          # Full access
    MANAGER = "manager"      # Can view/edit most, no settings
    ACCOUNTANT = "accountant"  # Financial modules only
    WORKER = "worker"        # Limited view access
    VIEWER = "viewer"        # Read-only access


class Permission:
    """Permission constants for different actions."""
    # Projects
    VIEW_PROJECTS = "view_projects"
    EDIT_PROJECTS = "edit_projects"
    DELETE_PROJECTS = "delete_projects"
    
    # Financial
    VIEW_FINANCIAL = "view_financial"
    EDIT_FINANCIAL = "edit_financial"
    DELETE_TRANSACTIONS = "delete_transactions"
    
    # Workforce
    VIEW_WORKFORCE = "view_workforce"
    EDIT_WORKFORCE = "edit_workforce"
    PAY_WORKERS = "pay_workers"
    
    # Inventory
    VIEW_INVENTORY = "view_inventory"
    EDIT_INVENTORY = "edit_inventory"
    
    # Contracts & Invoices
    VIEW_CONTRACTS = "view_contracts"
    EDIT_CONTRACTS = "edit_contracts"
    VIEW_INVOICES = "view_invoices"
    EDIT_INVOICES = "edit_invoices"
    
    # Settings
    VIEW_SETTINGS = "view_settings"
    EDIT_SETTINGS = "edit_settings"
    MANAGE_USERS = "manage_users"
    
    # Reports
    EXPORT_REPORTS = "export_reports"
    VIEW_ANALYTICS = "view_analytics"


# Role to Permissions mapping
ROLE_PERMISSIONS = {
    UserRole.ADMIN: [
        # Admin has ALL permissions
        Permission.VIEW_PROJECTS, Permission.EDIT_PROJECTS, Permission.DELETE_PROJECTS,
        Permission.VIEW_FINANCIAL, Permission.EDIT_FINANCIAL, Permission.DELETE_TRANSACTIONS,
        Permission.VIEW_WORKFORCE, Permission.EDIT_WORKFORCE, Permission.PAY_WORKERS,
        Permission.VIEW_INVENTORY, Permission.EDIT_INVENTORY,
        Permission.VIEW_CONTRACTS, Permission.EDIT_CONTRACTS,
        Permission.VIEW_INVOICES, Permission.EDIT_INVOICES,
        Permission.VIEW_SETTINGS, Permission.EDIT_SETTINGS, Permission.MANAGE_USERS,
        Permission.EXPORT_REPORTS, Permission.VIEW_ANALYTICS,
    ],
    UserRole.MANAGER: [
        Permission.VIEW_PROJECTS, Permission.EDIT_PROJECTS,
        Permission.VIEW_FINANCIAL, Permission.EDIT_FINANCIAL,
        Permission.VIEW_WORKFORCE, Permission.EDIT_WORKFORCE, Permission.PAY_WORKERS,
        Permission.VIEW_INVENTORY, Permission.EDIT_INVENTORY,
        Permission.VIEW_CONTRACTS, Permission.EDIT_CONTRACTS,
        Permission.VIEW_INVOICES, Permission.EDIT_INVOICES,
        Permission.EXPORT_REPORTS, Permission.VIEW_ANALYTICS,
    ],
    UserRole.ACCOUNTANT: [
        Permission.VIEW_PROJECTS,
        Permission.VIEW_FINANCIAL, Permission.EDIT_FINANCIAL,
        Permission.VIEW_INVOICES, Permission.EDIT_INVOICES,
        Permission.VIEW_CONTRACTS,
        Permission.EXPORT_REPORTS, Permission.VIEW_ANALYTICS,
    ],
    UserRole.WORKER: [
        Permission.VIEW_PROJECTS,
        Permission.VIEW_WORKFORCE,
    ],
    UserRole.VIEWER: [
        Permission.VIEW_PROJECTS,
        Permission.VIEW_FINANCIAL,
        Permission.VIEW_WORKFORCE,
        Permission.VIEW_INVENTORY,
        Permission.VIEW_CONTRACTS,
        Permission.VIEW_INVOICES,
        Permission.VIEW_ANALYTICS,
    ],
}


# ============================================
# CURRENT USER SESSION
# ============================================

class CurrentUser:
    """Singleton class to hold current logged-in user info."""
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.user_id = None
            cls._instance.username = None
            cls._instance.role = None
            cls._instance.display_name = None
        return cls._instance
    
    def login(self, user_id, username, role, display_name=None):
        """Set current user after successful login."""
        self.user_id = user_id
        self.username = username
        self.role = role
        self.display_name = display_name or username
    
    def logout(self):
        """Clear current user."""
        self.user_id = None
        self.username = None
        self.role = None
        self.display_name = None
    
    def is_logged_in(self):
        """Check if user is logged in."""
        return self.user_id is not None
    
    def has_permission(self, permission):
        """Check if current user has a specific permission."""
        if not self.role:
            return False
        permissions = ROLE_PERMISSIONS.get(self.role, [])
        return permission in permissions
    
    def get_permissions(self):
        """Get all permissions for current user."""
        if not self.role:
            return []
        return ROLE_PERMISSIONS.get(self.role, [])


# Global current user instance
current_user = CurrentUser()


# ============================================
# PASSWORD HASHING
# ============================================

def hash_password(password):
    """Hash a password using SHA256."""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_credentials(username, password):
    """
    Verify username and password against config.
    Supports auto-upgrade from plain-text to hash.
    """
    cfg = load_config()
    stored_user = cfg.get("username", "admin")
    stored_pass = cfg.get("password", "1234")
    
    # Check Username
    if username.lower() != stored_user.lower():
        return False
        
    # Check Password
    # 1. Try Hash
    input_hash = hash_password(password)
    if input_hash == stored_pass:
        # Log successful login
        log_audit_event("login", None, f"User '{username}' logged in successfully")
        return True
        
    # 2. Try Plain Text (Legacy Support)
    if password == stored_pass:
        # Upgrade to hash for security
        update_credentials(stored_user, password)
        log_audit_event("login", None, f"User '{username}' logged in (password upgraded)")
        return True
        
    # Log failed attempt
    log_audit_event("login_failed", None, f"Failed login attempt for '{username}'")
    return False


def update_credentials(username, password):
    """Update credentials in config, storing password as hash."""
    cfg = load_config()
    old_username = cfg.get("username", "admin")
    cfg["username"] = username
    cfg["password"] = hash_password(password)
    save_config(cfg)
    
    log_audit_event("credentials_update", None, f"Credentials updated for user '{old_username}' -> '{username}'")


# ============================================
# AUDIT LOG SYSTEM
# ============================================

def init_audit_table():
    """Create audit log table if it doesn't exist."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            user_id INTEGER,
            username TEXT,
            action TEXT NOT NULL,
            entity_type TEXT,
            entity_id INTEGER,
            old_value TEXT,
            new_value TEXT,
            description TEXT,
            ip_address TEXT
        )
    ''')
    
    conn.commit()
    conn.close()


def log_audit_event(action, entity_type=None, description=None, 
                    entity_id=None, old_value=None, new_value=None):
    """
    Log an audit event to the database.
    
    Args:
        action: Type of action (create, update, delete, login, etc.)
        entity_type: Type of entity affected (project, worker, transaction, etc.)
        description: Human-readable description
        entity_id: ID of the affected entity
        old_value: Previous value (for updates)
        new_value: New value (for updates)
    """
    try:
        # Ensure table exists
        init_audit_table()
        
        conn = get_connection()
        cursor = conn.cursor()
        
        # Get current user info
        user_id = current_user.user_id
        username = current_user.username or "system"
        
        cursor.execute('''
            INSERT INTO audit_log 
            (user_id, username, action, entity_type, entity_id, old_value, new_value, description)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, username, action, entity_type, entity_id, 
              str(old_value) if old_value else None, 
              str(new_value) if new_value else None, 
              description))
        
        conn.commit()
        conn.close()
    except Exception as e:
        # Don't let audit logging break the app
        print(f"Audit log error: {e}")


def get_audit_logs(limit=100, entity_type=None, action=None, start_date=None, end_date=None):
    """
    Retrieve audit logs with optional filters.
    
    Returns list of audit entries.
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        query = "SELECT * FROM audit_log WHERE 1=1"
        params = []
        
        if entity_type:
            query += " AND entity_type = ?"
            params.append(entity_type)
        
        if action:
            query += " AND action = ?"
            params.append(action)
        
        if start_date:
            query += " AND timestamp >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND timestamp <= ?"
            params.append(end_date)
        
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        
        cursor.execute(query, params)
        logs = cursor.fetchall()
        conn.close()
        
        return logs
    except Exception:
        return []


# ============================================
# PERMISSION DECORATORS
# ============================================

def require_permission(permission):
    """
    Decorator to require a specific permission for a function.
    
    Usage:
        @require_permission(Permission.EDIT_PROJECTS)
        def edit_project():
            ...
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            if current_user.has_permission(permission):
                return func(*args, **kwargs)
            else:
                raise PermissionError(f"Permission denied: {permission}")
        return wrapper
    return decorator


def check_permission(permission):
    """
    Simple function to check if current user has permission.
    
    Returns True/False, doesn't raise exception.
    """
    return current_user.has_permission(permission)


# ============================================
# USER MANAGEMENT
# ============================================

def init_users_table():
    """Create users table if it doesn't exist."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            display_name TEXT,
            role TEXT DEFAULT 'viewer',
            email TEXT,
            phone TEXT,
            is_active INTEGER DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_login DATETIME
        )
    ''')
    
    # Create default admin if not exists
    cursor.execute("SELECT COUNT(*) FROM users WHERE username = 'admin'")
    if cursor.fetchone()[0] == 0:
        admin_hash = hash_password("admin123")
        cursor.execute('''
            INSERT INTO users (username, password_hash, display_name, role)
            VALUES ('admin', ?, 'مدير النظام', 'admin')
        ''', (admin_hash,))
    
    conn.commit()
    conn.close()


def get_all_users():
    """Get all users from database."""
    try:
        init_users_table()
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, username, display_name, role, email, phone, is_active, created_at, last_login
            FROM users ORDER BY id
        ''')
        users = cursor.fetchall()
        conn.close()
        return users
    except Exception:
        return []


def create_user(username, password, display_name, role=UserRole.VIEWER, email=None, phone=None):
    """Create a new user."""
    try:
        init_users_table()
        conn = get_connection()
        cursor = conn.cursor()
        
        password_hash = hash_password(password)
        
        cursor.execute('''
            INSERT INTO users (username, password_hash, display_name, role, email, phone)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (username, password_hash, display_name, role, email, phone))
        
        user_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        log_audit_event("user_create", "user", f"Created user '{username}' with role '{role}'", user_id)
        return user_id
    except sqlite3.IntegrityError:
        return None  # Username already exists


def update_user_role(user_id, new_role):
    """Update a user's role."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT role FROM users WHERE id = ?", (user_id,))
        old_role = cursor.fetchone()[0]
        
        cursor.execute("UPDATE users SET role = ? WHERE id = ?", (new_role, user_id))
        conn.commit()
        conn.close()
        
        log_audit_event("role_change", "user", f"Role changed from '{old_role}' to '{new_role}'", user_id)
        return True
    except Exception:
        return False


def deactivate_user(user_id):
    """Deactivate a user (soft delete)."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("UPDATE users SET is_active = 0 WHERE id = ?", (user_id,))
        conn.commit()
        conn.close()
        
        log_audit_event("user_deactivate", "user", "User deactivated", user_id)
        return True
    except Exception:
        return False


# Initialize on import
try:
    init_audit_table()
    init_users_table()
except Exception:
    pass  # Database might not be ready yet
