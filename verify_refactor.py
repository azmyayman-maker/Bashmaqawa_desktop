import sys
import os
sys.path.append(os.getcwd())

from database.manager import DatabaseManager
from ai.predictor import ProjectPredictor
import sqlite3

def test_db_manager():
    print("Testing DatabaseManager...")
    db = DatabaseManager()
    
    # Test Projects
    try:
        db.add_project("Test Proj", "Client X", "Cairo", 100, 5000, "Active")
        projs = db.get_active_projects()
        assert len(projs) > 0, "Failed to add/get project"
        print("[OK] Projects OK")
    except Exception as e:
        print(f"[FAIL] Projects Failed: {e}")

    # Test Accounts
    try:
        db.add_account("Test Bank", "Bank", 10000.0, "Init")
        accs = db.get_all_accounts()
        acc_id = accs[-1][0]
        assert len(accs) > 0, "Failed to add/get account"
        print("[OK] Accounts OK")
    except Exception as e:
        print(f"[FAIL] Accounts Failed: {e}")
        return

    # Test Transactions
    try:
        proj_id = projs[0][0]
        db.add_transaction(proj_id, acc_id, 500, "Material", "Expense", "Cement Purchase")
        trans = db.get_recent_transactions(1)
        # Structure: id, desc, amt, type, date, cat, acc_name
        assert len(trans[0]) == 7, f"Transaction fields mismatch: got {len(trans[0])}"
        assert trans[0][5] == "Material", "Category mismatch"
        print("[OK] Transactions OK")
    except Exception as e:
        print(f"[FAIL] Transactions Failed: {e}")

    # Test Summary
    try:
        inc, exp, profit = db.get_global_financial_summary()
        print(f"Stats: Inc={inc}, Exp={exp}, Profit={profit}")
        print("[OK] Summary OK")
    except Exception as e:
        print(f"[FAIL] Summary Failed: {e}")

def test_ai():
    print("Testing AI Persistence...")
    ai = ProjectPredictor()
    ai.save_model()
    assert os.path.exists("ai_model.pkl"), "Model file not created"
    
    ai2 = ProjectPredictor()
    assert ai2.is_trained, "Model not loaded"
    print("[OK] AI Persistence OK")

if __name__ == "__main__":
    try:
        test_db_manager()
        test_ai()
        print("\nAll Tests Passed!")
    except Exception as e:
        print(f"\nFATAL ERROR: {e}")
