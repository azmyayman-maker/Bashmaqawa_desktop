"""
REST API Module for Bashmaqawal ERP.
Provides a simple REST API for external integrations.
Uses Flask for lightweight HTTP server.
"""
from flask import Flask, jsonify, request
from functools import wraps
import threading
import hashlib
from datetime import datetime

# Import database manager
try:
    from database.manager import DatabaseManager
    DB_AVAILABLE = True
except ImportError:
    DB_AVAILABLE = False


# ============================================
# API CONFIGURATION
# ============================================

class APIConfig:
    """API configuration settings."""
    API_VERSION = "v1"
    DEFAULT_PORT = 5000
    MAX_RESULTS = 100
    
    # API Keys would be stored in config in production
    API_KEYS = {
        "default_key_12345": {
            "name": "Default API User",
            "permissions": ["read"],
            "created": "2024-01-01"
        }
    }


# ============================================
# FLASK APP INITIALIZATION
# ============================================

app = Flask(__name__)


def require_api_key(f):
    """Decorator to require valid API key."""
    @wraps(f)
    def decorated(*args, **kwargs):
        api_key = request.headers.get('X-API-Key') or request.args.get('api_key')
        
        if not api_key:
            return jsonify({
                'success': False,
                'error': 'API key required',
                'message': 'يرجى تقديم مفتاح API صالح'
            }), 401
        
        if api_key not in APIConfig.API_KEYS:
            return jsonify({
                'success': False,
                'error': 'Invalid API key',
                'message': 'مفتاح API غير صالح'
            }), 403
        
        return f(*args, **kwargs)
    return decorated


def json_response(data, success=True, message=None):
    """Standard JSON response format."""
    response = {
        'success': success,
        'timestamp': datetime.now().isoformat(),
        'data': data
    }
    if message:
        response['message'] = message
    return jsonify(response)


# ============================================
# API ENDPOINTS - Projects
# ============================================

@app.route(f'/api/{APIConfig.API_VERSION}/projects', methods=['GET'])
@require_api_key
def get_projects():
    """Get all projects."""
    try:
        db = DatabaseManager()
        projects = db.get_all_projects()
        
        result = []
        for p in projects:
            result.append({
                'id': p[0],
                'name': p[1],
                'client': p[2],
                'location': p[3],
                'area': p[4],
                'price_per_meter': p[5],
                'start_date': p[6],
                'status': p[7]
            })
        
        return json_response(result, message=f"تم جلب {len(result)} مشروع")
    except Exception as e:
        return json_response(None, False, str(e)), 500


@app.route(f'/api/{APIConfig.API_VERSION}/projects/<int:project_id>', methods=['GET'])
@require_api_key
def get_project(project_id):
    """Get project by ID."""
    try:
        db = DatabaseManager()
        project = db.get_project_by_id(project_id)
        
        if not project:
            return json_response(None, False, "المشروع غير موجود"), 404
        
        result = {
            'id': project[0],
            'name': project[1],
            'client': project[2],
            'location': project[3],
            'area': project[4],
            'price_per_meter': project[5],
            'start_date': project[6],
            'status': project[7]
        }
        
        return json_response(result)
    except Exception as e:
        return json_response(None, False, str(e)), 500


# ============================================
# API ENDPOINTS - Financial
# ============================================

@app.route(f'/api/{APIConfig.API_VERSION}/accounts', methods=['GET'])
@require_api_key
def get_accounts():
    """Get all financial accounts."""
    try:
        db = DatabaseManager()
        accounts = db.get_all_accounts()
        
        result = []
        for a in accounts:
            result.append({
                'id': a[0],
                'name': a[1],
                'type': a[2],
                'balance': a[3],
                'details': a[4],
                'category': a[6]
            })
        
        return json_response(result, message=f"تم جلب {len(result)} حساب")
    except Exception as e:
        return json_response(None, False, str(e)), 500


@app.route(f'/api/{APIConfig.API_VERSION}/transactions', methods=['GET'])
@require_api_key
def get_transactions():
    """Get transactions with optional filters."""
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        limit = min(int(request.args.get('limit', 50)), APIConfig.MAX_RESULTS)
        
        db = DatabaseManager()
        
        if start_date and end_date:
            transactions = db.get_transactions_by_date_range(start_date, end_date)
        else:
            transactions = db.get_recent_transactions(limit)
        
        result = []
        for t in transactions:
            result.append({
                'id': t[0],
                'description': t[1],
                'amount': t[2],
                'type': t[3],
                'date': t[4],
                'category': t[5],
                'account_name': t[6] if len(t) > 6 else None
            })
        
        return json_response(result, message=f"تم جلب {len(result)} معاملة")
    except Exception as e:
        return json_response(None, False, str(e)), 500


