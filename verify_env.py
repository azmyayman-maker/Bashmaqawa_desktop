
import sys
try:
    import sklearn
    print("sklearn imported successfully")
except ImportError as e:
    print(f"Failed to import sklearn: {e}")

try:
    from ui.main_window import MainWindow
    print("MainWindow imported successfully")
except ImportError as e:
    print(f"Failed to import MainWindow: {e}")
except Exception as e:
    print(f"Import of MainWindow failed with other error: {e}")


print(f"Python executable: {sys.executable}")
print(f"PYTHONPATH: {sys.path}")
print(f"Files in current dir: {os.listdir('.')}")

