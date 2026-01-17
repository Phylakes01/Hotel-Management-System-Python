import customtkinter as ctk
from tkinter import messagebox
import database
import traceback
import smtplib
import random
import string
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import threading
import time
import os
import json

class AuthApp(ctk.CTkFrame):
    def __init__(self, parent, on_login_success):
        super().__init__(parent)
        self.parent = parent
        self.on_login_success = on_login_success
        
        # Configure parent window to be maximized and non-resizable
        self.configure_parent_window()
        
        # Password reset OTP storage (in production, use a database)
        self.reset_otps = {}  # Format: {email: {'otp': '123456', 'expiry': timestamp}}
        
        # Load email configuration
        self.email_config = self.load_email_config()
        
        # Email configuration (Gmail)
        self.smtp_server = "smtp.gmail.com"
        self.smtp_port = 587
        self.email_sender = self.email_config.get('email', '')
        self.email_password = self.email_config.get('password', '')
        self.email_enabled = self.email_config.get('enabled', False)
        
        self.pack(fill="both", expand=True)
        
        # Start with Login Screen
        self.show_login_frame()

    def configure_parent_window(self):
        """Configure the parent window to be maximized and non-resizable"""
        # Get the root window
        root = self.parent.winfo_toplevel()
        
        # Make window maximized (shows title bar with close/minimize buttons)
        root.state('zoomed')
        
        # Disable window resizing
        root.resizable(False, False)
        
        # Optional: Set minimum size to current size to prevent any resizing
        root.update_idletasks()  # Update window info
        root.minsize(root.winfo_width(), root.winfo_height())
        
        # Optional: Remove maximize button but keep minimize and close
        # (This varies by OS, the resizable(False, False) usually handles it)
        try:
            # For Windows, you can try to disable maximize button specifically
            root.attributes('-toolwindow', 0)  # 0 = normal window, 1 = tool window
        except:
            pass

    def load_email_config(self):
        """Load email configuration from config file"""
        config_file = "email_config.json"
        default_config = {
            "email": "",
            "password": "",
            "enabled": False
        }
        
        if os.path.exists(config_file):
            try:
                with open(config_file, 'r') as f:
                    config = json.load(f)
                    # Validate config
                    if all(key in config for key in ['email', 'password', 'enabled']):
                        return config
            except Exception as e:
                print(f"Error loading email config: {e}")
        
        # Create default config file if it doesn't exist
        try:
            with open(config_file, 'w') as f:
                json.dump(default_config, f, indent=4)
        except Exception as e:
            print(f"Error creating config file: {e}")
        
        return default_config

    def save_email_config(self):
        """Save email configuration to config file"""
        config_file = "email_config.json"
        try:
            with open(config_file, 'w') as f:
                json.dump(self.email_config, f, indent=4)
            return True
        except Exception as e:
            print(f"Error saving email config: {e}")
            return False

    def clear_frame(self):
        for widget in self.winfo_children():
            widget.destroy()

    # ================= LOGIN SCREEN =================
    def show_login_frame(self):
        self.clear_frame()
        
        # CHANGED: Increased height from 600 to 650 to match register form
        frame = ctk.CTkFrame(self, width=400, height=650)
        frame.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(frame, text="Login", font=("Roboto", 24, "bold")).pack(pady=(40, 20))

        # Modified: Accept both username or email
        self.user_entry = ctk.CTkEntry(frame, placeholder_text="Username or Email", width=250)
        self.user_entry.pack(pady=10)

        self.pass_entry = ctk.CTkEntry(frame, placeholder_text="Password", show="*", width=250)
        self.pass_entry.pack(pady=10)

        # Show Password Checkbox
        self.check_var_login = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(frame, text="Show Password", variable=self.check_var_login, 
                        command=self.toggle_password_login, width=20).pack(pady=5)

        ctk.CTkButton(frame, text="Login", width=250, command=self.login_action).pack(pady=20)

        # Forgot Password Link
        forgot_btn = ctk.CTkLabel(frame, text="Forgot Password?", text_color=("#FF6B6B", "#FF4757"), cursor="hand2")
        forgot_btn.pack(pady=5)
        forgot_btn.bind("<Button-1>", lambda e: self.show_forgot_password_frame())

        # Email Configuration Button (only visible if not configured)
        if not self.email_enabled:
            email_config_btn = ctk.CTkButton(frame, text="Configure Email Settings", width=250, 
                                           fg_color="#6C757D", hover_color="#5A6268",
                                           command=self.show_email_config_frame)
            email_config_btn.pack(pady=10)

        # Register Link
        reg_btn = ctk.CTkLabel(frame, text="Register Account", text_color=("#3B8ED0", "#1F6AA5"), cursor="hand2")
        reg_btn.pack(pady=10)
        reg_btn.bind("<Button-1>", lambda e: self.show_register_frame())

    def toggle_password_login(self):
        if self.check_var_login.get():
            self.pass_entry.configure(show="")
        else:
            self.pass_entry.configure(show="*")

    def login_action(self):
        user_input = self.user_entry.get().strip()
        pwd = self.pass_entry.get()
        
        if not user_input or not pwd:
            messagebox.showwarning("Error", "Please enter username/email and password")
            return
        
        # Try login with username or email
        user_data = database.login_user_with_username_or_email(user_input, pwd)
        
        if user_data:
            # Extract all user information from the dictionary
            role = user_data['role']
            user_id = user_data['id']
            username = user_data['username']
            
            # Pass user_id, role, and username to main.py for the Session Manager
            self.on_login_success(user_id, role, username)
        else:
            messagebox.showerror("Error", "Invalid Credentials")

    # ================= EMAIL CONFIGURATION SCREEN =================
    def show_email_config_frame(self):
        self.clear_frame()

        # Keep email config at original size (450x500) since it has more content
        frame = ctk.CTkFrame(self, width=450, height=500)
        frame.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(frame, text="Email Configuration", font=("Roboto", 24, "bold")).pack(pady=(30, 20))

        ctk.CTkLabel(frame, text="Gmail SMTP Settings", font=("Roboto", 16, "bold")).pack(anchor="w", padx=40, pady=(0, 10))

        # Info text
        info_text = """For Gmail, you need to use an App Password:
1. Enable 2-Step Verification in your Google Account
2. Generate an App Password for 'Mail'
3. Use that 16-character password below
"""
        ctk.CTkLabel(frame, text=info_text, font=("Roboto", 11), justify="left", 
                     wraplength=350).pack(pady=(0, 20))

        # Email Entry
        ctk.CTkLabel(frame, text="Gmail Address:", anchor="w", font=("Roboto", 12)).pack(padx=40, pady=(5, 0), anchor="w")
        self.config_email_entry = ctk.CTkEntry(frame, placeholder_text="your_email@gmail.com", width=250)
        self.config_email_entry.insert(0, self.email_sender)
        self.config_email_entry.pack(pady=5)

        # App Password Entry
        ctk.CTkLabel(frame, text="App Password:", anchor="w", font=("Roboto", 12)).pack(padx=40, pady=(10, 0), anchor="w")
        self.config_password_entry = ctk.CTkEntry(frame, placeholder_text="16-character app password", show="*", width=250)
        self.config_password_entry.insert(0, self.email_password)
        self.config_password_entry.pack(pady=5)

        # Show Password Checkbox
        self.config_show_password_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(frame, text="Show Password", variable=self.config_show_password_var,
                        command=self.toggle_config_password).pack(pady=5)

        # Test Email Button
        ctk.CTkButton(frame, text="Test Email Configuration", width=250,
                     fg_color="#FFD166", hover_color="#E5BC5C",
                     command=self.test_email_config).pack(pady=20)

        # Save Button
        ctk.CTkButton(frame, text="Save Configuration", width=250,
                     fg_color="#06D6A0", hover_color="#05C48F",
                     command=self.save_email_config_action).pack(pady=10)

        # Status Label
        self.config_status_label = ctk.CTkLabel(frame, text="", font=("Roboto", 11))
        self.config_status_label.pack(pady=10)

        # Back Link
        back_btn = ctk.CTkLabel(frame, text="Back to Login", text_color=("#3B8ED0", "#1F6AA5"), cursor="hand2")
        back_btn.pack(pady=10)
        back_btn.bind("<Button-1>", lambda e: self.show_login_frame())

    def toggle_config_password(self):
        show_password = self.config_show_password_var.get()
        self.config_password_entry.configure(show="" if show_password else "*")

    def test_email_config(self):
        """Test the email configuration by sending a test email"""
        email = self.config_email_entry.get().strip()
        password = self.config_password_entry.get().strip()

        if not email or not password:
            self.config_status_label.configure(text="Please enter both email and password", 
                                              text_color="red")
            return

        # Update status
        self.config_status_label.configure(text="Testing email configuration...", 
                                          text_color="orange")

        # Test in background thread
        threading.Thread(target=self._test_email_connection, 
                        args=(email, password), daemon=True).start()

    def _test_email_connection(self, email, password):
        """Test email connection in background thread"""
        try:
            # Create test message
            msg = MIMEMultipart()
            msg['From'] = email
            msg['To'] = email  # Send test to yourself
            msg['Subject'] = "Hotel Management System - Test Email"
            
            body = """
            <html>
                <body>
                    <h2>Test Email Successful!</h2>
                    <p>This is a test email from your Hotel Management System.</p>
                    <p>If you received this email, your SMTP configuration is working correctly.</p>
                    <hr>
                    <p style="color: gray; font-size: 12px;">
                        Sent at: {timestamp}
                    </p>
                </body>
            </html>
            """.format(timestamp=time.strftime("%Y-%m-%d %H:%M:%S"))
            
            msg.attach(MIMEText(body, 'html'))
            
            # Connect to SMTP server
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(email, password)
                server.send_message(msg)
            
            # Update UI in main thread
            self.after(0, lambda: self.config_status_label.configure(
                text="✓ Test email sent successfully! Check your inbox.",
                text_color="green"
            ))
            
        except smtplib.SMTPAuthenticationError:
            self.after(0, lambda: self.config_status_label.configure(
                text="✗ Authentication failed. Check your email and app password.",
                text_color="red"
            ))
        except smtplib.SMTPException as e:
            self.after(0, lambda: self.config_status_label.configure(
                text=f"✗ SMTP Error: {str(e)}",
                text_color="red"
            ))
        except Exception as e:
            self.after(0, lambda: self.config_status_label.configure(
                text=f"✗ Error: {str(e)}",
                text_color="red"
            ))

    def save_email_config_action(self):
        """Save email configuration"""
        email = self.config_email_entry.get().strip()
        password = self.config_password_entry.get().strip()

        if not email or not password:
            self.config_status_label.configure(text="Please enter both email and password", 
                                              text_color="red")
            return

        # Update configuration
        self.email_config = {
            'email': email,
            'password': password,
            'enabled': True
        }
        
        self.email_sender = email
        self.email_password = password
        self.email_enabled = True

        # Save to file
        if self.save_email_config():
            self.config_status_label.configure(text="✓ Configuration saved successfully!", 
                                              text_color="green")
            
            # Return to login after a delay
            self.after(2000, self.show_login_frame)
        else:
            self.config_status_label.configure(text="✗ Failed to save configuration", 
                                              text_color="red")

    # ================= FORGOT PASSWORD SCREEN =================
    def show_forgot_password_frame(self):
        self.clear_frame()

        # CHANGED: Increased height from 500 to 650 to match register form
        frame = ctk.CTkFrame(self, width=400, height=650)
        frame.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(frame, text="Reset Password", font=("Roboto", 24, "bold")).pack(pady=(40, 20))

        # Check if email is configured
        if not self.email_enabled:
            ctk.CTkLabel(frame, text="Email service is not configured.", 
                        font=("Roboto", 12), text_color="red").pack(pady=10)
            ctk.CTkLabel(frame, text="Please configure email settings first.", 
                        font=("Roboto", 11), wraplength=300).pack(pady=10)
            
            ctk.CTkButton(frame, text="Configure Email", width=250,
                         command=self.show_email_config_frame).pack(pady=20)
            
            # Back Link
            back_btn = ctk.CTkLabel(frame, text="Back to Login", text_color=("#3B8ED0", "#1F6AA5"), cursor="hand2")
            back_btn.pack(pady=10)
            back_btn.bind("<Button-1>", lambda e: self.show_login_frame())
            return

        ctk.CTkLabel(frame, text="Enter your email address to receive a reset OTP:", 
                     font=("Roboto", 12), wraplength=300).pack(pady=(0, 20))

        self.reset_email_entry = ctk.CTkEntry(frame, placeholder_text="Email Address", width=250)
        self.reset_email_entry.pack(pady=10)

        # OTP Entry (initially hidden)
        self.otp_label = ctk.CTkLabel(frame, text="Enter OTP sent to your email:", font=("Roboto", 12))
        self.otp_entry = ctk.CTkEntry(frame, placeholder_text="6-digit OTP", width=250)
        
        # New Password Fields (initially hidden)
        self.new_pass_label = ctk.CTkLabel(frame, text="Enter new password:", font=("Roboto", 12))
        self.new_pass_entry = ctk.CTkEntry(frame, placeholder_text="New Password", show="*", width=250)
        self.confirm_new_pass_entry = ctk.CTkEntry(frame, placeholder_text="Confirm New Password", show="*", width=250)

        # Show Password Checkbox for new password
        self.show_new_password_var = ctk.BooleanVar(value=False)
        self.show_new_password_check = ctk.CTkCheckBox(frame, text="Show New Password", 
                                                      variable=self.show_new_password_var,
                                                      command=self.toggle_new_password_visibility)

        # Status Label
        self.reset_status_label = ctk.CTkLabel(frame, text="", text_color="green")

        ctk.CTkButton(frame, text="Send OTP", width=250, fg_color="#4ECDC4", hover_color="#45B7B0",
                      command=self.send_otp_action).pack(pady=20)

        # Verify OTP Button (initially hidden)
        self.verify_btn = ctk.CTkButton(frame, text="Verify OTP", width=250, fg_color="#FFD166", 
                                       hover_color="#E5BC5C", command=self.verify_otp_action)

        # Reset Password Button (initially hidden)
        self.reset_btn = ctk.CTkButton(frame, text="Reset Password", width=250, fg_color="#06D6A0",
                                      hover_color="#05C48F", command=self.reset_password_action)

        # Back Link
        back_btn = ctk.CTkLabel(frame, text="Back to Login", text_color=("#3B8ED0", "#1F6AA5"), cursor="hand2")
        back_btn.pack(pady=10)
        back_btn.bind("<Button-1>", lambda e: self.show_login_frame())

    def send_otp_action(self):
        email = self.reset_email_entry.get().strip()
        
        if not email:
            messagebox.showwarning("Error", "Please enter your email address")
            return
        
        # Check if email exists in database
        if not database.email_exists(email):
            messagebox.showerror("Error", "Email not found in our system")
            return
        
        # Generate 6-digit OTP
        otp = ''.join(random.choices(string.digits, k=6))
        expiry_time = time.time() + 300  # OTP valid for 5 minutes
        
        # Store OTP
        self.reset_otps[email] = {
            'otp': otp,
            'expiry': expiry_time
        }
        
        # Send OTP in background thread
        threading.Thread(target=self.send_otp_email, args=(email, otp), daemon=True).start()
        
        # Show OTP entry fields
        self.otp_label.pack(pady=(10, 5))
        self.otp_entry.pack(pady=5)
        self.verify_btn.pack(pady=10)
        
        self.reset_status_label.configure(text=f"OTP sent to {email}", text_color="green")
        self.reset_status_label.pack(pady=5)

    def send_otp_email(self, recipient_email, otp):
        """Send OTP email using Gmail SMTP"""
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.email_sender
            msg['To'] = recipient_email
            msg['Subject'] = "Password Reset OTP - Hotel Management System"
            
            # Get username from database for personalization
            conn = database.get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT username FROM users WHERE email = %s", (recipient_email,))
            user_data = cursor.fetchone()
            username = user_data['username'] if user_data else "User"
            conn.close()
            
            body = f"""
            <html>
                <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                    <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 10px;">
                        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 20px; border-radius: 10px 10px 0 0; color: white; text-align: center;">
                            <h1 style="margin: 0; font-size: 24px;">Hotel Management System</h1>
                            <p style="margin: 5px 0 0 0; font-size: 16px;">Password Reset Request</p>
                        </div>
                        
                        <div style="padding: 30px;">
                            <h2 style="color: #667eea; margin-top: 0;">Hello {username},</h2>
                            <p>You have requested to reset your password for the Hotel Management System.</p>
                            
                            <div style="background: #f8f9fa; padding: 20px; border-radius: 5px; text-align: center; margin: 30px 0;">
                                <p style="margin: 0 0 10px 0; font-size: 14px; color: #666;">Your OTP code is:</p>
                                <div style="font-size: 32px; font-weight: bold; color: #667eea; letter-spacing: 5px; margin: 10px 0;">
                                    {otp}
                                </div>
                                <p style="margin: 10px 0 0 0; font-size: 14px; color: #666;">Valid for 5 minutes</p>
                            </div>
                            
                            <p style="color: #666; font-size: 14px;">
                                <strong>Important:</strong>
                                <ul style="color: #666; font-size: 14px;">
                                    <li>Do not share this OTP with anyone</li>
                                    <li>This OTP will expire in 5 minutes</li>
                                    <li>If you didn't request this, please ignore this email</li>
                                </ul>
                            </p>
                            
                            <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; color: #888; font-size: 12px;">
                                <p style="margin: 0;">This is an automated message, please do not reply to this email.</p>
                                <p style="margin: 5px 0 0 0;">© {time.strftime('%Y')} Hotel Management System. All rights reserved.</p>
                            </div>
                        </div>
                    </div>
                </body>
            </html>
            """
            
            msg.attach(MIMEText(body, 'html'))
            
            # Connect to SMTP server and send
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.email_sender, self.email_password)
                server.send_message(msg)
                
            print(f"OTP sent to {recipient_email}")
            
        except smtplib.SMTPAuthenticationError:
            self.after(0, lambda: self.reset_status_label.configure(
                text="Failed to send email: Authentication error. Please reconfigure email settings.",
                text_color="red"
            ))
        except smtplib.SMTPException as e:
            self.after(0, lambda: self.reset_status_label.configure(
                text=f"Failed to send email: {str(e)}",
                text_color="red"
            ))
        except Exception as e:
            print(f"Error sending email: {e}")
            self.after(0, lambda: self.reset_status_label.configure(
                text="Failed to send email. Please try again.",
                text_color="red"
            ))

    def toggle_new_password_visibility(self):
        """Toggle visibility of new password fields"""
        show_password = self.show_new_password_var.get()
        self.new_pass_entry.configure(show="" if show_password else "*")
        self.confirm_new_pass_entry.configure(show="" if show_password else "*")

    def verify_otp_action(self):
        email = self.reset_email_entry.get().strip()
        entered_otp = self.otp_entry.get().strip()
        
        if not entered_otp or len(entered_otp) != 6:
            messagebox.showwarning("Error", "Please enter a valid 6-digit OTP")
            return
        
        if email not in self.reset_otps:
            messagebox.showerror("Error", "No OTP requested for this email")
            return
        
        otp_data = self.reset_otps[email]
        
        # Check if OTP expired
        if time.time() > otp_data['expiry']:
            messagebox.showerror("Error", "OTP has expired. Please request a new one.")
            return
        
        # Verify OTP
        if entered_otp == otp_data['otp']:
            # Show new password fields
            self.new_pass_label.pack(pady=(10, 5))
            self.new_pass_entry.pack(pady=5)
            self.confirm_new_pass_entry.pack(pady=5)
            self.show_new_password_check.pack(pady=5)
            self.reset_btn.pack(pady=10)
            
            self.reset_status_label.configure(text="✓ OTP verified! Enter new password.", text_color="green")
        else:
            messagebox.showerror("Error", "Invalid OTP")

    def reset_password_action(self):
        email = self.reset_email_entry.get().strip()
        new_password = self.new_pass_entry.get().strip()
        confirm_password = self.confirm_new_pass_entry.get().strip()
        
        if not new_password or not confirm_password:
            messagebox.showwarning("Error", "Please enter and confirm new password")
            return
        
        if len(new_password) < 6:
            messagebox.showwarning("Error", "Password must be at least 6 characters")
            return
        
        if new_password != confirm_password:
            messagebox.showwarning("Error", "Passwords do not match")
            return
        
        # Update password in database
        if database.update_password_by_email(email, new_password):
            # Send confirmation email
            threading.Thread(target=self.send_password_reset_confirmation, 
                           args=(email,), daemon=True).start()
            
            messagebox.showinfo("Success", "Password reset successfully!")
            self.show_login_frame()
        else:
            messagebox.showerror("Error", "Failed to reset password")

    def send_password_reset_confirmation(self, email):
        """Send confirmation email after password reset"""
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.email_sender
            msg['To'] = email
            msg['Subject'] = "Password Reset Successful - Hotel Management System"
            
            # Get username from database
            conn = database.get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT username FROM users WHERE email = %s", (email,))
            user_data = cursor.fetchone()
            username = user_data['username'] if user_data else "User"
            conn.close()
            
            current_time = time.strftime("%Y-%m-%d %H:%M:%S")
            ip_address = "N/A"  # In production, you might want to log the IP
            
            body = f"""
            <html>
                <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                    <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 10px;">
                        <div style="background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%); padding: 20px; border-radius: 10px 10px 0 0; color: white; text-align: center;">
                            <h1 style="margin: 0; font-size: 24px;">✓ Password Reset Successful</h1>
                            <p style="margin: 5px 0 0 0; font-size: 16px;">Hotel Management System</p>
                        </div>
                        
                        <div style="padding: 30px;">
                            <h2 style="color: #4CAF50; margin-top: 0;">Hello {username},</h2>
                            <p>Your password has been successfully reset for the Hotel Management System.</p>
                            
                            <div style="background: #f8f9fa; padding: 20px; border-radius: 5px; margin: 30px 0;">
                                <h3 style="color: #4CAF50; margin-top: 0;">Reset Details:</h3>
                                <table style="width: 100%; border-collapse: collapse;">
                                    <tr>
                                        <td style="padding: 8px 0; border-bottom: 1px solid #eee;"><strong>Time:</strong></td>
                                        <td style="padding: 8px 0; border-bottom: 1px solid #eee; text-align: right;">{current_time}</td>
                                    </tr>
                                    <tr>
                                        <td style="padding: 8px 0; border-bottom: 1px solid #eee;"><strong>Email:</strong></td>
                                        <td style="padding: 8px 0; border-bottom: 1px solid #eee; text-align: right;">{email}</td>
                                    </tr>
                                    <tr>
                                        <td style="padding: 8px 0;"><strong>Action:</strong></td>
                                        <td style="padding: 8px 0; text-align: right;">Password Reset</td>
                                    </tr>
                                </table>
                            </div>
                            
                            <div style="background: #e8f5e9; padding: 15px; border-radius: 5px; margin: 20px 0;">
                                <h4 style="color: #2e7d32; margin: 0 0 10px 0;">🔒 Security Tips:</h4>
                                <ul style="margin: 0; padding-left: 20px; color: #2e7d32;">
                                    <li>Use a strong, unique password</li>
                                    <li>Never share your password with anyone</li>
                                    <li>Log out when using public computers</li>
                                    <li>Contact support if you notice suspicious activity</li>
                                </ul>
                            </div>
                            
                            <p style="color: #666; font-size: 14px;">
                                If you did not perform this action, please contact system administrator immediately.
                            </p>
                            
                            <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; text-align: center;">
                                <a href="#" style="display: inline-block; padding: 10px 20px; background: #4CAF50; color: white; text-decoration: none; border-radius: 5px; font-weight: bold;">
                                    Login to Your Account
                                </a>
                            </div>
                            
                            <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; color: #888; font-size: 12px;">
                                <p style="margin: 0;">This is an automated security notification. Please do not reply to this email.</p>
                                <p style="margin: 5px 0 0 0;">© {time.strftime('%Y')} Hotel Management System. All rights reserved.</p>
                            </div>
                        </div>
                    </div>
                </body>
            </html>
            """
            
            msg.attach(MIMEText(body, 'html'))
            
            # Connect to SMTP server and send
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.email_sender, self.email_password)
                server.send_message(msg)
                
            print(f"Password reset confirmation sent to {email}")
            
        except Exception as e:
            print(f"Error sending confirmation email: {e}")

    # ================= REGISTER SCREEN =================
    def show_register_frame(self):
        self.clear_frame()

        # Register form already has the correct size (400x650)
        frame = ctk.CTkFrame(self, width=400, height=650)
        frame.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(frame, text="Create Account", font=("Roboto", 24, "bold")).pack(pady=(30, 20))

        # Basic Information
        ctk.CTkLabel(frame, text="Basic Information", font=("Roboto", 16, "bold")).pack(anchor="w", padx=40, pady=(0, 5))

        self.reg_user = ctk.CTkEntry(frame, placeholder_text="Username *", width=250)
        self.reg_user.pack(pady=5)

        self.reg_pass = ctk.CTkEntry(frame, placeholder_text="Password *", show="*", width=250)
        self.reg_pass.pack(pady=5)

        self.reg_confirm_pass = ctk.CTkEntry(frame, placeholder_text="Confirm Password *", show="*", width=250)
        self.reg_confirm_pass.pack(pady=5)

        # Show Password Checkbox
        self.check_var_reg = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(frame, text="Show Password", variable=self.check_var_reg, 
                        command=self.toggle_password_reg, width=20).pack(pady=2)

        # Role Selection
        self.reg_role = ctk.CTkComboBox(frame, values=["staff", "admin"], width=250, state="readonly")
        self.reg_role.set("staff")
        self.reg_role.pack(pady=10)
        
        # Admin Key (only shown if admin is selected)
        self.admin_key_label = ctk.CTkLabel(frame, text="Admin Key (Required for Admin)", font=("Roboto", 12))
        self.admin_key = ctk.CTkEntry(frame, placeholder_text="Enter admin key", width=250, show="*")
        
        # Bind role change to show/hide admin key
        self.reg_role.configure(command=self.toggle_admin_key_field)
        
        # Optional Personal Information Section
        ctk.CTkLabel(frame, text="Personal Information (Optional)", font=("Roboto", 16, "bold")).pack(anchor="w", padx=40, pady=(10, 5))
        
        self.reg_fullname = ctk.CTkEntry(frame, placeholder_text="Full Name", width=250)
        self.reg_fullname.pack(pady=5)
        
        # Email is now required for password reset
        self.reg_email = ctk.CTkEntry(frame, placeholder_text="Email Address *", width=250)
        self.reg_email.pack(pady=5)
        
        self.reg_phone = ctk.CTkEntry(frame, placeholder_text="Phone Number", width=250)
        self.reg_phone.pack(pady=5)

        ctk.CTkButton(frame, text="Register", width=250, fg_color="green", hover_color="darkgreen", 
                      command=self.register_action).pack(pady=20)

        # Back Link
        back_btn = ctk.CTkLabel(frame, text="Back to Login", text_color=("#3B8ED0", "#1F6AA5"), cursor="hand2")
        back_btn.pack(pady=10)
        back_btn.bind("<Button-1>", lambda e: self.show_login_frame())
        
        # Initialize admin key visibility
        self.toggle_admin_key_field()

    def toggle_password_reg(self):
        show_password = self.check_var_reg.get()
        show_char = "" if show_password else "*"
        
        self.reg_pass.configure(show=show_char)
        self.reg_confirm_pass.configure(show=show_char)
        if hasattr(self, 'admin_key'):
            self.admin_key.configure(show=show_char)

    def toggle_admin_key_field(self, choice=None):
        """Show admin key field only when admin role is selected"""
        if self.reg_role.get() == "admin":
            self.admin_key_label.pack(pady=(10, 0))
            self.admin_key.pack(pady=5)
        else:
            self.admin_key_label.pack_forget()
            self.admin_key.pack_forget()

    def register_action(self):
        try:
            u = self.reg_user.get().strip()
            p = self.reg_pass.get().strip()
            confirm_p = self.reg_confirm_pass.get().strip()
            r = self.reg_role.get()
            email = self.reg_email.get().strip()  # Email is now required
            
            print(f"DEBUG: Registration attempt - Username: '{u}', Email: '{email}', Role: '{r}'")  # Debug
            
            # Optional fields
            full_name = self.reg_fullname.get().strip()
            phone = self.reg_phone.get().strip()
            
            # Validation
            if not u or not p or not confirm_p or not email:
                messagebox.showwarning("Error", "All required fields must be filled")
                print("DEBUG: Validation failed - empty fields")
                return
                
            if len(p) < 6:
                messagebox.showwarning("Error", "Password must be at least 6 characters")
                print(f"DEBUG: Password too short - {len(p)} chars")
                return
                
            if p != confirm_p:
                messagebox.showwarning("Error", "Passwords do not match")
                print("DEBUG: Passwords don't match")
                return

            if r == "admin":
                admin_key = self.admin_key.get().strip() if hasattr(self, 'admin_key') else ""
                if not admin_key:
                    messagebox.showerror("Error", "Admin key is required for admin registration")
                    print("DEBUG: Admin key missing")
                    return
                if admin_key != "SECRET123":  # Change this to your actual admin key
                    messagebox.showerror("Error", "Invalid Admin Key")
                    print(f"DEBUG: Invalid admin key entered: '{admin_key}'")
                    return

            # Register the user with email
            print(f"DEBUG: Calling database.register_user('{u}', '{p}', '{r}', '{email}')")
            success, msg = database.register_user(u, p, r, email)
            print(f"DEBUG: register_user returned - Success: {success}, Message: '{msg}'")
            
            if success:
                print("DEBUG: Registration successful!")
                # After successful registration, get the user ID
                user_data = database.login_user(u, p)
                if user_data:
                    user_id = user_data['id']
                    print(f"DEBUG: User ID obtained: {user_id}")
                    # Update additional user information if provided
                    if full_name or phone:
                        print(f"DEBUG: Updating user info - Name: '{full_name}', Phone: '{phone}'")
                        result = database.update_user_info(user_id, full_name, email, phone, "")
                        print(f"DEBUG: update_user_info returned: {result}")
                
                # Send welcome email if email is configured
                if self.email_enabled:
                    threading.Thread(target=self.send_welcome_email, 
                                   args=(email, u, full_name or u), daemon=True).start()
                
                messagebox.showinfo("Success", "Account created successfully! Please login.")
                self.show_login_frame()
            else:
                print(f"DEBUG: Registration failed with message: {msg}")
                messagebox.showerror("Error", msg)
                
        except Exception as e:
            print(f"DEBUG: Exception during registration: {e}")
            print(traceback.format_exc())
            messagebox.showerror("Error", f"An unexpected error occurred: {str(e)}")

    def send_welcome_email(self, email, username, display_name):
        """Send welcome email to new users"""
        try:
            msg = MIMEMultipart()
            msg['From'] = self.email_sender
            msg['To'] = email
            msg['Subject'] = "Welcome to Hotel Management System!"
            
            body = f"""
            <html>
                <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                    <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 10px;">
                        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 20px; border-radius: 10px 10px 0 0; color: white; text-align: center;">
                            <h1 style="margin: 0; font-size: 24px;">Welcome to Hotel Management System!</h1>
                            <p style="margin: 5px 0 0 0; font-size: 16px;">Your account has been created successfully</p>
                        </div>
                        
                        <div style="padding: 30px;">
                            <h2 style="color: #667eea; margin-top: 0;">Hello {display_name},</h2>
                            <p>Welcome to the Hotel Management System! Your account has been successfully created.</p>
                            
                            <div style="background: #f8f9fa; padding: 20px; border-radius: 5px; margin: 30px 0;">
                                <h3 style="color: #667eea; margin-top: 0;">Your Account Details:</h3>
                                <table style="width: 100%; border-collapse: collapse;">
                                    <tr>
                                        <td style="padding: 8px 0; border-bottom: 1px solid #eee;"><strong>Username:</strong></td>
                                        <td style="padding: 8px 0; border-bottom: 1px solid #eee; text-align: right;">{username}</td>
                                    </tr>
                                    <tr>
                                        <td style="padding: 8px 0; border-bottom: 1px solid #eee;"><strong>Email:</strong></td>
                                        <td style="padding: 8px 0; border-bottom: 1px solid #eee; text-align: right;">{email}</td>
                                    </tr>
                                    <tr>
                                        <td style="padding: 8px 0;"><strong>Account Created:</strong></td>
                                        <td style="padding: 8px 0; text-align: right;">{time.strftime('%Y-%m-%d %H:%M:%S')}</td>
                                    </tr>
                                </table>
                            </div>
                            
                            <div style="background: #e8f4fd; padding: 15px; border-radius: 5px; margin: 20px 0;">
                                <h4 style="color: #2c80b9; margin: 0 0 10px 0;">🚀 Getting Started:</h4>
                                <ul style="margin: 0; padding-left: 20px; color: #2c80b9;">
                                    <li>Login with your username and password</li>
                                    <li>Complete your profile information</li>
                                    <li>Explore the system features</li>
                                    <li>Contact support if you need assistance</li>
                                </ul>
                            </div>
                            
                            <p style="color: #666; font-size: 14px;">
                                <strong>Security Note:</strong> Keep your login credentials secure and never share them with anyone.
                            </p>
                            
                            <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; text-align: center;">
                                <p style="margin: 0 0 10px 0; color: #666;">Ready to get started?</p>
                                <a href="#" style="display: inline-block; padding: 10px 20px; background: #667eea; color: white; text-decoration: none; border-radius: 5px; font-weight: bold;">
                                    Login to Your Account
                                </a>
                            </div>
                            
                            <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; color: #888; font-size: 12px;">
                                <p style="margin: 0;">This is an automated welcome email. Please do not reply to this email.</p>
                                <p style="margin: 5px 0 0 0;">© {time.strftime('%Y')} Hotel Management System. All rights reserved.</p>
                            </div>
                        </div>
                    </div>
                </body>
            </html>
            """
            
            msg.attach(MIMEText(body, 'html'))
            
            # Connect to SMTP server and send
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.email_sender, self.email_password)
                server.send_message(msg)
                
            print(f"Welcome email sent to {email}")
            
        except Exception as e:
            print(f"Error sending welcome email: {e}")