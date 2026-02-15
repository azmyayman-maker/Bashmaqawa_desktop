"""
Text-to-SQL Engine for Qwen AI.
Converts natural language queries to safe, read-only SQL statements.
"""
import re
import sqlite3
from typing import Optional, Dict, List, Any, Tuple
from .db_schema import SchemaExtractor
from .connector import QwenConnector


class SQLSafetyViolation(Exception):
    """Raised when generated SQL contains unsafe operations."""
    pass


class TextToSQLEngine:
    """
    Convert natural language to SQL using Qwen 2.5-Coder.
    Enforces read-only constraints to prevent data corruption.
    """
    
    # SQL keywords that indicate write operations
    UNSAFE_KEYWORDS = [
        'INSERT', 'UPDATE', 'DELETE', 'DROP', 'ALTER', 'CREATE',
        'TRUNCATE', 'REPLACE', 'MERGE', 'GRANT', 'REVOKE'
    ]
    
    def __init__(
        self,
        db_path: str,
        qwen_connector: QwenConnector,
        include_examples: bool = True
    ):
        """
        Initialize Text-to-SQL engine.
        
        Args:
            db_path: Path to SQLite database
            qwen_connector: QwenConnector instance for AI generation
            include_examples: Include example queries in prompts
        """
        self.db_path = db_path
        self.qwen = qwen_connector
        self.schema_extractor = SchemaExtractor(db_path)
        self.include_examples = include_examples
        
        # Build schema context for prompts
        self._schema_text = self.schema_extractor.get_simplified_schema_text(
            include_tables=self.schema_extractor.get_key_tables()
        )
    
    def parse_query(self, natural_language: str) -> str:
        """
        Convert natural language query to SQL.
        
        Args:
            natural_language: User's question in Arabic or English
            
        Returns:
            Generated SQL query string
            
        Raises:
            RuntimeError: If SQL generation fails
        """
        # Build prompt with schema and examples
        prompt = self._build_text_to_sql_prompt(natural_language)
        
        try:
            response = self.qwen.generate(
                prompt=prompt,
                system=self._get_system_prompt(),
                temperature=0.1,  # Low temperature for precise SQL
                max_tokens=500
            )
            
            # Extract SQL from response
            sql = self._extract_sql_from_response(
                self.qwen.extract_response_text(response)
            )
            
            if not sql:
                raise RuntimeError("Failed to generate SQL from natural language query")
            
            return sql
            
        except Exception as e:
            raise RuntimeError(f"SQL generation error: {e}")
    
    def validate_sql(self, sql: str) -> bool:
        """
        Validate that SQL is read-only and safe to execute.
        
        Args:
            sql: SQL query to validate
            
        Returns:
            True if SQL is safe, False otherwise
            
        Raises:
            SQLSafetyViolation: If SQL contains unsafe operations
        """
        sql_upper = sql.upper().strip()
        
        # Check for unsafe keywords
        for keyword in self.UNSAFE_KEYWORDS:
            if keyword in sql_upper:
                raise SQLSafetyViolation(
                    f"SQL contains unsafe operation: {keyword}. Only SELECT queries are allowed."
                )
        
        # Must start with SELECT
        if not sql_upper.startswith('SELECT'):
            raise SQLSafetyViolation("Query must be a SELECT statement")
        
        # Check for multiple statements (SQL injection attempt)
        if ';' in sql and not sql.strip().endswith(';'):
            raise SQLSafetyViolation("Multiple SQL statements not allowed")
        
        return True
    
    def execute_safe(self, sql: str) -> List[Dict[str, Any]]:
        """
        Execute validated SQL query and return results.
        
        Args:
            sql: SQL query to execute (must pass validation)
            
        Returns:
            List of result rows as dictionaries
            
        Raises:
            SQLSafetyViolation: If SQL is not safe
            RuntimeError: If execution fails
        """
        # Validate first
        self.validate_sql(sql)
        
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        cursor = conn.cursor()
        
        try:
            cursor.execute(sql)
            rows = cursor.fetchall()
            
            # Convert to list of dicts
            results = [dict(row) for row in rows]
            
            return results
            
        except sqlite3.Error as e:
            raise RuntimeError(f"SQL execution error: {e}")
        finally:
            conn.close()
    
    def query_and_explain(self, natural_language: str) -> Dict[str, Any]:
        """
        Generate SQL, execute it, and provide natural language explanation.
        
        Args:
            natural_language: User's question
            
        Returns:
            Dict with 'sql', 'results', 'explanation', and 'success' keys
        """
        try:
            # 1. Generate SQL
            sql = self.parse_query(natural_language)
            
            # 2. Execute
            results = self.execute_safe(sql)
            
            # 3. Generate natural language explanation
            explanation = self._generate_explanation(
                natural_language,
                sql,
                results
            )
            
            return {
                'success': True,
                'sql': sql,
                'results': results,
                'explanation': explanation,
                'row_count': len(results)
            }
            
        except SQLSafetyViolation as e:
            return {
                'success': False,
                'error': f"Security violation: {str(e)}",
                'sql': None,
                'results': []
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'sql': None,
                'results': []
            }
    
    # ==================== Private Methods ====================
    
    def _get_system_prompt(self) -> str:
        """Get system prompt for Qwen SQL generation."""
        return """You are a SQL expert specialized in SQLite. Your task is to convert natural language queries to precise SQL statements.

**Rules:**
1. ONLY generate SELECT statements (no INSERT, UPDATE, DELETE, DROP, etc.)
2. Use SQLite syntax and functions
3. Support both Arabic and English queries
4. Use meaningful aliases for column names
5. Format SQL for readability
6. Return ONLY the SQL query, no explanations

**Important:**
- Use date('now') for current date
- Use date('now', '-7 days') for date arithmetic
- Use LIKE '%text%' for partial text matching
- Use JOIN to combine related tables
- Always check for NULL values when appropriate"""
    
    def _build_text_to_sql_prompt(self, natural_language: str) -> str:
        """Build prompt for Text-to-SQL generation."""
        prompt_parts = [
            "Convert the following question to a SQL query.\n",
            f"**Question:** {natural_language}\n",
            f"\n**Database Schema:**\n{self._schema_text}\n"
        ]
        
        if self.include_examples:
            examples = self.schema_extractor.get_example_queries()
            prompt_parts.append("\n**Example Queries:**")
            for nl, sql in examples[:5]:  # Include first 5 examples
                prompt_parts.append(f"\nQ: {nl}")
                prompt_parts.append(f"SQL: {sql}")
        
        prompt_parts.append("\n\n**Generate SQL query for the question above:**")
        
        return "\n".join(prompt_parts)
    
    def _extract_sql_from_response(self, response_text: str) -> str:
        """Extract SQL query from AI response."""
        # Remove markdown code blocks if present
        if '```sql' in response_text:
            match = re.search(r'```sql\s*(.*?)\s*```', response_text, re.DOTALL)
            if match:
                return match.group(1).strip()
        
        if '```' in response_text:
            match = re.search(r'```\s*(.*?)\s*```', response_text, re.DOTALL)
            if match:
                return match.group(1).strip()
        
        # Try to find SELECT statement
        lines = response_text.strip().split('\n')
        sql_lines = []
        in_sql = False
        
        for line in lines:
            line_upper = line.upper().strip()
            
            if line_upper.startswith('SELECT'):
                in_sql = True
            
            if in_sql:
                sql_lines.append(line)
                
                # Stop at semicolon or empty line
                if line.strip().endswith(';') or (not line.strip() and sql_lines):
                    break
        
        if sql_lines:
            return '\n'.join(sql_lines).strip()
        
        # Fallback: return entire response if it looks like SQL
        if 'SELECT' in response_text.upper():
            return response_text.strip()
        
        return ""
    
    def _generate_explanation(
        self,
        question: str,
        sql: str,
        results: List[Dict[str, Any]]
    ) -> str:
        """
        Generate natural language explanation of query results.
        
        Args:
            question: Original user question
            sql: Executed SQL query
            results: Query results
            
        Returns:
            Natural language explanation
        """
        # Format results for AI
        result_summary = self._format_results_for_explanation(results)
        
        prompt = f"""Based on the database query results, provide a natural language answer to the user's question.

**User Question:** {question}

**SQL Query:** {sql}

**Results:** {result_summary}

**Instructions:**
- Answer in the same language as the question (Arabic or English)
- Be concise and clear
- Include specific numbers and names from the results
- If no results, say so clearly

**Natural Language Answer:**"""
        
        try:
            response = self.qwen.generate(
                prompt=prompt,
                system="You are a helpful database assistant. Answer questions based on query results clearly and concisely.",
                temperature=0.5,
                max_tokens=300
            )
            
            return self.qwen.extract_response_text(response).strip()
            
        except Exception as e:
            # Fallback to simple result formatting
            return self._simple_result_format(results)
    
    def _format_results_for_explanation(self, results: List[Dict[str, Any]]) -> str:
        """Format results as text for AI explanation prompt."""
        if not results:
            return "No results found."
        
        if len(results) > 10:
            return f"Found {len(results)} rows. First 10: {results[:10]}"
        
        return str(results)
    
    def _simple_result_format(self, results: List[Dict[str, Any]]) -> str:
        """Simple fallback result formatting."""
        if not results:
            return "لم يتم العثور على نتائج. (No results found.)"
        
        if len(results) == 1 and len(results[0]) == 1:
            # Single value result
            value = list(results[0].values())[0]
            return f"النتيجة: {value}"
        
        # Multiple rows
        lines = [f"عدد النتائج: {len(results)} (Found {len(results)} results)"]
        for i, row in enumerate(results[:5], 1):
            lines.append(f"{i}. {row}")
        
        if len(results) > 5:
            lines.append(f"... و {len(results) - 5} نتائج أخرى")
        
        return "\n".join(lines)
