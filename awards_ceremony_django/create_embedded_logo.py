#!/usr/bin/env python
"""
Script to convert the CSC logo to base64 for embedding in email templates
"""

import base64
import os

def convert_logo_to_base64():
    """Convert the CSC logo to base64 string"""
    logo_path = 'static/images/csclogo.png'
    
    if not os.path.exists(logo_path):
        print(f"❌ Logo file not found: {logo_path}")
        return None
    
    try:
        with open(logo_path, 'rb') as logo_file:
            logo_data = logo_file.read()
            logo_base64 = base64.b64encode(logo_data).decode('utf-8')
            
        print(f"✅ Logo converted to base64 successfully!")
        print(f"📏 Base64 length: {len(logo_base64)} characters")
        
        # Create the data URL
        data_url = f"data:image/png;base64,{logo_base64}"
        
        print(f"\n📋 Data URL (first 100 chars): {data_url[:100]}...")
        
        return data_url
        
    except Exception as e:
        print(f"❌ Error converting logo: {str(e)}")
        return None

def create_logo_css():
    """Create CSS for the embedded logo"""
    data_url = convert_logo_to_base64()
    
    if not data_url:
        return None
    
    css = f"""
        .logo {{
            background-image: url('{data_url}');
            background-size: contain;
            background-repeat: no-repeat;
            background-position: center;
            width: 150px;
            height: 60px;
            display: inline-block;
            margin-bottom: 20px;
        }}
    """
    
    return css

def create_logo_html():
    """Create HTML for the embedded logo"""
    data_url = convert_logo_to_base64()
    
    if not data_url:
        return None
    
    html = f'<img src="{data_url}" alt="CSC India Logo" class="logo" style="max-width: 150px; height: auto; margin-bottom: 20px;">'
    
    return html

def main():
    """Main function"""
    print("🖼️  Converting CSC Logo to Base64 for Email Embedding")
    print("=" * 60)
    
    # Convert to base64
    data_url = convert_logo_to_base64()
    
    if data_url:
        print("\n📋 Generated Data URL:")
        print(f"{data_url}")
        
        print("\n📋 Generated HTML:")
        html = create_logo_html()
        print(html)
        
        print("\n📋 Generated CSS:")
        css = create_logo_css()
        print(css)
        
        # Save to file for easy copying
        with open('logo_base64.txt', 'w') as f:
            f.write(f"Data URL:\n{data_url}\n\n")
            f.write(f"HTML:\n{html}\n\n")
            f.write(f"CSS:\n{css}\n")
        
        print(f"\n✅ Logo data saved to 'logo_base64.txt'")
        print("📝 You can now copy and paste this into your email templates")
        
    else:
        print("❌ Failed to convert logo")

if __name__ == "__main__":
    main() 