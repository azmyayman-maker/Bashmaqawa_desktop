"""
Data Query Assistant - AI-powered interface for database queries.
Translates natural language questions into database operations.
"""
import json
import re
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

from database.manager import DatabaseManager
from ai.ollama.service import get_ollama_service
from ai.ollama.prompts import (
    SYSTEM_PROMPTS,
    build_data_query_classification_prompt,
    build_data_response_prompt
)


class DataQueryAssistant:
    """
    Assistant for handling database-related queries.
    Uses LLM to understand intent and DatabaseManager to fetch data.
    """
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.ollama = get_ollama_service()
        
    def is_data_query(self, question: str) -> Dict[str, Any]:
        """
        Determine if the question requires database access.
        
        Returns:
            Dict with 'needs_db', 'query_type', and 'entity'
        """
        try:
            prompt = build_data_query_classification_prompt(question)
            
            response = self.ollama.generate(
                prompt=prompt,
                system=SYSTEM_PROMPTS["data_assistant"],
                use_context=False, # Stateless analysis
                temperature=0.1     # High precision
            )
            
            result_text = response.get("response", "{}").strip()
            
            # Extract JSON if wrapped in code blocks
            if "```json" in result_text:
                match = re.search(r"```json\s*(\{.*?\})\s*```", result_text, re.DOTALL)
                if match:
                    result_text = match.group(1)
            elif "{" in result_text and "}" in result_text:
                 # Try to find the JSON object
                start = result_text.find("{")
                end = result_text.rfind("}") + 1
                result_text = result_text[start:end]
            
            return json.loads(result_text)
            
        except Exception as e:
            print(f"[DataQueryAssistant] Classification error: {e}")
            return {"needs_db": False}

    def answer_data_query(self, question: str, classification: Dict) -> Dict:
        """
        Execute database query and return formatted answer.
        """
        query_type = classification.get("query_type")
        entity = classification.get("entity")
        
        try:
            # 1. Fetch data based on type
            data = None
            
            if query_type == "attendance":
                data = self._handle_attendance_query(entity, question)
            elif query_type == "balance":
                data = self._handle_balance_query(entity)
            elif query_type == "transactions":
                data = self._handle_transaction_query(entity, question)
            elif query_type == "projects":
                data = self._handle_project_query(entity)
            else:
                return {"success": False, "answer": "عذراً، لم أفهم نوع الاستعلام المطلوب بدقة."}
            
            if not data:
                return {
                    "success": True, 
                    "answer": f"عذراً، لم أجد معلومات مسجلة في قاعدة البيانات بخصوص '{entity if entity else 'سؤالك'}'."
                }
                
            # 2. Generate natural language response
            prompt = build_data_response_prompt(question, str(data))
            response = self.ollama.generate(
                prompt=prompt,
                system=SYSTEM_PROMPTS["data_assistant"],
                temperature=0.3
            )
            
            return {
                "success": True,
                "answer": response.get("response", "").strip(),
                "data_source": "database"
            }
            
        except Exception as e:
            print(f"[DataQueryAssistant] Query execution error: {e}")
            return {"success": False, "answer": "حدث خطأ أثناء البحث في قاعدة البيانات."}

    # ========================== Query Handlers ==========================

    def _handle_attendance_query(self, entity_name: str, question: str) -> Any:
        """Handle attendance related queries."""
        with self.db_manager.get_cursor() as cursor:
            # Find worker
            worker_id = self._find_worker_id(cursor, entity_name)
            if not worker_id:
                return "لم يتم العثور على اسم عامل مطابق."

            # Check context for date range or counts
            if "أيام" in question or "عدد" in question or "كم يوم" in question:
                # Count total work days
                cursor.execute("""
                    SELECT count(*) FROM attendance 
                    WHERE worker_id = ? AND status IN ('Present', 'Late')
                """, (worker_id,))
                count = cursor.fetchone()[0]
                
                cursor.execute("SELECT name FROM workers WHERE id = ?", (worker_id,))
                name = cursor.fetchone()[0]
                
                return f"إجمالي أيام عمل {name}: {count} يوم"
            
            elif "متى" in question or "تاريخ" in question:
                 # List recent attendance
                cursor.execute("""
                    SELECT date, status, p.name 
                    FROM attendance a
                    LEFT JOIN projects p ON a.project_id = p.id
                    WHERE worker_id = ? 
                    ORDER BY date DESC LIMIT 5
                """, (worker_id,))
                
                rows = cursor.fetchall()
                if not rows:
                    return f"لا يوجد سجل حضور للعامل."
                    
                return [f"التاريخ: {r[0]}, الحالة: {r[1]}, المشروع: {r[2]}" for r in rows]
                
            return "سجلات الحضور موجودة (يرجى تحديد السؤال عن عدد الأيام أو التواريخ)."

    def _handle_balance_query(self, entity_name: str) -> Any:
        """Handle account balance queries."""
        with self.db_manager.get_cursor() as cursor:
            if entity_name:
                # Specific account
                cursor.execute("""
                    SELECT name, balance 
                    FROM accounts 
                    WHERE name LIKE ?
                """, (f"%{entity_name}%",))
            else:
                # All main accounts
                cursor.execute("SELECT name, balance FROM accounts")
                
            rows = cursor.fetchall()
            if not rows and entity_name:
                return "لم يتم العثور على حساب بهذا الاسم."
                
            return [f"الحساب: {r[0]}, الرصيد: {r[1]:,.2f}" for r in rows]

    def _handle_transaction_query(self, entity_name: str, question: str) -> Any:
        """Handle transaction/money queries."""
        with self.db_manager.get_cursor() as cursor:
            # Try to match worker name first?
            worker_id = self._find_worker_id(cursor, entity_name) if entity_name else None
            
            if worker_id and ("أخذ" in question or "حصل" in question or "سلف" in question):
                # Search transactions/advances for this worker
                cursor.execute("""
                    SELECT amount, date, description 
                    FROM transactions 
                    WHERE description LIKE ? 
                    ORDER BY date DESC LIMIT 5
                """, (f"%{entity_name}%",))
                rows = cursor.fetchall()
                if rows:
                     return [f"المبلغ: {r[0]}, التاريخ: {r[1]}, البيان: {r[2]}" for r in rows]
                     
                return "لا توجد معاملات مالية حديثة مسجلة بهذا الاسم في الوصف."

            # General transaction search
            query = "SELECT amount, date, description, type FROM transactions ORDER BY date DESC LIMIT 5"
            if entity_name:
                 # Search in description
                cursor.execute("""
                    SELECT amount, date, description, type 
                    FROM transactions 
                    WHERE description LIKE ? 
                    ORDER BY date DESC LIMIT 5
                """, (f"%{entity_name}%",))
            else:
                cursor.execute(query)
                
            rows = cursor.fetchall()
            return [f"المعاملة: {r[3]}, المبلغ: {r[0]}, التاريخ: {r[1]}, البيان: {r[2]}" for r in rows]

    def _handle_project_query(self, entity_name: str) -> Any:
        """Handle project queries."""
        with self.db_manager.get_cursor() as cursor:
            if entity_name:
                 cursor.execute("""
                    SELECT name, status, client_name, location 
                    FROM projects 
                    WHERE name LIKE ?
                """, (f"%{entity_name}%",))
            else:
                # Summary of active projects
                cursor.execute("""
                    SELECT name, status, client_name 
                    FROM projects 
                    WHERE status = 'Active'
                """)
                
            rows = cursor.fetchall()
            if not rows:
                 return "لا توجد مشاريع بهذا الوصف."
                 
            return [f"المشروع: {r[0]}, الحالة: {r[1]}, العميل: {r[2]}" for r in rows]

    def _find_worker_id(self, cursor, name_part: str) -> Optional[int]:
        """Find worker ID by name part."""
        if not name_part:
            return None
        cursor.execute("SELECT id FROM workers WHERE name LIKE ?", (f"%{name_part}%",))
        result = cursor.fetchone()
        return result[0] if result else None
