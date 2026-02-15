"""
Local Query Engine - Database queries without AI.
Uses keyword matching to understand questions and DatabaseManager to fetch data.
"""
import re
from typing import Dict, Any, Optional, List, Tuple
from database.manager import DatabaseManager


class LocalQueryEngine:
    """
    Engine for answering database questions without external AI.
    Uses keyword matching for Arabic and English questions.
    """
    
    # Question patterns categorized by intent
    PATTERNS = {
        'total_balance': {
            'keywords': [
                'اجمالي', 'إجمالي', 'ما املك', 'ما أملك', 'المال', 'الرصيد', 'السيولة',
                'كم معي', 'كم عندي', 'الفلوس', 'النقود', 'رصيد', 'total', 'balance',
                'money', 'cash', 'liquidity'
            ],
            'handler': '_handle_total_balance'
        },
        'accounts_list': {
            'keywords': [
                'الحسابات', 'حساباتي', 'قائمة الحسابات', 'أظهر الحسابات',
                'اعرض الحسابات', 'accounts', 'list accounts', 'show accounts'
            ],
            'handler': '_handle_accounts_list'
        },
        'workers_count': {
            'keywords': [
                'عدد العمال', 'كم عامل', 'العمال', 'عدد الموظفين', 'كم موظف',
                'workers', 'employees', 'how many workers', 'worker count'
            ],
            'handler': '_handle_workers_count'
        },
        'workers_list': {
            'keywords': [
                'قائمة العمال', 'اعرض العمال', 'أظهر العمال', 'جميع العمال',
                'list workers', 'show workers', 'all workers'
            ],
            'handler': '_handle_workers_list'
        },
        'active_projects': {
            'keywords': [
                'المشاريع النشطة', 'المشاريع الفعالة', 'مشاريع نشطة',
                'active projects', 'current projects', 'ongoing projects'
            ],
            'handler': '_handle_active_projects'
        },
        'all_projects': {
            'keywords': [
                'جميع المشاريع', 'كل المشاريع', 'المشاريع', 'قائمة المشاريع',
                'all projects', 'projects', 'list projects'
            ],
            'handler': '_handle_all_projects'
        },
        'projects_count': {
            'keywords': [
                'عدد المشاريع', 'كم مشروع',
                'project count', 'how many projects'
            ],
            'handler': '_handle_projects_count'
        },
        'financial_summary': {
            'keywords': [
                'الملخص المالي', 'التقرير المالي', 'الدخل والمصروفات',
                'الإيرادات', 'المصروفات', 'صافي الربح',
                'financial summary', 'income', 'expenses', 'profit'
            ],
            'handler': '_handle_financial_summary'
        },
        'dashboard_summary': {
            'keywords': [
                'ملخص', 'الملخص', 'الإحصائيات', 'نظرة عامة', 'لوحة التحكم',
                'summary', 'overview', 'dashboard', 'statistics'
            ],
            'handler': '_handle_dashboard_summary'
        },
        'advances': {
            'keywords': [
                'السلف', 'السلفات', 'إجمالي السلف',
                'advances', 'total advances'
            ],
            'handler': '_handle_advances'
        },
        'recent_transactions': {
            'keywords': [
                'آخر المعاملات', 'المعاملات الأخيرة', 'العمليات الأخيرة',
                'recent transactions', 'latest transactions'
            ],
            'handler': '_handle_recent_transactions'
        }
    }
    
    def __init__(self, db_path: str = "bashmaqawal.db"):
        """Initialize with database connection."""
        self.db_manager = DatabaseManager()
    
    def can_handle(self, question: str) -> bool:
        """
        Check if this engine can handle the question.
        
        Args:
            question: User's question
            
        Returns:
            True if question matches known patterns
        """
        question_lower = question.lower()
        
        for pattern_info in self.PATTERNS.values():
            for keyword in pattern_info['keywords']:
                if keyword in question_lower:
                    return True
        
        return False
    
    def query(self, question: str) -> Dict[str, Any]:
        """
        Process a question and return an answer from the database.
        
        Args:
            question: User's question in Arabic or English
            
        Returns:
            Dict with 'success', 'answer', 'sources', 'type'
        """
        question_lower = question.lower()
        
        # Find matching pattern
        best_match = None
        best_score = 0
        
        for pattern_name, pattern_info in self.PATTERNS.items():
            score = 0
            for keyword in pattern_info['keywords']:
                if keyword in question_lower:
                    score += len(keyword)  # Longer matches are more specific
            
            if score > best_score:
                best_score = score
                best_match = pattern_name
        
        if not best_match:
            return {
                'success': False,
                'answer': "عذراً، لم أفهم سؤالك. يمكنك السؤال عن:\n"
                         "- إجمالي الرصيد / السيولة\n"
                         "- عدد العمال\n"
                         "- المشاريع النشطة\n"
                         "- الملخص المالي",
                'sources': [],
                'type': 'local_fallback'
            }
        
        # Execute the handler
        handler_name = self.PATTERNS[best_match]['handler']
        handler = getattr(self, handler_name)
        
        try:
            return handler(question)
        except Exception as e:
            return {
                'success': False,
                'answer': f"حدث خطأ أثناء البحث في قاعدة البيانات: {str(e)}",
                'sources': [],
                'type': 'local_error'
            }
    
    # ==================== Query Handlers ====================
    
    def _handle_total_balance(self, question: str) -> Dict[str, Any]:
        """Handle questions about total money/balance."""
        accounts = self.db_manager.get_all_accounts()
        
        if not accounts:
            return {
                'success': True,
                'answer': "لا توجد حسابات مسجلة في النظام حالياً.",
                'sources': [{'type': 'database', 'table': 'accounts'}],
                'type': 'local_query'
            }
        
        # Schema: id(0), name(1), type(2), balance(3), details(4), parent_id(5), category(6)
        # Calculate total balance (handle mixed types)
        total = 0
        for acc in accounts:
            try:
                balance = float(acc[3]) if acc[3] is not None else 0
                total += balance
            except (ValueError, TypeError):
                pass
        
        # Format accounts breakdown
        breakdown = []
        for acc in accounts:
            name = acc[1]  # acc[1] is name
            acc_type = acc[2]  # acc[2] is type
            try:
                balance = float(acc[3]) if acc[3] is not None else 0
            except (ValueError, TypeError):
                balance = 0
            breakdown.append(f"  • {name} ({acc_type}): {balance:,.2f} ج.م")
        
        answer = f"💰 **إجمالي الأموال المتاحة:** {total:,.2f} ج.م\n\n"
        answer += "**تفصيل الحسابات:**\n"
        answer += "\n".join(breakdown[:10])  # Limit to 10 accounts
        
        if len(accounts) > 10:
            answer += f"\n  ... و {len(accounts) - 10} حسابات أخرى"
        
        return {
            'success': True,
            'answer': answer,
            'sources': [{'type': 'database', 'table': 'accounts'}],
            'type': 'local_query',
            'data': {'total': total, 'accounts_count': len(accounts)}
        }
    
    def _handle_accounts_list(self, question: str) -> Dict[str, Any]:
        """Handle questions about listing accounts."""
        accounts = self.db_manager.get_all_accounts()
        
        if not accounts:
            return {
                'success': True,
                'answer': "لا توجد حسابات مسجلة في النظام.",
                'sources': [{'type': 'database', 'table': 'accounts'}],
                'type': 'local_query'
            }
        
        # Schema: id(0), name(1), type(2), balance(3), details(4), parent_id(5), category(6)
        lines = [f"📋 **قائمة الحسابات ({len(accounts)}):**\n"]
        
        for acc in accounts:
            name = acc[1]
            acc_type = acc[2] if len(acc) > 2 else 'غير محدد'
            try:
                balance = float(acc[3]) if acc[3] is not None else 0
            except (ValueError, TypeError):
                balance = 0
            lines.append(f"  • {name} ({acc_type}): {balance:,.2f} ج.م")
        
        return {
            'success': True,
            'answer': "\n".join(lines),
            'sources': [{'type': 'database', 'table': 'accounts'}],
            'type': 'local_query'
        }
    
    def _handle_workers_count(self, question: str) -> Dict[str, Any]:
        """Handle questions about worker count."""
        workers = self.db_manager.get_all_workers()
        count = len(workers)
        
        return {
            'success': True,
            'answer': f"👷 **عدد العمال النشطين:** {count} عامل",
            'sources': [{'type': 'database', 'table': 'workers'}],
            'type': 'local_query',
            'data': {'count': count}
        }
    
    def _handle_workers_list(self, question: str) -> Dict[str, Any]:
        """Handle questions about listing workers."""
        workers = self.db_manager.get_all_workers()
        
        if not workers:
            return {
                'success': True,
                'answer': "لا يوجد عمال مسجلين في النظام.",
                'sources': [{'type': 'database', 'table': 'workers'}],
                'type': 'local_query'
            }
        
        lines = [f"👷 **قائمة العمال ({len(workers)}):**\n"]
        
        for worker in workers[:15]:  # Limit to 15
            name = worker[1]
            role = worker[2] if len(worker) > 2 else ''
            daily_rate = worker[3] if len(worker) > 3 else 0
            lines.append(f"  • {name} - {role} ({daily_rate:,.0f} ج.م/يوم)")
        
        if len(workers) > 15:
            lines.append(f"\n  ... و {len(workers) - 15} عامل آخر")
        
        return {
            'success': True,
            'answer': "\n".join(lines),
            'sources': [{'type': 'database', 'table': 'workers'}],
            'type': 'local_query'
        }
    
    def _handle_active_projects(self, question: str) -> Dict[str, Any]:
        """Handle questions about active projects."""
        projects = self.db_manager.get_active_projects()
        
        if not projects:
            return {
                'success': True,
                'answer': "لا توجد مشاريع نشطة حالياً.",
                'sources': [{'type': 'database', 'table': 'projects'}],
                'type': 'local_query'
            }
        
        lines = [f"🏗️ **المشاريع النشطة ({len(projects)}):**\n"]
        
        for proj in projects:
            proj_id = proj[0]
            name = proj[1]
            lines.append(f"  • {name}")
        
        return {
            'success': True,
            'answer': "\n".join(lines),
            'sources': [{'type': 'database', 'table': 'projects'}],
            'type': 'local_query',
            'data': {'count': len(projects)}
        }
    
    def _handle_all_projects(self, question: str) -> Dict[str, Any]:
        """Handle questions about all projects."""
        projects = self.db_manager.get_all_projects()
        
        if not projects:
            return {
                'success': True,
                'answer': "لا توجد مشاريع مسجلة في النظام.",
                'sources': [{'type': 'database', 'table': 'projects'}],
                'type': 'local_query'
            }
        
        lines = [f"📁 **جميع المشاريع ({len(projects)}):**\n"]
        
        for proj in projects[:10]:
            name = proj[1] if len(proj) > 1 else 'غير محدد'
            status = proj[7] if len(proj) > 7 else 'غير محدد'
            lines.append(f"  • {name} ({status})")
        
        if len(projects) > 10:
            lines.append(f"\n  ... و {len(projects) - 10} مشروع آخر")
        
        return {
            'success': True,
            'answer': "\n".join(lines),
            'sources': [{'type': 'database', 'table': 'projects'}],
            'type': 'local_query'
        }
    
    def _handle_projects_count(self, question: str) -> Dict[str, Any]:
        """Handle questions about project count."""
        all_projects = self.db_manager.get_all_projects()
        active_projects = self.db_manager.get_active_projects()
        
        return {
            'success': True,
            'answer': f"📊 **إحصائيات المشاريع:**\n"
                     f"  • إجمالي المشاريع: {len(all_projects)}\n"
                     f"  • المشاريع النشطة: {len(active_projects)}",
            'sources': [{'type': 'database', 'table': 'projects'}],
            'type': 'local_query'
        }
    
    def _handle_financial_summary(self, question: str) -> Dict[str, Any]:
        """Handle questions about financial summary."""
        income, expenses, net_profit = self.db_manager.get_global_financial_summary()
        
        return {
            'success': True,
            'answer': f"📊 **الملخص المالي:**\n\n"
                     f"  💵 إجمالي الإيرادات: {income:,.2f} ج.م\n"
                     f"  💸 إجمالي المصروفات: {expenses:,.2f} ج.م\n"
                     f"  📈 صافي الربح: {net_profit:,.2f} ج.م",
            'sources': [{'type': 'database', 'table': 'transactions'}],
            'type': 'local_query',
            'data': {'income': income, 'expenses': expenses, 'profit': net_profit}
        }
    
    def _handle_dashboard_summary(self, question: str) -> Dict[str, Any]:
        """Handle questions about overall dashboard summary."""
        summary = self.db_manager.get_dashboard_summary()
        
        return {
            'success': True,
            'answer': f"📊 **نظرة عامة على النظام:**\n\n"
                     f"  💰 السيولة الإجمالية: {summary['total_liquidity']:,.2f} ج.م\n"
                     f"  🏗️ المشاريع النشطة: {summary['active_projects']}\n"
                     f"  👷 عدد العمال: {summary['total_workers']}\n"
                     f"  📜 إجمالي السلف: {summary['total_advances']:,.2f} ج.م",
            'sources': [{'type': 'database', 'table': 'multiple'}],
            'type': 'local_query',
            'data': summary
        }
    
    def _handle_advances(self, question: str) -> Dict[str, Any]:
        """Handle questions about worker advances."""
        summary = self.db_manager.get_dashboard_summary()
        
        return {
            'success': True,
            'answer': f"📜 **إجمالي السلف المستحقة:** {summary['total_advances']:,.2f} ج.م",
            'sources': [{'type': 'database', 'table': 'worker_advances'}],
            'type': 'local_query'
        }
    
    def _handle_recent_transactions(self, question: str) -> Dict[str, Any]:
        """Handle questions about recent transactions."""
        transactions = self.db_manager.get_recent_transactions(limit=10)
        
        if not transactions:
            return {
                'success': True,
                'answer': "لا توجد معاملات مسجلة في النظام.",
                'sources': [{'type': 'database', 'table': 'transactions'}],
                'type': 'local_query'
            }
        
        lines = [f"📝 **آخر المعاملات ({len(transactions)}):**\n"]
        
        for trans in transactions:
            desc = trans[1] if len(trans) > 1 else ''
            amount = trans[2] if len(trans) > 2 else 0
            t_type = trans[3] if len(trans) > 3 else ''
            date = trans[4] if len(trans) > 4 else ''
            
            emoji = "💵" if t_type == "Income" else "💸"
            lines.append(f"  {emoji} {date}: {desc} - {amount:,.2f} ج.م")
        
        return {
            'success': True,
            'answer': "\n".join(lines),
            'sources': [{'type': 'database', 'table': 'transactions'}],
            'type': 'local_query'
        }
