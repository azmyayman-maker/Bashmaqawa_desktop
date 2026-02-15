"""
Smart AI Engine v2 - Enhanced understanding for complex Arabic queries.
Uses Qwen 3 with better prompting for Text-to-SQL.
"""
import json
import re
from typing import Dict, Any, Optional, List, Tuple
from database.manager import DatabaseManager
from ai.ollama.service import get_ollama_service
from config import load_config


# Full database schema with relationships
DATABASE_SCHEMA = """
## جداول قاعدة البيانات

### workers (العمال)
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | معرف العامل |
| name | TEXT | اسم العامل |
| role | TEXT | الوظيفة |
| daily_rate | REAL | الأجر اليومي |
| status | TEXT | الحالة (Active/Archive) |

### projects (المشاريع)
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | معرف المشروع |
| name | TEXT | اسم المشروع |
| client_name | TEXT | اسم العميل |
| location | TEXT | الموقع |
| area_sqm | REAL | المساحة بالمتر المربع |
| price_per_meter | REAL | سعر المتر |
| start_date | TEXT | تاريخ البدء |
| status | TEXT | الحالة (Active/Completed) |

### accounts (الحسابات المالية)
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | معرف الحساب |
| name | TEXT | اسم الحساب |
| type | TEXT | النوع (CashBox/Bank/Wallet) |
| balance | REAL | الرصيد الحالي |

### transactions (المعاملات)
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | معرف المعاملة |
| amount | REAL | المبلغ |
| type | TEXT | النوع (Income/Expense) |
| description | TEXT | الوصف |
| date | TEXT | التاريخ |
| account_id | INTEGER | FK → accounts |
| project_id | INTEGER | FK → projects |

### attendance (الحضور)
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | معرف السجل |
| worker_id | INTEGER | FK → workers |
| project_id | INTEGER | FK → projects |
| date | TEXT | التاريخ |
| status | TEXT | الحالة (Present/Absent) |

## العلاقات
- attendance.worker_id → workers.id
- attendance.project_id → projects.id
- transactions.account_id → accounts.id
- transactions.project_id → projects.id
"""

