#!/usr/bin/env python
"""
Test script for Import/Export functionality
This script tests the basic functionality of the import and export features.
"""

import os
import sys
import django
import pandas as pd
from io import StringIO, BytesIO

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from authentication.models import UserProfile, AuditLog, FileUpload
from django.utils import timezone
from datetime import timedelta

def test_import_functionality():
    """Test the import functionality with sample data."""
    print("Testing Import Functionality...")
    
    # Create sample CSV data for users
    sample_users_csv = """username,email,first_name,last_name,role,organization,is_active
testuser1,test1@example.com,Test,User1,regular_user,Test Org 1,True
testuser2,test2@example.com,Test,User2,moderator,Test Org 2,True
testuser3,test3@example.com,Test,User3,judge,Test Org 3,True"""
    
    # Create a mock file object
    from django.core.files.uploadedfile import SimpleUploadedFile
    file_content = sample_users_csv.encode('utf-8')
    mock_file = SimpleUploadedFile("test_users.csv", file_content, content_type="text/csv")
    
    # Test the import function
    from authentication.views import import_users_from_file
    
    # Create a mock request object
    class MockRequest:
        def __init__(self):
            self.user = User.objects.filter(is_superuser=True).first()
            if not self.user:
                # Create a superuser if none exists
                self.user = User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
    
    mock_request = MockRequest()
    
    try:
        result = import_users_from_file(mock_request, mock_file)
        print(f"Import result: {result}")
        
        if result['success']:
            print("✅ Import functionality test passed!")
            
            # Verify that users were created
            created_users = User.objects.filter(username__startswith='testuser')
            print(f"Created {created_users.count()} test users")
            
            # Clean up test data
            created_users.delete()
            print("🧹 Cleaned up test data")
        else:
            print(f"❌ Import functionality test failed: {result['message']}")
            
    except Exception as e:
        print(f"❌ Import functionality test failed with exception: {str(e)}")

def test_export_functionality():
    """Test the export functionality."""
    print("\nTesting Export Functionality...")
    
    try:
        from authentication.views import export_users_csv
        
        # Create a mock request
        class MockRequest:
            def __init__(self):
                self.user = User.objects.filter(is_superuser=True).first()
        
        mock_request = MockRequest()
        
        # Test CSV export
        response = export_users_csv(mock_request)
        
        if response.status_code == 200:
            print("✅ Export functionality test passed!")
            print(f"Response content type: {response['Content-Type']}")
            print(f"Response content length: {len(response.content)} bytes")
        else:
            print(f"❌ Export functionality test failed: Status code {response.status_code}")
            
    except Exception as e:
        print(f"❌ Export functionality test failed with exception: {str(e)}")

def test_pandas_functionality():
    """Test pandas functionality for Excel export."""
    print("\nTesting Pandas Functionality...")
    
    try:
        # Create sample data
        data = {
            'Name': ['John Doe', 'Jane Smith', 'Bob Johnson'],
            'Email': ['john@example.com', 'jane@example.com', 'bob@example.com'],
            'Role': ['Admin', 'User', 'Moderator']
        }
        
        # Create DataFrame
        df = pd.DataFrame(data)
        print("✅ DataFrame created successfully")
        
        # Test Excel export
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Test', index=False)
        
        excel_content = output.getvalue()
        print(f"✅ Excel file created successfully ({len(excel_content)} bytes)")
        
        # Test CSV export
        csv_output = StringIO()
        df.to_csv(csv_output, index=False)
        csv_content = csv_output.getvalue()
        print(f"✅ CSV export successful ({len(csv_content)} characters)")
        
        print("✅ Pandas functionality test passed!")
        
    except Exception as e:
        print(f"❌ Pandas functionality test failed: {str(e)}")

def test_audit_logging():
    """Test audit logging functionality."""
    print("\nTesting Audit Logging...")
    
    try:
        # Create a test audit log entry
        user = User.objects.filter(is_superuser=True).first()
        if not user:
            user = User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
        
        audit_log = AuditLog.objects.create(
            user=user,
            action='test_import_export',
            model_name='Test',
            object_id=1,
            object_repr='Test Object',
            details={'test': True, 'timestamp': timezone.now().isoformat()}
        )
        
        print(f"✅ Audit log created: {audit_log.id}")
        
        # Clean up
        audit_log.delete()
        print("🧹 Cleaned up test audit log")
        
    except Exception as e:
        print(f"❌ Audit logging test failed: {str(e)}")

def main():
    """Run all tests."""
    print("🚀 Starting Import/Export Functionality Tests")
    print("=" * 50)
    
    # Test pandas functionality first
    test_pandas_functionality()
    
    # Test audit logging
    test_audit_logging()
    
    # Test import functionality
    test_import_functionality()
    
    # Test export functionality
    test_export_functionality()
    
    print("\n" + "=" * 50)
    print("🏁 All tests completed!")

if __name__ == "__main__":
    main() 