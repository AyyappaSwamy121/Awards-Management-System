#!/usr/bin/env python
"""
Script to update all email templates to use the base template with the CSC India logo.
This will ensure all emails have consistent branding and the organization logo.
"""
import os
import re

def update_email_template(template_path, template_name):
    """Update a single email template to use the base template."""
    
    # Read the current template
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Check if it already extends the base template
    if '{% extends' in content:
        print(f"  ⚠️  {template_name} already extends base template, skipping...")
        return False
    
    # Define the new template structure based on template type
    if 'nomination' in template_name.lower():
        if 'rejected' in template_name.lower():
            title = "❌ Nomination Rejected"
            subtitle = "CSC India Awards"
        elif 'acknowledgment' in template_name.lower():
            title = "📝 Nomination Received"
            subtitle = "CSC India Awards"
        else:
            title = "🏆 Nomination Update"
            subtitle = "CSC India Awards"
    elif 'payment' in template_name.lower():
        if 'rejected' in template_name.lower():
            title = "❌ Payment Rejected"
            subtitle = "CSC India Awards"
        elif 'reminder' in template_name.lower():
            title = "⏰ Payment Reminder"
            subtitle = "CSC India Awards"
        else:
            title = "💳 Payment Update"
            subtitle = "CSC India Awards"
    elif 'welcome' in template_name.lower():
        title = "👋 Welcome to CSC India"
        subtitle = "Awards Ceremony Platform"
    elif 'activation' in template_name.lower():
        title = "✅ Account Activated"
        subtitle = "CSC India Awards"
    elif 'password' in template_name.lower():
        title = "🔐 Password Update"
        subtitle = "CSC India Awards"
    elif 'support' in template_name.lower():
        title = "🆘 Support Ticket"
        subtitle = "CSC India Awards"
    elif 'judge' in template_name.lower():
        title = "👨‍⚖️ Judge Assignment"
        subtitle = "CSC India Awards"
    else:
        title = "📧 CSC India Awards"
        subtitle = "Official Communication"
    
    # Extract the main content (everything between <body> and </body>)
    body_match = re.search(r'<body[^>]*>(.*?)</body>', content, re.DOTALL)
    if not body_match:
        print(f"  ❌ {template_name}: Could not find body content")
        return False
    
    body_content = body_match.group(1)
    
    # Extract content from the body (remove header and footer if present)
    # Look for common content patterns
    content_match = re.search(r'<div[^>]*class="[^"]*content[^"]*"[^>]*>(.*?)</div>', body_content, re.DOTALL)
    if content_match:
        main_content = content_match.group(1)
    else:
        # If no content div found, try to extract from container
        container_match = re.search(r'<div[^>]*class="[^"]*container[^"]*"[^>]*>(.*?)</div>', body_content, re.DOTALL)
        if container_match:
            container_content = container_match.group(1)
            # Remove header and footer from container
            header_match = re.search(r'<div[^>]*class="[^"]*header[^"]*"[^>]*>.*?</div>', container_content, re.DOTALL)
            footer_match = re.search(r'<div[^>]*class="[^"]*footer[^"]*"[^>]*>.*?</div>', container_content, re.DOTALL)
            
            if header_match:
                container_content = container_content.replace(header_match.group(0), '')
            if footer_match:
                container_content = container_content.replace(footer_match.group(0), '')
            
            main_content = container_content.strip()
        else:
            # Fallback: use the entire body content
            main_content = body_content
    
    # Clean up the content
    main_content = re.sub(r'^\s*<div[^>]*class="[^"]*header[^"]*"[^>]*>.*?</div>', '', main_content, flags=re.DOTALL)
    main_content = re.sub(r'<div[^>]*class="[^"]*footer[^"]*"[^>]*>.*?</div>\s*$', '', main_content, flags=re.DOTALL)
    main_content = main_content.strip()
    
    # Create the new template
    new_template = f"""{{% extends 'authentication/email/base_email_template.html' %}}

{{% block email_title %}}{title}{{% endblock %}}

{{% block email_subtitle %}}{subtitle}{{% endblock %}}

{{% block content %}}
{main_content}
{{% endblock %}}"""
    
    # Write the new template
    with open(template_path, 'w', encoding='utf-8') as f:
        f.write(new_template)
    
    print(f"  ✅ {template_name} updated successfully")
    return True

def main():
    """Main function to update all email templates."""
    print("🔄 Updating Email Templates with CSC India Logo")
    print("=" * 50)
    
    # Email templates directory
    email_dir = "templates/authentication/email"
    
    # Templates to skip (already updated or special cases)
    skip_templates = [
        'base_email_template.html',
        'nomination_approved.html',
        'payment_approved.html',
        'nomination_approved.txt',
        'payment_approved.txt'
    ]
    
    # Get all HTML email templates
    html_templates = []
    for file in os.listdir(email_dir):
        if file.endswith('.html') and file not in skip_templates:
            html_templates.append(file)
    
    print(f"Found {len(html_templates)} HTML templates to update:")
    
    success_count = 0
    total_count = len(html_templates)
    
    for template in html_templates:
        template_path = os.path.join(email_dir, template)
        print(f"\n📧 Processing: {template}")
        
        try:
            if update_email_template(template_path, template):
                success_count += 1
        except Exception as e:
            print(f"  ❌ Error updating {template}: {str(e)}")
    
    print(f"\n" + "=" * 50)
    print(f"✅ Update Complete!")
    print(f"📊 Successfully updated: {success_count}/{total_count} templates")
    
    if success_count < total_count:
        print(f"⚠️  {total_count - success_count} templates could not be updated automatically")
        print("   Please review and update them manually if needed.")

if __name__ == "__main__":
    main() 