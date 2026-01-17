#!/usr/bin/env python3
"""
Gmail Setup Instructions Helper
"""

def print_setup_instructions():
    print("=" * 60)
    print("GMAIL SMTP SETUP INSTRUCTIONS")
    print("=" * 60)
    print("\nFollow these steps to configure Gmail for password reset:")
    
    print("\n1. ENABLE 2-STEP VERIFICATION:")
    print("   - Go to https://myaccount.google.com/security")
    print("   - Under 'Signing in to Google', click '2-Step Verification'")
    print("   - Follow the steps to enable 2-Step Verification")
    
    print("\n2. GENERATE APP PASSWORD:")
    print("   - Go to https://myaccount.google.com/apppasswords")
    print("   - Sign in if prompted")
    print("   - Select 'Mail' from the app dropdown")
    print("   - Select 'Other (Custom name)' and enter 'Hotel Management'")
    print("   - Click 'Generate'")
    print("   - Copy the 16-character password (ignore spaces)")
    
    print("\n3. CONFIGURE THE APPLICATION:")
    print("   - Launch the Hotel Management System")
    print("   - Click 'Configure Email Settings' on the login screen")
    print("   - Enter your Gmail address (e.g., your_email@gmail.com)")
    print("   - Paste the 16-character App Password")
    print("   - Click 'Test Email Configuration'")
    print("   - If successful, click 'Save Configuration'")
    
    print("\n4. TROUBLESHOOTING:")
    print("   - Ensure 2-Step Verification is enabled")
    print("   - Use the exact 16-character App Password (not your regular password)")
    print("   - Check if 'Less secure app access' is disabled (it should be)")
    print("   - Make sure IMAP is enabled in Gmail settings")
    
    print("\n5. SECURITY NOTES:")
    print("   - The App Password is stored in email_config.json")
    print("   - Keep this file secure and do not share it")
    print("   - You can revoke App Passwords anytime from Google Account")
    
    print("\n" + "=" * 60)
    print("Need help? Contact system administrator.")
    print("=" * 60)

if __name__ == "__main__":
    print_setup_instructions()