# SQL examples for complex queries (25 examples for training)
SQL_EXAMPLES = """
## أمثلة على استعلامات SQL المعقدة

### استعلامات الحسابات والمالية
1. إجمالي المال ما عدا حساب:
سؤال: ما اجمالي الاموال ما عدا فودافون
SQL: SELECT SUM(balance) FROM accounts WHERE name NOT LIKE '%فودافون%'

2. أعلى رصيد:
سؤال: ما هو الحساب الأعلى رصيداً
SQL: SELECT name, balance FROM accounts ORDER BY balance DESC LIMIT 1

3. الحسابات التي رصيدها أكثر من 10000:
سؤال: الحسابات التي رصيدها يزيد عن 10000
SQL: SELECT name, type, balance FROM accounts WHERE balance > 10000

4. إجمالي الأرصدة حسب النوع:
سؤال: كم المال في كل نوع حساب
SQL: SELECT type, SUM(balance) as total FROM accounts GROUP BY type

### استعلامات المشاريع والمساحات
5. مساحة مشروع معين:
سؤال: ما مساحة مول العاصمة الادارية
SQL: SELECT name, area_sqm FROM projects WHERE name LIKE '%العاصمة%' OR name LIKE '%مول%'

6. سعر المتر في مشروع:
سؤال: ما سعر المتر في فيلا التجمع الخامس
SQL: SELECT name, price_per_meter FROM projects WHERE name LIKE '%فيلا%' OR name LIKE '%التجمع%'

7. المشروع الأكبر مساحة:
سؤال: ما اكبر مشروع من حيث المساحة
SQL: SELECT name, area_sqm FROM projects ORDER BY area_sqm DESC LIMIT 1

8. المشاريع التي مساحتها اكبر من 500:
سؤال: المشاريع التي مساحتها تزيد عن 500 متر
SQL: SELECT name, area_sqm, price_per_meter FROM projects WHERE area_sqm > 500

9. متوسط سعر المتر:
سؤال: ما متوسط سعر المتر
SQL: SELECT AVG(price_per_meter) as avg_price FROM projects

10. إجمالي قيمة كل مشروع:
سؤال: ما قيمة كل مشروع
SQL: SELECT name, (area_sqm * price_per_meter) as total_value FROM projects

11. أغلى مشروع:
سؤال: ما أغلى مشروع
SQL: SELECT name, (area_sqm * price_per_meter) as total_value FROM projects ORDER BY total_value DESC LIMIT 1

### استعلامات العمال والحضور
12. وظيفة عامل معين:
سؤال: ما وظيفة حسن
SQL: SELECT name, role, daily_rate FROM workers WHERE name LIKE '%حسن%'

13. العمال الأعلى أجراً:
سؤال: من هو العامل الأعلى راتباً
SQL: SELECT name, role, daily_rate FROM workers ORDER BY daily_rate DESC LIMIT 1

14. العمال بأجر يومي أكثر من 200:
سؤال: العمال الذين يتقاضون اكثر من 200 جنيه
SQL: SELECT name, role, daily_rate FROM workers WHERE daily_rate > 200 AND status = 'Active'

15. عدد العمال حسب الوظيفة:
سؤال: كم عامل في كل وظيفة
SQL: SELECT role, COUNT(*) as count FROM workers WHERE status = 'Active' GROUP BY role

16. كم عامل عمل في مشروع معين:
سؤال: كم عامل عمل في مشروع التجمع الخامس
SQL: SELECT COUNT(DISTINCT a.worker_id) as worker_count FROM attendance a JOIN projects p ON a.project_id = p.id WHERE p.name LIKE '%التجمع%'

17. من عمل في مشروع معين:
سؤال: من هم العمال الذين عملوا في فيلا التجمع
SQL: SELECT DISTINCT w.name, w.role FROM workers w JOIN attendance a ON w.id = a.worker_id JOIN projects p ON a.project_id = p.id WHERE p.name LIKE '%فيلا%' AND p.name LIKE '%التجمع%'

18. العمال الذين لم يحضروا اليوم:
سؤال: من غاب اليوم
SQL: SELECT w.name FROM workers w WHERE w.status = 'Active' AND w.id NOT IN (SELECT worker_id FROM attendance WHERE date = date('now'))

19. أيام حضور عامل معين:
سؤال: كم يوم حضر حسن
SQL: SELECT COUNT(*) as days FROM attendance a JOIN workers w ON a.worker_id = w.id WHERE w.name LIKE '%حسن%' AND a.status = 'Present'

### استعلامات المعاملات المالية المعقدة
20. مصروفات مشروع معين:
سؤال: ما مصروفات مشروع العاصمة
SQL: SELECT SUM(t.amount) as total FROM transactions t JOIN projects p ON t.project_id = p.id WHERE p.name LIKE '%العاصمة%' AND t.type = 'Expense'

21. إيرادات مشروع:
سؤال: كم إيرادات مشروع الفيلا
SQL: SELECT SUM(t.amount) as total FROM transactions t JOIN projects p ON t.project_id = p.id WHERE p.name LIKE '%فيلا%' AND t.type = 'Income'

22. صافي ربح مشروع:
سؤال: ما صافي ربح مشروع التجمع
SQL: SELECT (SELECT COALESCE(SUM(amount),0) FROM transactions t JOIN projects p ON t.project_id = p.id WHERE p.name LIKE '%التجمع%' AND t.type = 'Income') - (SELECT COALESCE(SUM(amount),0) FROM transactions t JOIN projects p ON t.project_id = p.id WHERE p.name LIKE '%التجمع%' AND t.type = 'Expense') as net_profit

23. آخر 10 معاملات:
سؤال: ما آخر المعاملات
SQL: SELECT description, amount, type, date FROM transactions ORDER BY date DESC LIMIT 10

24. إجمالي المصروفات والإيرادات:
سؤال: ما إجمالي المصروفات والإيرادات
SQL: SELECT type, SUM(amount) as total FROM transactions GROUP BY type

25. المشاريع مع إجمالي مصروفاتها:
سؤال: قائمة المشاريع مع مصروفاتها
SQL: SELECT p.name, COALESCE(SUM(t.amount), 0) as expenses FROM projects p LEFT JOIN transactions t ON p.id = t.project_id AND t.type = 'Expense' GROUP BY p.id, p.name
"""


