#!/usr/bin/env python
"""
Test script to verify export functionality
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.test import Client
from django.contrib.auth import get_user_model
from nominations.models import Nomination
from authentication.views import export_nominations_pdf, export_nominations_excel
from django.http import HttpRequest

User = get_user_model()

def test_export_functionality():
    """Test the export functionality for PDF and Excel"""
    
    print("🔍 Testing Export Functionality")
    print("=" * 40)
    
    # 1. Check if nominations exist
    nominations = Nomination.objects.all()
    print(f"📊 Total nominations: {nominations.count()}")
    
    if nominations.count() == 0:
        print("⚠️  No nominations found. Cannot test export functionality.")
        return
    
    # 2. Create admin user for testing
    admin_user, created = User.objects.get_or_create(
        username='testadmin',
        defaults={
            'email': 'admin@test.com',
            'is_staff': True,
            'is_superuser': True
        }
    )
    
    if created:
        admin_user.set_password('testpass123')
        admin_user.save()
        print("✅ Test admin user created")
    else:
        print("✅ Test admin user already exists")
    
    # 3. Test PDF export
    print(f"\n📄 Testing PDF Export")
    print("-" * 30)
    
    try:
        # Create a mock request
        request = HttpRequest()
        request.user = admin_user
        request.method = 'GET'
        
        # Test PDF export
        response = export_nominations_pdf(request, None)
        
        if response.status_code == 200:
            print("✅ PDF export successful")
            print(f"   Content-Type: {response.get('Content-Type', 'Not set')}")
            print(f"   Content-Disposition: {response.get('Content-Disposition', 'Not set')}")
            print(f"   Content Length: {len(response.content)} bytes")
            
            # Check if it's actually a PDF
            if response.content.startswith(b'%PDF'):
                print("✅ Valid PDF content detected")
            else:
                print("⚠️  Content doesn't appear to be a valid PDF")
        else:
            print(f"❌ PDF export failed: {response.status_code}")
            
    except Exception as e:
        print(f"❌ PDF export error: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # 4. Test Excel export
    print(f"\n📊 Testing Excel Export")
    print("-" * 30)
    
    try:
        # Test Excel export
        response = export_nominations_excel(request, nomination_ids=None)
        
        if response.status_code == 200:
            print("✅ Excel export successful")
            print(f"   Content-Type: {response.get('Content-Type', 'Not set')}")
            print(f"   Content-Disposition: {response.get('Content-Disposition', 'Not set')}")
            print(f"   Content Length: {len(response.content)} bytes")
            
            # Check if it's actually an Excel file
            if response.content.startswith(b'PK') or 'spreadsheetml' in response.get('Content-Type', ''):
                print("✅ Valid Excel content detected")
            else:
                print("⚠️  Content doesn't appear to be a valid Excel file")
        else:
            print(f"❌ Excel export failed: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Excel export error: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # 5. Test frontend export buttons
    print(f"\n🌐 Testing Frontend Export")
    print("-" * 30)
    
    client = Client()
    client.login(username='testadmin', password='testpass123')
    
    # Test the admin nomination management page
    response = client.get('/auth/admin/nomination-management/')
    if response.status_code == 200:
        print("✅ Admin nomination management page accessible")
        
        content = str(response.content)
        
        # Check for export buttons
        if 'export_pdf' in content:
            print("✅ PDF export button found")
        else:
            print("⚠️  PDF export button not found")
        
        if 'export_excel' in content:
            print("✅ Excel export button found")
        else:
            print("⚠️  Excel export button not found")
        
        if 'export_csv' in content:
            print("✅ CSV export button found")
        else:
            print("⚠️  CSV export button not found")
        
        # Test export form submission
        print(f"\n📤 Testing Export Form Submission")
        print("-" * 35)
        
        # Test PDF export form submission
        pdf_response = client.post('/auth/admin/nomination-management/', {
            'operation': 'export_pdf',
            'csrfmiddlewaretoken': response.context['csrf_token']
        })
        
        if pdf_response.status_code == 200:
            print("✅ PDF export form submission successful")
            if 'application/pdf' in pdf_response.get('Content-Type', ''):
                print("✅ PDF content type confirmed")
            else:
                print(f"⚠️  Unexpected content type: {pdf_response.get('Content-Type', 'Not set')}")
        else:
            print(f"❌ PDF export form submission failed: {pdf_response.status_code}")
        
        # Test Excel export form submission
        excel_response = client.post('/auth/admin/nomination-management/', {
            'operation': 'export_excel',
            'csrfmiddlewaretoken': response.context['csrf_token']
        })
        
        if excel_response.status_code == 200:
            print("✅ Excel export form submission successful")
            if 'spreadsheetml' in excel_response.get('Content-Type', ''):
                print("✅ Excel content type confirmed")
            else:
                print(f"⚠️  Unexpected content type: {excel_response.get('Content-Type', 'Not set')}")
        else:
            print(f"❌ Excel export form submission failed: {excel_response.status_code}")
        
    else:
        print(f"❌ Admin nomination management page failed: {response.status_code}")
    
    # 6. Show sample nomination data
    print(f"\n📋 Sample Nomination Data")
    print("-" * 30)
    
    for nomination in nominations[:3]:
        print(f"ID: {nomination.id}")
        print(f"  Nominee: {nomination.nominee_full_name or nomination.nominee.username}")
        print(f"  Award: {nomination.get_award_name_display() if nomination.award_name else 'N/A'}")
        print(f"  Category: {nomination.category.name if nomination.category else 'N/A'}")
        print(f"  Status: {nomination.get_status_display()}")
        print(f"  Payment: {nomination.get_payment_status_display()}")
        print(f"  Date: {nomination.submitted_at.strftime('%Y-%m-%d') if nomination.submitted_at else 'N/A'}")
        print()
    
    print(f"🎉 Export Functionality Test Complete!")
    print("=" * 40)

if __name__ == '__main__':
    test_export_functionality() 