"""
Script to package the PDS Dashboard project into a ZIP file.
Run from the project root: python create_zip.py
"""
import os
import zipfile

# Directories and files to include
INCLUDE = [
    'manage.py',
    'requirements.txt',
    'README.md',
    'pds_project',
    'dashboard',
    'data_processing',
    'templates',
    'static',
    'datasets',
]

EXCLUDE_DIRS = {'__pycache__', '.git', 'venv', 'env', 'staticfiles', 'media'}
EXCLUDE_EXTS = {'.pyc', '.pyo', '.db'}

ZIP_NAME = 'pds_analysis_dashboard.zip'
BASE = os.path.dirname(os.path.abspath(__file__))


def should_include(path):
    parts = path.replace('\\', '/').split('/')
    for part in parts:
        if part in EXCLUDE_DIRS:
            return False
    _, ext = os.path.splitext(path)
    if ext in EXCLUDE_EXTS:
        return False
    return True


with zipfile.ZipFile(ZIP_NAME, 'w', zipfile.ZIP_DEFLATED) as zf:
    for item in INCLUDE:
        item_path = os.path.join(BASE, item)
        if os.path.isfile(item_path):
            arcname = os.path.join('pds_analytic_dashboard', item)
            zf.write(item_path, arcname)
            print(f'Added: {arcname}')
        elif os.path.isdir(item_path):
            for root, dirs, files in os.walk(item_path):
                # Exclude certain directories
                dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
                for file in files:
                    full_path = os.path.join(root, file)
                    if should_include(full_path):
                        rel_path = os.path.relpath(full_path, BASE)
                        arcname = os.path.join('pds_analytic_dashboard', rel_path)
                        zf.write(full_path, arcname)
                        print(f'Added: {arcname}')

    # Create placeholder empty directories
    for placeholder_dir in ['media/charts', 'staticfiles']:
        placeholder = os.path.join('pds_analytic_dashboard', placeholder_dir, '.gitkeep')
        info = zipfile.ZipInfo(placeholder)
        zf.writestr(info, '')

print(f'\n✅ Created: {ZIP_NAME}')
print(f'   Size: {os.path.getsize(ZIP_NAME):,} bytes')
