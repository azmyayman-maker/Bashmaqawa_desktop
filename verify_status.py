import sys
from database.manager import DatabaseManager
from config import load_config
load_config() # ensuring config is loaded

def test_status_update():
    db = DatabaseManager()
    
    # 1. Create a dummy project
    print("Creating dummy project...")
    db.add_project("StatusTest", "Tester", "Cairo", 100, 1000, "Pending")
    
    # Get ID
    projects = db.get_all_projects()
    target_project = None
    for p in projects:
        if p[1] == "StatusTest":
            target_project = p
            break
            
    if not target_project:
        print("❌ Failed to create project")
        return
        
    pid = target_project[0]
    print(f"Project created with ID {pid}, Status: {target_project[7]}")
    
    # 2. Update Status
    new_status = "Completed"
    print(f"Updating status to {new_status}...")
    db.update_project_status(pid, new_status)
    
    # 3. Verify
    updated_project = db.get_project_by_id(pid)
    print(f"Current status: {updated_project[7]}")
    
    if updated_project[7] == new_status:
        print("✅ Status update SUCCESS")
    else:
        print("❌ Status update FAILED")
        
    # Cleanup
    db.delete_project(pid)
    print("Cleanup done.")

if __name__ == "__main__":
    test_status_update()