class SmartAIEngine:
    """
    Enhanced AI Engine with better complex query understanding.
    """
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.config = load_config()
        self.ollama = None
        self._available = None
        
    def _get_ollama(self):
        if self.ollama is None:
            self.ollama = get_ollama_service(self.config)
        return self.ollama
    
    def is_available(self) -> bool:
        if self._available is None:
            try:
                self._available = self._get_ollama().is_available()
            except:
                self._available = False
        return self._available
    
    def ask(self, question: str) -> Dict[str, Any]:
        """Answer using AI-powered SQL generation."""
        try:
            # Generate SQL using AI
            sql = self._generate_sql(question)
            
            if sql:
                results = self._execute_sql(sql)
                answer = self._format_answer(question, results)
                
                return {
                    'success': True,
                    'answer': answer,
                    'sql': sql,
                    'results': results,
                    'sources': [{'type': 'database'}],
                    'type': 'database_query'
                }
            else:
                return {
                    'success': False,
                    'answer': "لم أتمكن من فهم السؤال. حاول صياغته بطريقة أوضح.",
                    'sources': [],
                    'type': 'error'
                }
                
        except Exception as e:
            return {
                'success': False,
                'answer': f"خطأ: {str(e)}",
                'sources': [],
                'error': str(e)
            }
    
    def _generate_sql(self, question: str) -> Optional[str]:
        """Generate SQL from Arabic question using Qwen 3."""
        
        prompt = f"""/no_think
أنت خبير SQL متخصص. حول السؤال العربي إلى استعلام SQL.

{DATABASE_SCHEMA}

{SQL_EXAMPLES}

## القواعد المهمة:
1. استخدم LIKE '%كلمة%' للبحث الجزئي في الأسماء
2. استخدم NOT LIKE للاستثناء (ما عدا)
3. استخدم JOIN للربط بين الجداول
4. استخدم COUNT(DISTINCT) لعدد العناصر الفريدة
5. استخدم SUM() للمجاميع
6. إرجع SELECT فقط بدون أي شرح

## السؤال الآن:
{question}

## SQL:"""

        try:
            response = self._get_ollama().generate(
                prompt=prompt,
                system="أنت مولد SQL. أرجع استعلام SELECT فقط بدون أي نص آخر. لا تشرح.",
                temperature=0.0,
                use_context=False,
                max_tokens=500
            )
            
            raw = response.get('response', '')
            sql = self._clean_sql(raw)
            
            if sql and 'SELECT' in sql.upper():
                return sql
            
            return None
            
        except Exception as e:
            print(f"[AI] SQL generation error: {e}")
            return None
    
    def _clean_sql(self, text: str) -> str:
        """Clean SQL from AI response."""
        # Remove thinking tags
        text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r'<\|.*?\|>', '', text)
        
        # Remove markdown
        if '```' in text:
            match = re.search(r'```(?:sql)?\s*(.*?)\s*```', text, re.DOTALL)
            if match:
                text = match.group(1)
        
        # Find SELECT statement
        lines = text.strip().split('\n')
        sql_lines = []
        collecting = False
        
        for line in lines:
            line_stripped = line.strip()
            if line_stripped.upper().startswith('SELECT'):
                collecting = True
            if collecting:
                sql_lines.append(line_stripped)
                if ';' in line_stripped:
                    break
        
        if sql_lines:
            sql = ' '.join(sql_lines)
            sql = sql.replace(';', '')
            return sql.strip()
        
        # Fallback: return cleaned text
        text = text.strip()
        if text.upper().startswith('SELECT'):
            return text.split(';')[0].strip()
        
        return ""
    
    def _execute_sql(self, sql: str) -> List[Dict]:
        """Execute SQL safely."""
        import sqlite3
        
        # Safety check
        sql_upper = sql.upper()
        if any(kw in sql_upper for kw in ['INSERT', 'UPDATE', 'DELETE', 'DROP', 'ALTER', 'CREATE']):
            raise ValueError("Only SELECT queries allowed")
        
        conn = sqlite3.connect('bashmaqawal.db')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            cursor.execute(sql)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()
    
    def _format_answer(self, question: str, results: List[Dict]) -> str:
        """Format SQL results into natural Arabic response."""
        if not results:
            return "لم أجد نتائج مطابقة."
        
        # Single aggregate value (SUM, COUNT, etc.)
        if len(results) == 1 and len(results[0]) == 1:
            value = list(results[0].values())[0]
            if value is None:
                return "لا توجد بيانات."
            if isinstance(value, (int, float)):
                return f"**النتيجة:** {value:,.2f}"
            return f"**النتيجة:** {value}"
        
        # Single row with multiple columns
        if len(results) == 1:
            lines = ["**النتيجة:**"]
            for key, value in results[0].items():
                if value is not None:
                    if isinstance(value, float):
                        lines.append(f"• {key}: {value:,.2f}")
                    else:
                        lines.append(f"• {key}: {value}")
            return "\n".join(lines)
        
        # Multiple rows
        lines = [f"**النتائج ({len(results)}):**\n"]
        
        for i, row in enumerate(results[:15], 1):
            parts = []
            for key, value in row.items():
                if value is not None:
                    if isinstance(value, float):
                        parts.append(f"{value:,.2f}")
                    else:
                        parts.append(str(value))
            lines.append(f"{i}. {' | '.join(parts)}")
        
        if len(results) > 15:
            lines.append(f"\n... و {len(results) - 15} نتائج أخرى")
        
        return "\n".join(lines)


# Singleton
_engine = None

def get_smart_ai_engine() -> SmartAIEngine:
    global _engine
    if _engine is None:
        _engine = SmartAIEngine()
    return _engine
