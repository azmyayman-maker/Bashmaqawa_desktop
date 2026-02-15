
import sys
import os
import json

# Add project root to path
sys.path.append(os.getcwd())

from database.manager import DatabaseManager
from ai.rag.data_assistant import DataQueryAssistant
from database.schema import init_db

def test_data_assistant():
    print("--- Initializing DB ---")
    init_db()
    db_manager = DatabaseManager()
    
    assistant = DataQueryAssistant(db_manager)
    
    print("\n--- Test 1: Attendance Query Logic (Mock Classification) ---")
    # Simulate classification result for "How many days did Mahmood work?"
    # Looking for 'محمود السيراميك' who is in the seed data
    classification = {
        "needs_db": True,
        "query_type": "attendance",
        "entity": "محمود"
    }
    question = "كم يوم عمل محمود؟"
    
    result = assistant.answer_data_query(question, classification)
    print(f"Question: {question}")
    print(f"Classification: {classification}")
    print(f"Result: {result}")
    
    if result["success"]:
        print("[OK] Attendance query success")
    else:
        print("[FAIL] Attendance query failed")

    print("\n--- Test 2: Balance Query Logic (Mock Classification) ---")
    classification = {
        "needs_db": True,
        "query_type": "balance",
        "entity": "البنك"
    }
    question = "كم رصيد البنك؟"
    
    result = assistant.answer_data_query(question, classification)
    print(f"Question: {question}")
    print(f"Result: {result}")
    
    if result["success"]:
        print("[OK] Balance query success")
    else:
        print("[FAIL] Balance query failed")
        
    print("\n--- Test 3: Project Query Logic (Mock Classification) ---")
    classification = {
        "needs_db": True,
        "query_type": "projects",
        "entity": None
    }
    question = "ما هي المشاريع النشطة؟"
    
    result = assistant.answer_data_query(question, classification)
    print(f"Question: {question}")
    print(f"Result: {result}")
    
    if result["success"]:
         print("[OK] Project query success")

    print("\n--- Test 4: Live Classification (Requires Ollama) ---")
    try:
        q = "كم رصيد الخزنة؟"
        print(f"Question: {q}")
        cls = assistant.is_data_query(q)
        print(f"Live Classification Result: {cls}")
        if cls.get("needs_db"):
             print("[OK] Classification worked (Ollama is running)")
        else:
             print("[WARN] Classification returned false (Ollama might be down or model issues)")
    except Exception as e:
        print(f"[ERROR] Live classification skipped: {e}")

if __name__ == "__main__":
    test_data_assistant()
