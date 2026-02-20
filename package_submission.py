#!/usr/bin/env python3
"""
Package the project for submission.
Creates a zip file with all necessary files.
"""

import zipfile
import os
from pathlib import Path
from datetime import datetime


def create_submission_package():
    """Create a zip file for submission"""
    
    # Files to include
    files_to_include = [
        'status_monitor.py',
        'multi_provider_example.py',
        'test_connection.py',
        'requirements.txt',
        'config.json',
        'README.md',
        'DEPLOYMENT.md',
        '.gitignore'
    ]
    
    # Create zip filename with timestamp
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    zip_filename = f'openai_status_monitor_{timestamp}.zip'
    
    print(f"Creating submission package: {zip_filename}")
    print("-" * 80)
    
    with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for filename in files_to_include:
            if os.path.exists(filename):
                zipf.write(filename)
                print(f"✓ Added: {filename}")
            else:
                print(f"✗ Missing: {filename}")
    
    print("-" * 80)
    print(f"✓ Package created successfully: {zip_filename}")
    print(f"File size: {os.path.getsize(zip_filename) / 1024:.2f} KB")
    print()
    print("Next steps:")
    print("1. Test the package by extracting it to a new directory")
    print("2. Send the zip file to: be+submissions@bolna.ai")
    print("3. Include a link to the hosted version (if applicable)")
    

if __name__ == '__main__':
    create_submission_package()
