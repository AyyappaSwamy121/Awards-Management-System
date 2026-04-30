#!/usr/bin/env python3
"""
Test script to verify sidebar changes:
1. Home and Profile links removed from sidebar
2. Hamburger menu added to header
3. Sidebar toggle functionality works
"""

import os
import sys
import django
from django.conf import settings

# Add the project directory to Python path
sys.path.append('/c/Users/Chandra/Downloads/csc (2)/csc/awards_ceremony_django_corrected/awards_ceremony_django_corrected/awards_ceremony_django')

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

def test_sidebar_template_changes():
    """Test that sidebar templates have been updated correctly"""
    
    print("🔍 Testing sidebar template changes...")
    
    # Test judge_base_with_sidebar.html
    sidebar_template_path = 'templates/base/judge_base_with_sidebar.html'
    if os.path.exists(sidebar_template_path):
        with open(sidebar_template_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Check that Home link is removed
        if 'judge_home' not in content:
            print("✅ Home link removed from sidebar")
        else:
            print("❌ Home link still present in sidebar")
            
        # Check that Profile link is removed
        if 'judge_profile' not in content:
            print("✅ Profile link removed from sidebar")
        else:
            print("❌ Profile link still present in sidebar")
            
        # Check that hamburger menu is added
        if 'headerSidebarToggle' in content:
            print("✅ Hamburger menu button added to header")
        else:
            print("❌ Hamburger menu button not found in header")
            
        # Check that sidebar toggle functionality is present
        if 'sidebar-toggle-btn' in content:
            print("✅ Sidebar toggle button styles added")
        else:
            print("❌ Sidebar toggle button styles not found")
    else:
        print("❌ Sidebar template not found")
    
    # Test judge_sidebar.html
    judge_sidebar_path = 'templates/base/judge_sidebar.html'
    if os.path.exists(judge_sidebar_path):
        with open(judge_sidebar_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Check that Home link is removed
        if 'ceremonies:home' not in content:
            print("✅ Home link removed from judge_sidebar.html")
        else:
            print("❌ Home link still present in judge_sidebar.html")
            
        # Check that Profile link is removed
        if 'judge_profile' not in content:
            print("✅ Profile link removed from judge_sidebar.html")
        else:
            print("❌ Profile link still present in judge_sidebar.html")
    else:
        print("❌ judge_sidebar.html template not found")

def test_dashboard_template_changes():
    """Test that dashboard template has been updated correctly"""
    
    print("\n🔍 Testing dashboard template changes...")
    
    dashboard_template_path = 'templates/authentication/judge_dashboard.html'
    if os.path.exists(dashboard_template_path):
        with open(dashboard_template_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Check that Profile action card is removed
        if 'judge_profile' not in content:
            print("✅ Profile action card removed from dashboard")
        else:
            print("❌ Profile action card still present in dashboard")
    else:
        print("❌ Dashboard template not found")

def test_navigation_structure():
    """Test that navigation structure is correct"""
    
    print("\n🔍 Testing navigation structure...")
    
    # Check that all judge templates extend the correct base
    judge_templates = [
        'templates/authentication/judge_dashboard.html',
        'templates/authentication/judge_analytics.html',
        'templates/authentication/judge_my_scores.html',
        'templates/authentication/judge_account.html',
        'templates/authentication/judge_profile.html',
    ]
    
    for template_path in judge_templates:
        if os.path.exists(template_path):
            with open(template_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
            if 'judge_base_with_sidebar' in content:
                print(f"✅ {template_path} extends sidebar base")
            else:
                print(f"❌ {template_path} does not extend sidebar base")
        else:
            print(f"⚠️  {template_path} not found")

def main():
    """Run all tests"""
    print("🚀 Testing Sidebar Changes")
    print("=" * 50)
    
    test_sidebar_template_changes()
    test_dashboard_template_changes()
    test_navigation_structure()
    
    print("\n" + "=" * 50)
    print("✅ Testing completed!")

if __name__ == "__main__":
    main() 