# ============================================
# API ENDPOINTS - Workers
# ============================================

@app.route(f'/api/{APIConfig.API_VERSION}/workers', methods=['GET'])
@require_api_key
def get_workers():
    """Get all workers."""
    try:
        db = DatabaseManager()
        workers = db.get_all_workers()
        
        result = []
        for w in workers:
            result.append({
                'id': w[0],
                'name': w[1],
                'role': w[2],
                'daily_rate': w[3],
                'phone': w[4],
                'skill_level': w[6],
                'status': w[7]
            })
        
        return json_response(result, message=f"تم جلب {len(result)} عامل")
    except Exception as e:
        return json_response(None, False, str(e)), 500


@app.route(f'/api/{APIConfig.API_VERSION}/attendance', methods=['GET'])
@require_api_key
def get_attendance():
    """Get attendance records for a date."""
    try:
        date = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
        
        db = DatabaseManager()
        records = db.get_attendance_by_date(date)
        
        result = []
        for r in records:
            result.append({
                'id': r[0],
                'worker_id': r[1],
                'worker_name': r[7] if len(r) > 7 else None,
                'project_id': r[2],
                'date': r[3],
                'status': r[4]
            })
        
        return json_response(result, message=f"سجلات الحضور ليوم {date}")
    except Exception as e:
        return json_response(None, False, str(e)), 500


# ============================================
# API ENDPOINTS - Dashboard
# ============================================

@app.route(f'/api/{APIConfig.API_VERSION}/dashboard', methods=['GET'])
@require_api_key
def get_dashboard():
    """Get dashboard summary data."""
    try:
        db = DatabaseManager()
        summary = db.get_dashboard_summary()
        
        return json_response(summary, message="ملخص لوحة التحكم")
    except Exception as e:
        return json_response(None, False, str(e)), 500


# ============================================
# API ENDPOINTS - Health Check
# ============================================

@app.route(f'/api/{APIConfig.API_VERSION}/health', methods=['GET'])
def health_check():
    """API health check (no auth required)."""
    return json_response({
        'status': 'healthy',
        'version': APIConfig.API_VERSION,
        'database': DB_AVAILABLE,
        'timestamp': datetime.now().isoformat()
    }, message="API is running")


@app.route('/', methods=['GET'])
def api_info():
    """API information."""
    return json_response({
        'name': 'Bashmaqawal ERP API',
        'version': APIConfig.API_VERSION,
        'endpoints': [
            '/api/v1/health',
            '/api/v1/dashboard',
            '/api/v1/projects',
            '/api/v1/accounts',
            '/api/v1/transactions',
            '/api/v1/workers',
            '/api/v1/attendance'
        ],
        'authentication': 'API Key (X-API-Key header or api_key parameter)'
    }, message="مرحباً بك في API بشمقاول")


# ============================================
# API SERVER MANAGEMENT
# ============================================

class APIServer:
    """Manages the API server in a background thread."""
    
    def __init__(self, port=None):
        self.port = port or APIConfig.DEFAULT_PORT
        self.thread = None
        self.running = False
    
    def start(self):
        """Start the API server in a background thread."""
        if self.running:
            return False
        
        def run_server():
            app.run(host='0.0.0.0', port=self.port, debug=False, use_reloader=False)
        
        self.thread = threading.Thread(target=run_server, daemon=True)
        self.thread.start()
        self.running = True
        return True
    
    def stop(self):
        """Stop the API server."""
        # Flask doesn't have a clean shutdown, but the daemon thread will stop with the app
        self.running = False
    
    def get_url(self):
        """Get the API base URL."""
        return f"http://localhost:{self.port}/api/{APIConfig.API_VERSION}"


def generate_api_key():
    """Generate a new API key."""
    import secrets
    return secrets.token_hex(32)


# ============================================
# STANDALONE USAGE
# ============================================

if __name__ == '__main__':
    print("🚀 Starting Bashmaqawal ERP API Server...")
    print(f"📡 API URL: http://localhost:{APIConfig.DEFAULT_PORT}/api/{APIConfig.API_VERSION}")
    print("\n📚 Available Endpoints:")
    print("  - GET /api/v1/health")
    print("  - GET /api/v1/dashboard")
    print("  - GET /api/v1/projects")
    print("  - GET /api/v1/accounts")
    print("  - GET /api/v1/transactions")
    print("  - GET /api/v1/workers")
    print("  - GET /api/v1/attendance")
    print("\n🔑 Default API Key: default_key_12345")
    print("\n⚡ Press Ctrl+C to stop the server")
    
    app.run(host='0.0.0.0', port=APIConfig.DEFAULT_PORT, debug=True)
