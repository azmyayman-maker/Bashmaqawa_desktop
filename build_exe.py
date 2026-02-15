import PyInstaller.__main__
import os
import shutil

# Clean previous build
if os.path.exists('dist'):
    shutil.rmtree('dist')
if os.path.exists('build'):
    shutil.rmtree('build')

# Define paths
icon_path = 'icon.ico'
separator = ';' if os.name == 'nt' else ':'

# PyInstaller arguments
args = [
    'main.py',
    '--name=Bashmaqawal',
    '--noconsole',
    '--onefile',
    f'--icon={icon_path}',
    '--clean',
    
    # Data Files (Source;Dest)
    f'--add-data=ui{separator}ui',
    f'--add-data=utils{separator}utils',
    f'--add-data=database{separator}database', 
    f'--add-data=ai{separator}ai',
    f'--add-data=config.json{separator}.',
    
    # Hidden Imports (Explicitly include dependencies that might be missed)
    '--hidden-import=sqlite3',
    '--hidden-import=PySide6',
    '--hidden-import=arabic_reshaper',
    '--hidden-import=bidi.algorithm',
    '--hidden-import=sklearn',
    '--hidden-import=sklearn.utils._typedefs',
    '--hidden-import=sklearn.neighbors._partition_nodes',
    '--hidden-import=scipy.special',
    '--hidden-import=scipy.spatial.transform._rotation_groups',
    '--hidden-import=joblib',
    '--hidden-import=matplotlib',
    '--hidden-import=matplotlib.backends.backend_qt5agg',
    
    # Exclude unnecessary modules to save size (optional)
    '--exclude-module=tkinter',
]

print("🚀 Starting Build Process...")
PyInstaller.__main__.run(args)
print("✅ Build Complete! Check the 'dist' folder.")
