from database.manager import DatabaseManager
from datetime import date
from config import load_config
load_config()

def verify_attendance_update():
    db = DatabaseManager()
    today = date.today().isoformat()
    
    print("1. Setup: Creating worker, project, initial record...")
    
    # 1. Add Workers & Project
    db.add_worker("TestWorker_Edit", "TestRole", 150, "01000000000")
    db.add_project("TestProject_Edit", "Client", "Loc", 100, 1000, "Active")
    
    # Get IDs
    workers = db.get_all_workers_including_archived()
    w_id = [w[0] for w in workers if w[1] == "TestWorker_Edit"][0]
    
    projects = db.get_all_projects()
    p_id_1 = [p[0] for p in projects if p[1] == "TestProject_Edit"][0]
    
    # Create another project for switching
    db.add_project("TestProject_Switch", "Client", "Loc", 100, 1000, "Active")
    projects = db.get_all_projects()
    p_id_2 = [p[0] for p in projects if p[1] == "TestProject_Switch"][0]
    
    # 2. Add Initial Attendance
    db.record_attendance(w_id, p_id_1, today, "Absent")
    
    # Get Log ID
    att = db.get_attendance_by_worker(w_id) # returns list of tuples
    # (id, worker_id, project_id, date, status, project_name) or similar depending on query
    # based on manager.py: SELECT a.*, p.name ... 
    # id is index 0
    log_id = att[0][0]
    initial_status = att[0][4] # status 
    initial_project = att[0][2] # project_id
    
    print(f"   Initial Record: ID={log_id}, Status={initial_status}, ProjectID={initial_project}")
    
    # 3. Test Update
    print("2. Testing update_attendance_log...")
    new_status = "Present"
    # Call the new function
    db.update_attendance_log(log_id, new_status, p_id_2)
    
    # 4. Verify
    att_updated = db.get_attendance_by_worker(w_id)
    updated_record = att_updated[0]
    
    u_status = updated_record[4]
    u_project = updated_record[2]
    
    print(f"   Updated Record: Status={u_status}, ProjectID={u_project}")
    
    if u_status == "Present" and u_project == p_id_2:
        print("✅ SUCCESS: Attendance updated correctly.")
    else:
        print("❌ FAILED: Values did not match expected.")

    # Cleanup
    db.delete_worker(w_id)
    db.delete_project(p_id_1)
    db.delete_project(p_id_2)


if __name__ == "__main__":
    verify_attendance_update()
