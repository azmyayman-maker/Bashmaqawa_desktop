"""
Agent Router for Qwen AI Engine.
Classifies user intent and routes queries to specialized agents.
"""
import json
import re
from typing import Dict, Any, Optional
from .connector import QwenConnector
from .agent_prompts import get_intent_classification_prompt


class AgentRouter:
    """
    Classify user queries and route to appropriate specialized agent.
    Supports: HR, Financial, Project Manager, Document RAG, and General agents.
    """
    
    VALID_AGENTS = ['hr_agent', 'financial_agent', 'project_manager_agent', 'document_rag', 'general']
    
    def __init__(self, qwen_connector: QwenConnector):
        """
        Initialize agent router.
        
        Args:
            qwen_connector: QwenConnector instance for AI classification
        """
        self.qwen = qwen_connector
    
    def classify_intent(self, user_question: str) -> Dict[str, Any]:
        """
        Classify user intent to determine which agent should handle the query.
        
        Args:
            user_question: User's natural language question
            
        Returns:
            Dict with 'agent', 'confidence', 'needs_db', and 'query_type' keys
        """
        try:
            prompt = get_intent_classification_prompt(user_question)
            
            response = self.qwen.generate(
                prompt=prompt,
                temperature=0.1,  # Low temperature for precise classification
                max_tokens=200
            )
            
            result_text = self.qwen.extract_response_text(response).strip()
            
            # Extract JSON from response
            classification = self._extract_json_from_response(result_text)
            
            # Validate and set defaults
            classification = self._validate_classification(classification)
            
            return classification
            
        except Exception as e:
            print(f"[AgentRouter] Classification error: {e}")
            # Fallback to keyword-based classification
            return self._fallback_classification(user_question)
    
    def route_query(
        self,
        user_question: str,
        classification: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Route query to appropriate agent based on classification.
        
        Args:
            user_question: User's question
            classification: Pre-computed classification (will classify if None)
            
        Returns:
            Agent name to handle the query
        """
        if classification is None:
            classification = self.classify_intent(user_question)
        
        agent = classification.get('agent', 'general')
        
        # Ensure valid agent
        if agent not in self.VALID_AGENTS:
            agent = 'general'
        
        return agent
    
    def needs_database_access(
        self,
        user_question: str,
        classification: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Determine if query requires database access.
        
        Args:
            user_question: User's question
            classification: Pre-computed classification (will classify if None)
            
        Returns:
            True if database access needed, False otherwise
        """
        if classification is None:
            classification = self.classify_intent(user_question)
        
        # Document RAG doesn't need database
        if classification.get('agent') == 'document_rag':
            return False
        
        # Check needs_db flag
        return classification.get('needs_db', True)
    
    # ==================== Private Methods ====================
    
    def _extract_json_from_response(self, response_text: str) -> Dict[str, Any]:
        """Extract JSON object from AI response."""
        # Try to find JSON in code blocks
        if '```json' in response_text:
            match = re.search(r'```json\s*(\{.*?\})\s*```', response_text, re.DOTALL)
            if match:
                return json.loads(match.group(1))
        
        if '```' in response_text:
            match = re.search(r'```\s*(\{.*?\})\s*```', response_text, re.DOTALL)
            if match:
                return json.loads(match.group(1))
        
        # Try to find JSON object directly
        if '{' in response_text and '}' in response_text:
            start = response_text.find('{')
            end = response_text.rfind('}') + 1
            json_str = response_text[start:end]
            return json.loads(json_str)
        
        raise ValueError("No JSON found in response")
    
    def _validate_classification(self, classification: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and set defaults for classification result."""
        # Ensure required fields
        if 'agent' not in classification:
            classification['agent'] = 'general'
        
        if classification['agent'] not in self.VALID_AGENTS:
            classification['agent'] = 'general'
        
        # Set defaults
        classification.setdefault('confidence', 0.8)
        classification.setdefault('needs_db', True)
        classification.setdefault('query_type', 'general')
        
        # Auto-set needs_db based on agent
        if classification['agent'] == 'document_rag':
            classification['needs_db'] = False
        
        return classification
    
    def _fallback_classification(self, user_question: str) -> Dict[str, Any]:
        """
        Fallback keyword-based classification when AI fails.
        
        Args:
            user_question: User's question
            
        Returns:
            Classification dict
        """
        question_lower = user_question.lower()
        
        # HR keywords (Arabic and English)
        hr_keywords = [
            'عامل', 'حضور', 'غياب', 'راتب', 'iban', 'worker', 'attendance',
            'absent', 'salary', 'employee', 'رقم قومي', 'هاتف'
        ]
        
        # Financial keywords
        financial_keywords = [
            'فاتورة', 'حساب', 'رصيد', 'مصروف', 'إيراد', 'invoice', 'account',
            'balance', 'expense', 'income', 'transaction', 'financial', 'cash'
        ]
        
        # Project keywords
        project_keywords = [
            'مشروع', 'موقع', 'عميل', 'project', 'site', 'client',
            'location', 'status', 'deadline', 'تقدم', 'progress'
        ]
        
        # Document keywords
        document_keywords = [
            'عقد', 'مستند', 'ملف', 'contract', 'document', 'file',
            'pdf', 'بند', 'clause', 'جزاءات'
        ]
        
        # Check keywords
        if any(keyword in question_lower for keyword in hr_keywords):
            return {
                'agent': 'hr_agent',
                'confidence': 0.7,
                'needs_db': True,
                'query_type': 'attendance'
            }
        
        if any(keyword in question_lower for keyword in financial_keywords):
            return {
                'agent': 'financial_agent',
                'confidence': 0.7,
                'needs_db': True,
                'query_type': 'balance'
            }
        
        if any(keyword in question_lower for keyword in project_keywords):
            return {
                'agent': 'project_manager_agent',
                'confidence': 0.7,
                'needs_db': True,
                'query_type': 'projects'
            }
        
        if any(keyword in question_lower for keyword in document_keywords):
            return {
                'agent': 'document_rag',
                'confidence': 0.7,
                'needs_db': False,
                'query_type': 'document'
            }
        
        # Default: general agent
        return {
            'agent': 'general',
            'confidence': 0.5,
            'needs_db': False,
            'query_type': 'general'
        }
