#!/usr/bin/env python3
"""
Simple Gmail SMTP test
"""
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def test_gmail_smtp():
    # Email configuration
    sender_email = "awards@cscindia.org.in"
    sender_password = "gqei hjjo rxrr ioud"
    receiver_email = "test@example.com"  # Replace with your test email
    
    # Create message
    message = MIMEMultipart()
    message["From"] = sender_email
    message["To"] = receiver_email
    message["Subject"] = "Test Email from Awards Ceremony"
    
    # Add body to email
    body = "This is a test email to verify Gmail SMTP is working."
    message.attach(MIMEText(body, "plain"))
    
    try:
        # Create SMTP session
        print("Connecting to Gmail SMTP...")
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        
        # Login to the server
        print("Logging in...")
        server.login(sender_email, sender_password)
        
        # Send email
        print("Sending email...")
        text = message.as_string()
        server.sendmail(sender_email, receiver_email, text)
        
        print("✅ Email sent successfully!")
        server.quit()
        return True
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False

if __name__ == "__main__":
    test_gmail_smtp() 