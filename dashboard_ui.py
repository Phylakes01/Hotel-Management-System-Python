import customtkinter as ctk
import database
from tkinter import messagebox, filedialog, Toplevel, Text, END, Scrollbar
from datetime import datetime, date, timedelta
import tkinter as tk
from tkinter import ttk
from tkcalendar import DateEntry
import csv
import os
import re
import pytz
import json
from decimal import Decimal

class HotelDashboard(ctk.CTkFrame):
    def __init__(self, parent, role, logout_callback, user_id, username):
        super().__init__(parent)
        self.role = role
        self.logout_callback = logout_callback
        self.user_id = user_id
        self.username = username
        
        # Manila timezone
        self.manila_tz = pytz.timezone('Asia/Manila')
        
        # Store reference to top-level window
        self.master = parent
        self.top_level = parent.winfo_toplevel()
        
        # Use maximized window instead of fullscreen to keep window controls
        self.top_level.state('zoomed')  # This works on Windows
        
        # For cross-platform compatibility, also set geometry to fill screen
        screen_width = self.top_level.winfo_screenwidth()
        screen_height = self.top_level.winfo_screenheight()
        self.top_level.geometry(f"{screen_width}x{screen_height}+0+0")
        
        # Set window title
        self.top_level.title("Hotel Management System")
        
        self.pack(fill="both", expand=True)
        
        self.editing_room_id = None # Tracks if we are editing a room
        self.editing_user_id = None # Tracks if we are editing a user
        
        # Initialize button references
        self.front_desk_btn = None
        self.history_btn = None
        self.settings_btn = None
        self.rooms_btn = None
        self.reports_btn = None
        self.users_btn = None  # New button for user management
        
        # Store default view from database
        self.default_view = "Front Desk"
        
        # Variables for date filtering
        self.start_date = None
        self.end_date = None
        self.filtered_history_data = None  # Store filtered history data
        
        # Get user info including full name
        self.user_info = database.get_user_info(self.user_id) or {}
        self.full_name = self.user_info.get('full_name', self.username)
        
        # Check for expired reservations on startup
        self.check_expired_reservations_on_startup()
        
        self.setup_ui()

    def check_expired_reservations_on_startup(self):
        """Check for expired reservations when the dashboard starts"""
        cancelled_count = database.check_and_cancel_expired_reservations()
        if cancelled_count > 0:
            print(f"Auto-cancelled {cancelled_count} expired reservation(s) on startup")

    def setup_ui(self):
        # --- Sidebar ---
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        
        ctk.CTkLabel(self.sidebar, text=f"{self.role.upper()} PANEL", font=("Roboto", 20, "bold")).pack(pady=20)
        
        # Display full name in sidebar
        ctk.CTkLabel(self.sidebar, text=f"User: {self.full_name}", font=("Roboto", 12)).pack(pady=5)

        # Create sidebar buttons
        self.create_sidebar_buttons()
        
        # Theme Combo Box (Light Mode, Dark Mode, System) - Non-editable
        ctk.CTkLabel(self.sidebar, text="Theme:", font=("Roboto", 12)).pack(pady=(50, 5))
        
        # Get current theme
        current_theme = ctk.get_appearance_mode()
        if current_theme == "System":
            current_theme = "System"
        
        self.theme_var = ctk.StringVar(value=current_theme)
        self.theme_combo = ctk.CTkComboBox(
            self.sidebar,
            values=["Light", "Dark", "System"],
            variable=self.theme_var,
            command=self.change_theme,
            width=150,
            state="readonly"  # Make it non-editable
        )
        self.theme_combo.pack(pady=(0, 10))
        
        # Logout Button with Validation
        ctk.CTkButton(self.sidebar, text="Logout", fg_color="red", hover_color="darkred",
                      command=self.confirm_logout).pack(side="bottom", pady=20)

        # --- Main Content Area ---
        self.main_area = ctk.CTkFrame(self)
        self.main_area.pack(side="right", fill="both", expand=True, padx=10, pady=10)
        
        # LOAD USER'S DEFAULT VIEW FROM DATABASE
        self.load_default_view()

    def load_default_view(self):
        """Load the user's default view from database"""
        user_info = database.get_user_info(self.user_id)
        if user_info and 'default_view' in user_info:
            self.default_view = user_info.get('default_view', 'Front Desk')
        
        # Show the appropriate view based on default
        if self.default_view == "Front Desk":
            self.show_booking()
        elif self.default_view == "History":
            self.show_history()
        elif self.default_view == "Reports":
            self.show_reports()
        elif self.default_view == "Rooms":
            self.show_rooms()
        elif self.default_view == "Users":
            self.show_users()
        else:
            self.show_booking()  # Default fallback

    def create_sidebar_buttons(self):
        """Create all sidebar buttons with proper styling"""
        # Common Features
        self.front_desk_btn = ctk.CTkButton(
            self.sidebar, 
            text="Front Desk", 
            command=self.show_booking,
            fg_color=["#3B8ED0", "#1F6AA5"],
            hover_color=["#36719D", "#144870"]
        )
        self.front_desk_btn.pack(pady=10, padx=20)

        # Admin Features
        if self.role == "admin":
            self.rooms_btn = ctk.CTkButton(
                self.sidebar, 
                text="Rooms", 
                command=self.show_rooms,
                fg_color=["#3B8ED0", "#1F6AA5"],
                hover_color=["#36719D", "#144870"]
            )
            self.rooms_btn.pack(pady=10, padx=20)
            
            self.reports_btn = ctk.CTkButton(
                self.sidebar, 
                text="Reports", 
                command=self.show_reports,
                fg_color=["#3B8ED0", "#1F6AA5"],
                hover_color=["#36719D", "#144870"]
            )
            self.reports_btn.pack(pady=10, padx=20)
            
            # NEW: Manage Users button for admin
            self.users_btn = ctk.CTkButton(
                self.sidebar, 
                text="Users",  # This is the text displayed on the button
                command=self.show_users,
                fg_color=["#3B8ED0", "#1F6AA5"],
                hover_color=["#36719D", "#144870"]
            )
            self.users_btn.pack(pady=10, padx=20)

        # History button for all users
        self.history_btn = ctk.CTkButton(
            self.sidebar, 
            text="History", 
            command=self.show_history,
            fg_color=["#3B8ED0", "#1F6AA5"],
            hover_color=["#36719D", "#144870"]
        )
        self.history_btn.pack(pady=10, padx=20)

        # Settings Button (Available for all users)
        self.settings_btn = ctk.CTkButton(
            self.sidebar, 
            text="Settings", 
            command=self.show_settings,
            fg_color=["#3B8ED0", "#1F6AA5"],
            hover_color=["#36719D", "#144870"]
        )
        self.settings_btn.pack(pady=10, padx=20)

    def clear_main(self):
        """Helper to clear the right side content"""
        for w in self.main_area.winfo_children(): w.destroy()
    
    def change_theme(self, choice):
        """Change the application theme based on combo box selection"""
        if choice == "Light":
            ctk.set_appearance_mode("Light")
        elif choice == "Dark":
            ctk.set_appearance_mode("Dark")
        elif choice == "System":
            ctk.set_appearance_mode("System")
    
    def set_active_button(self, button_name):
        """Set the active button with different styling"""
        # Reset all buttons to default
        buttons = [
            (self.front_desk_btn, "Front Desk"),
            (self.history_btn, "History"),
            (self.settings_btn, "Settings")
        ]
        
        if self.role == "admin":
            buttons.extend([
                (self.rooms_btn, "Rooms"),  # Match button text "Rooms"
                (self.reports_btn, "Reports"),  # Match button text "Reports"
                (self.users_btn, "Users")  # SECOND FIX: Match button text "Users" (not "Manage Users")
            ])
        
        for button, name in buttons:
            if button:
                if name == button_name:
                    button.configure(fg_color="#2CC985", hover_color="#1EA56A")
                else:
                    button.configure(fg_color=["#3B8ED0", "#1F6AA5"], hover_color=["#36719D", "#144870"])

    def confirm_logout(self):
        """Logout Validation Popup"""
        if messagebox.askyesno("Logout", "Are you sure you want to log out?"):
            self.logout_callback()

    # ==========================
    # PAGE: MANAGE USERS (CRUD) - UPDATED WITH SEARCH
    # ==========================
    def show_users(self):
        self.clear_main()
        self.set_active_button("Users")
        
        ctk.CTkLabel(self.main_area, text="Manage Users", font=("Roboto", 24)).pack(pady=20)
        
        # --- Search Bar ---
        search_frame = ctk.CTkFrame(self.main_area, height=50)
        search_frame.pack(fill="x", padx=20, pady=(0, 10))
        
        ctk.CTkLabel(search_frame, text="Search:", font=("Roboto", 14)).pack(side="left", padx=(20, 10), pady=10)
        
        self.user_search_var = ctk.StringVar()
        self.user_search_entry = ctk.CTkEntry(search_frame, 
                                             placeholder_text="Search by username, name, email, or role...",
                                             textvariable=self.user_search_var,
                                             width=300)
        self.user_search_entry.pack(side="left", padx=10, pady=10)
        
        ctk.CTkButton(search_frame, text="Search", width=100,
                      command=self.search_users).pack(side="left", padx=10, pady=10)
        
        ctk.CTkButton(search_frame, text="Clear", width=100, fg_color="gray", hover_color="darkgray",
                      command=self.clear_user_search).pack(side="left", padx=10, pady=10)
        
        # --- Form Area ---
        form = ctk.CTkFrame(self.main_area)
        form.pack(pady=10)
        
        # Username Field - ALLOW ALL KEYS
        ctk.CTkLabel(form, text="Username:", anchor="w").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.user_username = ctk.CTkEntry(form, placeholder_text="", width=150)
        self.user_username.grid(row=0, column=1, padx=5, pady=5)
        # No validation - allow all keyboard keys
        
        # Full Name Field - Only letters and spaces
        ctk.CTkLabel(form, text="Full Name:", anchor="w").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.user_fullname = ctk.CTkEntry(form, placeholder_text="", width=150)
        self.user_fullname.grid(row=1, column=1, padx=5, pady=5)
        # Add validation for full name (only letters and spaces)
        def validate_fullname(char):
            return char.isalpha() or char.isspace() or char == ""
        self.user_fullname.configure(validate="key")
        self.user_fullname.configure(validatecommand=(self.register(validate_fullname), '%S'))
        
        # Email Field
        ctk.CTkLabel(form, text="Email:", anchor="w").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        self.user_email = ctk.CTkEntry(form, placeholder_text="", width=150)
        self.user_email.grid(row=2, column=1, padx=5, pady=5)
        
        # Role Selection
        ctk.CTkLabel(form, text="Role:", anchor="w").grid(row=3, column=0, padx=5, pady=5, sticky="w")
        self.user_role = ctk.CTkComboBox(form, values=["admin", "staff"], width=150)
        self.user_role.grid(row=3, column=1, padx=5, pady=5)
        
        # Password Field (only for new users)
        ctk.CTkLabel(form, text="Password:", anchor="w").grid(row=4, column=0, padx=5, pady=5, sticky="w")
        self.user_password = ctk.CTkEntry(form, placeholder_text="", show="•", width=150)
        self.user_password.grid(row=4, column=1, padx=5, pady=5)
        
        # Show Password Checkbox
        self.show_user_password_var = ctk.BooleanVar(value=False)
        self.user_show_pass = ctk.CTkCheckBox(form, text="Show Password", variable=self.show_user_password_var,
                                              command=self.toggle_user_password_visibility)
        self.user_show_pass.grid(row=5, column=1, padx=5, pady=5, sticky="w")
        
        # Buttons Frame
        button_frame = ctk.CTkFrame(form, fg_color="transparent")
        button_frame.grid(row=6, column=0, columnspan=2, pady=15)
        
        self.btn_add_user = ctk.CTkButton(button_frame, text="Add User", fg_color="green", hover_color="darkgreen", 
                                          command=self.save_user, width=100)
        self.btn_add_user.pack(side="left", padx=5)
        
        self.btn_cancel_user = ctk.CTkButton(button_frame, text="Cancel Edit", fg_color="gray", hover_color="darkgray", 
                                             command=self.cancel_user_edit, width=100)
        # Cancel button is hidden by default
        
        # Password requirements label
        ctk.CTkLabel(form, text="Password must be at least 6 characters long", 
                     text_color="gray", font=("Roboto", 11)).grid(row=7, column=0, columnspan=2, pady=5)

        # --- List Area ---
        # Headers
        header = ctk.CTkFrame(self.main_area, height=30)
        header.pack(fill="x", padx=20, pady=(10,0))
        ctk.CTkLabel(header, text="ID", width=50, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header, text="Username", width=100, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header, text="Full Name", width=150, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header, text="Email", width=150, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header, text="Role", width=80, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header, text="Actions", width=150, font=("Roboto", 12, "bold")).pack(side="right", padx=30)

        # Scrollable List
        self.user_list_frame = ctk.CTkScrollableFrame(self.main_area, height=400)
        self.user_list_frame.pack(fill="both", expand=True, padx=20, pady=5)
        
        # Results label
        self.user_results_label = ctk.CTkLabel(self.main_area, text="", font=("Roboto", 12))
        self.user_results_label.pack(pady=5)
        
        users = database.fetch_all_users()
        for u in users:
            self.create_user_row(self.user_list_frame, u)
            
        self.user_results_label.configure(text=f"Showing all {len(users)} users")

    def search_users(self):
        """Search users by username, name, email, or role"""
        search_term = self.user_search_var.get().strip().lower()
        
        if not search_term:
            messagebox.showinfo("Search", "Please enter a search term")
            return
        
        # Clear the current list
        for widget in self.user_list_frame.winfo_children():
            widget.destroy()
        
        # Fetch all users
        all_users = database.fetch_all_users()
        
        # Filter users based on search term
        filtered_users = []
        for user in all_users:
            username = str(user['username']).lower()
            full_name = str(user['full_name']).lower()
            email = str(user['email']).lower()
            role = str(user['role']).lower()
            
            if (search_term in username or 
                search_term in full_name or 
                search_term in email or 
                search_term in role):
                filtered_users.append(user)
        
        # Display filtered users
        if filtered_users:
            for u in filtered_users:
                self.create_user_row(self.user_list_frame, u)
            
            # Show search results count
            self.user_results_label.configure(text=f"Found {len(filtered_users)} user(s) matching '{search_term}'")
        else:
            ctk.CTkLabel(self.user_list_frame, 
                        text=f"No users found matching '{search_term}'",
                        font=("Roboto", 14)).pack(pady=50)
            self.user_results_label.configure(text=f"No users found matching '{search_term}'")

    def clear_user_search(self):
        """Clear user search and show all users"""
        self.user_search_var.set("")
        self.user_search_entry.delete(0, "end")
        
        # Clear the current list
        for widget in self.user_list_frame.winfo_children():
            widget.destroy()
        
        # Show all users
        users = database.fetch_all_users()
        for u in users:
            self.create_user_row(self.user_list_frame, u)
        
        self.user_results_label.configure(text=f"Showing all {len(users)} users")

    def create_user_row(self, parent, u):
        """Create a row for user list"""
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=2)
        
        # Define Hover Colors (Light Mode / Dark Mode)
        hover_color = ["#CFCFCF", "#333333"] 
        default_color = "transparent"

        # Function to handle enter/leave
        def on_enter(e):
            row.configure(fg_color=hover_color)
        
        def on_leave(e):
            row.configure(fg_color=default_color)

        # Bind hover events to the row
        row.bind("<Enter>", on_enter)
        row.bind("<Leave>", on_leave)

        # Create Labels
        l1 = ctk.CTkLabel(row, text=u['id'], width=50)
        l1.pack(side="left", padx=10)
        
        l2 = ctk.CTkLabel(row, text=u['username'], width=100)
        l2.pack(side="left", padx=10)
        
        l3 = ctk.CTkLabel(row, text=u['full_name'], width=150)
        l3.pack(side="left", padx=10)
        
        l4 = ctk.CTkLabel(row, text=u['email'], width=150)
        l4.pack(side="left", padx=10)
        
        # Role with color
        role_color = "orange" if u['role'] == "admin" else "blue"
        l5 = ctk.CTkLabel(row, text=u['role'], text_color=role_color, width=80)
        l5.pack(side="left", padx=10)
        
        # Bind hover events to labels too
        for label in [l1, l2, l3, l4, l5]:
            label.bind("<Enter>", on_enter)
            label.bind("<Leave>", on_leave)
        
        # Action Buttons
        btn_box = ctk.CTkFrame(row, fg_color="transparent")
        btn_box.pack(side="right", padx=10)
        
        # Bind hover to button box area too
        btn_box.bind("<Enter>", on_enter)
        btn_box.bind("<Leave>", on_leave)
        
        ctk.CTkButton(btn_box, text="Edit", width=50, fg_color="#ECA522", hover_color="#D48F1A",
                      command=lambda: self.load_edit_user(u)).pack(side="left", padx=2)
        
        # Don't allow deleting own account
        if u['id'] != self.user_id:
            ctk.CTkButton(btn_box, text="Del", width=50, fg_color="#E04F5F", hover_color="#C03A4A",
                          command=lambda: self.delete_user_action(u['id'], u['username'])).pack(side="left", padx=2)

    def load_edit_user(self, u):
        """Populates form with user data for editing"""
        self.editing_user_id = u['id']
        
        self.user_username.delete(0, "end")
        self.user_username.insert(0, str(u['username']))
        self.user_username.configure(state="normal") # Can change username while editing
        
        self.user_fullname.delete(0, "end")
        self.user_fullname.insert(0, str(u['full_name']))
        
        self.user_email.delete(0, "end")
        self.user_email.insert(0, str(u['email']))
        
        self.user_role.set(u['role'])
        
        # Clear password field for editing (admin can reset password separately)
        self.user_password.delete(0, "end")
        self.user_password.configure(placeholder_text="Leave blank to keep current password")
        
        self.btn_add_user.configure(text="Update User")
        self.btn_cancel_user.pack(side="left", padx=5) # Show cancel button

    def cancel_user_edit(self):
        self.editing_user_id = None
        self.user_username.configure(state="normal")
        self.user_username.delete(0, "end")
        self.user_fullname.delete(0, "end")
        self.user_email.delete(0, "end")
        self.user_role.set("staff")
        self.user_password.delete(0, "end")
        self.user_password.configure(placeholder_text="Enter password")
        self.btn_add_user.configure(text="Add User")
        self.btn_cancel_user.pack_forget()
        self.show_user_password_var.set(False)
        self.user_password.configure(show="•")

    def toggle_user_password_visibility(self):
        if self.show_user_password_var.get():
            self.user_password.configure(show="")
        else:
            self.user_password.configure(show="•")

    def save_user(self):
        username = self.user_username.get().strip()
        fullname = self.user_fullname.get().strip()
        email = self.user_email.get().strip()
        role = self.user_role.get()
        password = self.user_password.get()
        
        # Validation checks
        if not username or not fullname or not email or not role:
            messagebox.showerror("Error", "Username, Full Name, Email, and Role are required!")
            return
        
        # Validate full name (letters and spaces only)
        if not re.match(r'^[A-Za-z\s]+$', fullname):
            messagebox.showerror("Error", "Full name must contain only letters and spaces!")
            self.user_fullname.focus_set()
            return
        
        # Basic email validation
        if '@' not in email or '.' not in email:
            messagebox.showerror("Error", "Please enter a valid email address!")
            self.user_email.focus_set()
            return
        
        if self.editing_user_id:
            # UPDATE user
            # Update username if changed
            if database.update_username(self.editing_user_id, username):
                # Then update other user info
                if password:
                    # Validate password length for updates
                    if len(password) < 6:
                        messagebox.showerror("Error", "Password must be at least 6 characters long!")
                        self.user_password.focus_set()
                        return
                    
                    if database.update_user_with_password(self.editing_user_id, fullname, email, role, password):
                        messagebox.showinfo("Success", f"User {username} updated successfully with new password!")
                        self.cancel_user_edit()
                        self.show_users()
                    else:
                        messagebox.showerror("Error", "Update failed. Please try again.")
                else:
                    # Update without changing password
                    if database.update_user(self.editing_user_id, fullname, email, role):
                        messagebox.showinfo("Success", f"User {username} updated successfully!")
                        self.cancel_user_edit()
                        self.show_users()
                    else:
                        messagebox.showerror("Error", "Update failed. Please try again.")
            else:
                messagebox.showerror("Error", "Username already exists. Please choose a different username.")
        else:
            # CREATE new user
            if not password:
                messagebox.showerror("Error", "Password is required for new users!")
                self.user_password.focus_set()
                return
            
            if len(password) < 6:
                messagebox.showerror("Error", "Password must be at least 6 characters long!")
                self.user_password.focus_set()
                return
            
            if database.create_user(username, password, fullname, email, role):
                messagebox.showinfo("Success", f"User {username} created successfully!")
                self.show_users()
            else:
                messagebox.showerror("Error", "Username already exists. Please choose a different username.")

    def delete_user_action(self, user_id, username):
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete user {username}?"):
            if database.delete_user(user_id):
                messagebox.showinfo("Success", f"User {username} deleted successfully!")
                self.show_users()
            else:
                messagebox.showerror("Error", "Cannot delete user. It might have active bookings or reservations.")

    # ==========================
    # PAGE: MANAGE ROOMS (CRUD) - UPDATED WITH SEARCH
    # ==========================
    def show_rooms(self):
        self.clear_main()
        self.set_active_button("Rooms")
        
        ctk.CTkLabel(self.main_area, text="Manage Rooms", font=("Roboto", 24)).pack(pady=20)
        
        # --- Search Bar ---
        search_frame = ctk.CTkFrame(self.main_area, height=50)
        search_frame.pack(fill="x", padx=20, pady=(0, 10))
        
        ctk.CTkLabel(search_frame, text="Search:", font=("Roboto", 14)).pack(side="left", padx=(20, 10), pady=10)
        
        self.room_search_var = ctk.StringVar()
        self.room_search_entry = ctk.CTkEntry(search_frame, 
                                             placeholder_text="Search by room number, type, or status...",
                                             textvariable=self.room_search_var,
                                             width=300)
        self.room_search_entry.pack(side="left", padx=10, pady=10)
        
        ctk.CTkButton(search_frame, text="Search", width=100,
                      command=self.search_rooms).pack(side="left", padx=10, pady=10)
        
        ctk.CTkButton(search_frame, text="Clear", width=100, fg_color="gray", hover_color="darkgray",
                      command=self.clear_room_search).pack(side="left", padx=10, pady=10)
        
        # --- Form Area ---
        form = ctk.CTkFrame(self.main_area)
        form.pack(pady=10)
        
        # Room Number Label and Field - Only numbers allowed
        ctk.CTkLabel(form, text="Room Number:", anchor="w").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.entry_r_num = ctk.CTkEntry(form, placeholder_text="", width=150)
        self.entry_r_num.grid(row=0, column=1, padx=5, pady=5)
        # Add validation for room number (only numbers)
        def validate_room_number(char):
            return char.isdigit() or char == ""
        self.entry_r_num.configure(validate="key")
        self.entry_r_num.configure(validatecommand=(self.register(validate_room_number), '%S'))
        
        # Room Type Label and Field - Only letters and spaces allowed
        ctk.CTkLabel(form, text="Room Type:", anchor="w").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.entry_r_type = ctk.CTkEntry(form, placeholder_text="", width=150)
        self.entry_r_type.grid(row=1, column=1, padx=5, pady=5)
        # Add validation for room type (only letters and spaces)
        def validate_room_type(char):
            return char.isalpha() or char.isspace() or char == ""
        self.entry_r_type.configure(validate="key")
        self.entry_r_type.configure(validatecommand=(self.register(validate_room_type), '%S'))
        
        # Room Price Label and Field - Only numbers allowed
        ctk.CTkLabel(form, text="Room Price:", anchor="w").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        self.entry_r_price = ctk.CTkEntry(form, placeholder_text="", width=150)
        self.entry_r_price.grid(row=2, column=1, padx=5, pady=5)
        # Add validation for price (only numbers)
        def validate_room_price(char):
            return char.isdigit() or char == ""
        self.entry_r_price.configure(validate="key")
        self.entry_r_price.configure(validatecommand=(self.register(validate_room_price), '%S'))
        
        # Buttons Frame
        button_frame = ctk.CTkFrame(form, fg_color="transparent")
        button_frame.grid(row=3, column=0, columnspan=2, pady=15)
        
        self.btn_add = ctk.CTkButton(button_frame, text="Add Room", fg_color="green", hover_color="darkgreen", 
                                     command=self.save_room, width=100)
        self.btn_add.pack(side="left", padx=5)
        
        self.btn_cancel = ctk.CTkButton(button_frame, text="Cancel Edit", fg_color="gray", hover_color="darkgray", 
                                        command=self.cancel_edit, width=100)
        # Cancel button is hidden by default

        # --- List Area ---
        # Headers
        header = ctk.CTkFrame(self.main_area, height=30)
        header.pack(fill="x", padx=20, pady=(10,0))
        ctk.CTkLabel(header, text="Room #", width=50, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header, text="Type", width=100, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header, text="Price", width=80, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header, text="Status", width=80, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header, text="Actions", width=150, font=("Roboto", 12, "bold")).pack(side="right", padx=30)

        # Scrollable List
        self.room_list_frame = ctk.CTkScrollableFrame(self.main_area, height=400)
        self.room_list_frame.pack(fill="both", expand=True, padx=20, pady=5)
        
        # Results label
        self.room_results_label = ctk.CTkLabel(self.main_area, text="", font=("Roboto", 12))
        self.room_results_label.pack(pady=5)
        
        rooms = database.fetch_rooms()
        for r in rooms:
            self.create_room_row(self.room_list_frame, r)
            
        self.room_results_label.configure(text=f"Showing all {len(rooms)} rooms")

    def search_rooms(self):
        """Search rooms by number, type, or status"""
        search_term = self.room_search_var.get().strip().lower()
        
        if not search_term:
            messagebox.showinfo("Search", "Please enter a search term")
            return
        
        # Clear the current list
        for widget in self.room_list_frame.winfo_children():
            widget.destroy()
        
        # Fetch all rooms
        all_rooms = database.fetch_rooms()
        
        # Filter rooms based on search term
        filtered_rooms = []
        for room in all_rooms:
            room_id = str(room['room_id']).lower()
            room_type = str(room['type']).lower()
            room_status = str(room['status']).lower()
            
            if (search_term in room_id or 
                search_term in room_type or 
                search_term in room_status):
                filtered_rooms.append(room)
        
        # Display filtered rooms
        if filtered_rooms:
            for r in filtered_rooms:
                self.create_room_row(self.room_list_frame, r)
            
            # Show search results count
            self.room_results_label.configure(text=f"Found {len(filtered_rooms)} room(s) matching '{search_term}'")
        else:
            ctk.CTkLabel(self.room_list_frame, 
                        text=f"No rooms found matching '{search_term}'",
                        font=("Roboto", 14)).pack(pady=50)
            self.room_results_label.configure(text=f"No rooms found matching '{search_term}'")

    def clear_room_search(self):
        """Clear room search and show all rooms"""
        self.room_search_var.set("")
        self.room_search_entry.delete(0, "end")
        
        # Clear the current list
        for widget in self.room_list_frame.winfo_children():
            widget.destroy()
        
        # Show all rooms
        rooms = database.fetch_rooms()
        for r in rooms:
            self.create_room_row(self.room_list_frame, r)
        
        self.room_results_label.configure(text=f"Showing all {len(rooms)} rooms")

    def create_room_row(self, parent, r):
        # Create Frame with default color
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=2)
        
        # Define Hover Colors (Light Mode / Dark Mode)
        hover_color = ["#CFCFCF", "#333333"] 
        default_color = "transparent"

        # Function to handle enter/leave
        def on_enter(e):
            row.configure(fg_color=hover_color)
        
        def on_leave(e):
            row.configure(fg_color=default_color)

        # Bind hover events to the row
        row.bind("<Enter>", on_enter)
        row.bind("<Leave>", on_leave)

        # Create Labels
        l1 = ctk.CTkLabel(row, text=r['room_id'], width=50)
        l1.pack(side="left", padx=10)
        
        l2 = ctk.CTkLabel(row, text=r['type'], width=100)
        l2.pack(side="left", padx=10)
        
        l3 = ctk.CTkLabel(row, text=f"₱{r['price']}", width=80)
        l3.pack(side="left", padx=10)
        
        # Status Color - UPDATED FOR 'Cleaning Required'
        color = "green"
        if r['status'] == "Occupied": color = "red"
        elif r['status'] == "Reserved": color = "orange"
        elif r['status'] == "Unavailable": color = "#FF9800"  # Orange for unavailable
        elif r['status'] == "Cleaning Required": color = "#FF5722"  # Deep orange for cleaning required
        
        l4 = ctk.CTkLabel(row, text=r['status'], text_color=color, width=80)
        l4.pack(side="left", padx=10)
        
        # Bind hover events to labels too (so hover persists when over text)
        for label in [l1, l2, l3, l4]:
            label.bind("<Enter>", on_enter)
            label.bind("<Leave>", on_leave)
        
        # Action Buttons
        btn_box = ctk.CTkFrame(row, fg_color="transparent")
        btn_box.pack(side="right", padx=10)
        
        # Bind hover to button box area too
        btn_box.bind("<Enter>", on_enter)
        btn_box.bind("<Leave>", on_leave)
        
        ctk.CTkButton(btn_box, text="Edit", width=50, fg_color="#ECA522", hover_color="#D48F1A",
                      command=lambda: self.load_edit_room(r)).pack(side="left", padx=2)
        
        ctk.CTkButton(btn_box, text="Del", width=50, fg_color="#E04F5F", hover_color="#C03A4A",
                      command=lambda: self.delete_room_action(r['room_id'])).pack(side="left", padx=2)

    def load_edit_room(self, r):
        """Populates form with room data for editing"""
        self.editing_room_id = r['room_id']
        
        self.entry_r_num.delete(0, "end")
        self.entry_r_num.insert(0, str(r['room_id']))
        self.entry_r_type.delete(0, "end")
        self.entry_r_type.insert(0, str(r['type']))
        self.entry_r_price.delete(0, "end")
        self.entry_r_price.insert(0, str(r['price']))
        
        self.entry_r_num.configure(state="disabled") # Cannot change ID while editing
        self.btn_add.configure(text="Update Room")
        self.btn_cancel.pack(side="left", padx=5) # Show cancel button

    def cancel_edit(self):
        self.editing_room_id = None
        self.entry_r_num.configure(state="normal")
        self.entry_r_num.delete(0, "end")
        self.entry_r_type.delete(0, "end")
        self.entry_r_price.delete(0, "end")
        self.btn_add.configure(text="Add Room")
        self.btn_cancel.pack_forget()

    def save_room(self):
        rid = self.entry_r_num.get().strip()
        rtype = self.entry_r_type.get().strip()
        rprice = self.entry_r_price.get().strip()
        
        # Validation checks
        if not rid or not rtype or not rprice:
            messagebox.showerror("Error", "All fields are required!")
            return
        
        # Validate Room Number (must be numbers only)
        if not rid.isdigit():
            messagebox.showerror("Error", "Room number must contain only numbers!")
            self.entry_r_num.focus_set()
            return
        
        # Validate Room Type (must be letters and spaces only)
        if not re.match(r'^[A-Za-z\s]+$', rtype):
            messagebox.showerror("Error", "Room type must contain only letters and spaces!")
            self.entry_r_type.focus_set()
            return
        
        # Validate Room Price (must be numbers only and positive)
        if not rprice.isdigit():
            messagebox.showerror("Error", "Room price must contain only numbers!")
            self.entry_r_price.focus_set()
            return
        
        price_num = int(rprice)
        if price_num <= 0:
            messagebox.showerror("Error", "Room price must be greater than 0!")
            self.entry_r_price.focus_set()
            return
        
        if price_num > 1000000:  # Reasonable upper limit
            messagebox.showerror("Error", "Room price is too high! Maximum is ₱1,000,000")
            self.entry_r_price.focus_set()
            return

        if self.editing_room_id:
            # UPDATE
            if database.update_room(self.editing_room_id, rtype, rprice):
                messagebox.showinfo("Success", f"Room {self.editing_room_id} updated successfully!")
                self.cancel_edit()
                self.show_rooms()
            else:
                messagebox.showerror("Error", "Update failed. Please try again.")
        else:
            # CREATE
            if database.add_room(rid, rtype, rprice):
                messagebox.showinfo("Success", f"Room {rid} added successfully!")
                self.show_rooms()
            else:
                messagebox.showerror("Error", "Room ID already exists. Please use a different room number.")

    def delete_room_action(self, rid):
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete Room {rid}?"):
            if database.delete_room(rid):
                messagebox.showinfo("Success", f"Room {rid} deleted successfully!")
                self.show_rooms()
            else:
                messagebox.showerror("Error", "Cannot delete room. It might have active bookings or reservations.")

    # ==========================
    # PAGE: FRONT DESK (Reservations) - UPDATED with cleaner room selection
    # ==========================
    def show_booking(self):
        self.clear_main()
        self.set_active_button("Front Desk")
        
        # Check for expired reservations before showing bookings
        cancelled_count = database.check_and_cancel_expired_reservations()
        if cancelled_count > 0:
            messagebox.showinfo("Auto-Cancellation", 
                              f"{cancelled_count} expired reservation(s) have been automatically cancelled.")
        
        # --- TABVIEW (Switch between Actions and Lists) ---
        tabview = ctk.CTkTabview(self.main_area)
        tabview.pack(fill="both", expand=True, padx=20, pady=10)
        
        tab_ops = tabview.add("Operations")
        tab_active = tabview.add("Occupied Rooms")
        tab_reserved = tabview.add("Reservations")
        tab_cleaning = tabview.add("Cleaning")  # NEW TAB
        
        # --- TAB: OPERATIONS (Check-in / Reserve) ---
        ctk.CTkLabel(tab_ops, text="New Booking Entry", font=("Roboto", 20)).pack(pady=20)
        
        # Input Fields Frame
        input_frame = ctk.CTkFrame(tab_ops)
        input_frame.pack(pady=10, padx=20)
        
        # Guest Name - Only letters and spaces allowed
        ctk.CTkLabel(input_frame, text="Guest Name:", anchor="w").grid(row=0, column=0, padx=10, pady=10, sticky="w")
        self.bk_guest = ctk.CTkEntry(input_frame, width=200)
        self.bk_guest.grid(row=0, column=1, padx=10, pady=10)
        # Add validation for guest name (only letters and spaces)
        def validate_guest_name(char):
            return char.isalpha() or char.isspace() or char == ""
        self.bk_guest.configure(validate="key")
        self.bk_guest.configure(validatecommand=(self.register(validate_guest_name), '%S'))
        
        # Date Picker
        ctk.CTkLabel(input_frame, text="Date:", anchor="w").grid(row=1, column=0, padx=10, pady=10, sticky="w")
        
        # Create a regular tkinter frame inside CTkFrame for the date picker
        tk_date_frame = tk.Frame(input_frame, bg='#343638')
        tk_date_frame.grid(row=1, column=1, padx=10, pady=10, sticky="w")
        
        # Style the date picker BEFORE creating it
        style = tk.ttk.Style()
        style.theme_use('clam')
        
        # Create the style first
        style.configure('HotelDateEntry.DateEntry',
                        fieldbackground='#FFFFFF',
                        background='#FFFFFF',
                        foreground='black',
                        arrowcolor='black',
                        borderwidth=1,
                        relief='flat')
        
        # Create the DateEntry widget with the style
        self.date_picker = DateEntry(
            tk_date_frame,
            width=20,
            background='#343638',
            foreground='white',
            borderwidth=2,
            date_pattern='yyyy-mm-dd',
            mindate=datetime.now().date(),
            font=('Arial', 12),
            style='HotelDateEntry.DateEntry'  # Use the created style
        )
        self.date_picker.pack()
        self.date_picker.set_date(datetime.now().date())
        
        # Room Selection - UPDATED: Show only room number in combo box
        ctk.CTkLabel(input_frame, text="Room #:", anchor="w").grid(row=2, column=0, padx=10, pady=10, sticky="w")
        
        all_rooms = database.fetch_rooms()
        avail_rooms = [r['room_id'] for r in all_rooms if r['status'] == "Available"] or ["None"]
        
        self.bk_room_var = ctk.StringVar(value=avail_rooms[0] if avail_rooms else "None")
        self.bk_room_menu = ctk.CTkOptionMenu(input_frame, variable=self.bk_room_var, 
                                             values=avail_rooms if avail_rooms else ["None"], width=100)
        self.bk_room_menu.grid(row=2, column=1, padx=10, pady=10, sticky="w")
        
        # Room Type and Price Display (separate from combo box)
        ctk.CTkLabel(input_frame, text="Room Type:", anchor="w").grid(row=3, column=0, padx=10, pady=5, sticky="w")
        self.room_type_label = ctk.CTkLabel(input_frame, text="Select a room", font=("Roboto", 12))
        self.room_type_label.grid(row=3, column=1, padx=10, pady=5, sticky="w")
        
        ctk.CTkLabel(input_frame, text="Room Price:", anchor="w").grid(row=4, column=0, padx=10, pady=5, sticky="w")
        self.room_price_label = ctk.CTkLabel(input_frame, text="₱0.00", font=("Roboto", 12))
        self.room_price_label.grid(row=4, column=1, padx=10, pady=5, sticky="w")
        
        # Update room info when selection changes
        def update_room_info(*args):
            selected_room = self.bk_room_var.get()
            if selected_room != "None":
                for room in all_rooms:
                    if room['room_id'] == selected_room:
                        self.room_type_label.configure(text=room['type'])
                        self.room_price_label.configure(text=f"₱{float(room['price']):,.2f}/Day")
                        break
            else:
                self.room_type_label.configure(text="Select a room")
                self.room_price_label.configure(text="₱0.00")
        
        self.bk_room_var.trace("w", update_room_info)
        update_room_info()  # Initial call

        # Action Buttons
        btn_frame = ctk.CTkFrame(tab_ops, fg_color="transparent")
        btn_frame.pack(pady=30)
        
        ctk.CTkButton(btn_frame, text="Check In Now", fg_color="green", hover_color="darkgreen",
                      width=150, height=40, font=("Roboto", 14, "bold"),
                      command=self.perform_checkin).pack(side="left", padx=20)
        
        ctk.CTkButton(btn_frame, text="Make Reservation", fg_color="#ECA522", hover_color="#D48F1A",
                      width=150, height=40, font=("Roboto", 14, "bold"),
                      command=self.perform_reservation).pack(side="left", padx=20)

        # --- TAB: OCCUPIED ROOMS (Updated with table styling) ---
        ctk.CTkLabel(tab_active, text="Currently Occupied Rooms", font=("Roboto", 20)).pack(pady=20)
        
        # Headers (Matching Manage Rooms style)
        header_active = ctk.CTkFrame(tab_active, height=30)
        header_active.pack(fill="x", padx=20, pady=(0, 10))
        ctk.CTkLabel(header_active, text="Room #", width=80, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_active, text="Type", width=120, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_active, text="Price", width=100, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_active, text="Guest Name", width=200, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_active, text="Check-In Date", width=120, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_active, text="Check-In Time", width=120, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_active, text="Status", width=100, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_active, text="Actions", width=150, font=("Roboto", 12, "bold")).pack(side="right", padx=30)
        
        # Scrollable Frame
        scroll_occ = ctk.CTkScrollableFrame(tab_active, height=400)
        scroll_occ.pack(fill="both", expand=True, padx=20, pady=(0, 10))
        
        active_bks = database.fetch_bookings("Active")
        if not active_bks:
            ctk.CTkLabel(scroll_occ, text="No rooms currently occupied", font=("Roboto", 14)).pack(pady=50)
        else:
            for bk in active_bks:
                self.create_occupied_row(scroll_occ, bk)

        # --- TAB: RESERVATIONS (Updated with table styling) ---
        ctk.CTkLabel(tab_reserved, text="Upcoming Reservations", font=("Roboto", 20)).pack(pady=20)
        
        # Headers (Matching Manage Rooms style)
        header_reserved = ctk.CTkFrame(tab_reserved, height=30)
        header_reserved.pack(fill="x", padx=20, pady=(0, 10))
        ctk.CTkLabel(header_reserved, text="Room #", width=80, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_reserved, text="Type", width=120, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_reserved, text="Price", width=100, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_reserved, text="Guest Name", width=200, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_reserved, text="Reservation Date", width=120, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_reserved, text="Reservation Time", width=120, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_reserved, text="Status", width=100, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_reserved, text="Actions", width=200, font=("Roboto", 12, "bold")).pack(side="right", padx=30)
        
        # Scrollable Frame
        scroll_res = ctk.CTkScrollableFrame(tab_reserved, height=400)
        scroll_res.pack(fill="both", expand=True, padx=20, pady=(0, 10))
        
        res_bks = database.fetch_bookings("Reserved")
        if not res_bks:
            ctk.CTkLabel(scroll_res, text="No upcoming reservations", font=("Roboto", 14)).pack(pady=50)
        else:
            for bk in res_bks:
                self.create_reservation_row(scroll_res, bk)

        # --- TAB: CLEANING ---
        ctk.CTkLabel(tab_cleaning, text="Rooms for Cleaning", font=("Roboto", 20)).pack(pady=20)
        
        # Headers for cleaning tab
        header_cleaning = ctk.CTkFrame(tab_cleaning, height=30)
        header_cleaning.pack(fill="x", padx=20, pady=(0, 10))
        ctk.CTkLabel(header_cleaning, text="Room #", width=80, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_cleaning, text="Type", width=120, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_cleaning, text="Price", width=100, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_cleaning, text="Last Guest", width=200, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_cleaning, text="Check-Out Date", width=120, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_cleaning, text="Check-Out Time", width=120, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_cleaning, text="Status", width=100, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_cleaning, text="Actions", width=150, font=("Roboto", 12, "bold")).pack(side="right", padx=30)
        
        # Scrollable Frame for cleaning
        scroll_clean = ctk.CTkScrollableFrame(tab_cleaning, height=400)
        scroll_clean.pack(fill="both", expand=True, padx=20, pady=(0, 10))
        
        # Get rooms that need cleaning
        cleaning_rooms = database.get_rooms_needing_cleaning()
        if not cleaning_rooms:
            ctk.CTkLabel(scroll_clean, text="No rooms need cleaning", font=("Roboto", 14)).pack(pady=50)
        else:
            for room in cleaning_rooms:
                self.create_cleaning_row(scroll_clean, room)

    def create_occupied_row(self, parent, bk):
        """Creates a row for occupied rooms table matching manage rooms style"""
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=2)
        
        # Define Hover Colors
        hover_color = ["#CFCFCF", "#333333"] 
        default_color = "transparent"

        def on_enter(e):
            row.configure(fg_color=hover_color)
        
        def on_leave(e):
            row.configure(fg_color=default_color)

        row.bind("<Enter>", on_enter)
        row.bind("<Leave>", on_leave)

        # Create Labels
        l1 = ctk.CTkLabel(row, text=bk['room_id'], width=80)
        l1.pack(side="left", padx=10)
        
        # Get room type and price
        room_type = "Unknown"
        room_price = 0
        all_rooms = database.fetch_rooms()
        for room in all_rooms:
            if room['room_id'] == bk['room_id']:
                room_type = room.get('type', 'Unknown')
                room_price = room.get('price', 0)
                break
        
        # Display room type
        l1_type = ctk.CTkLabel(row, text=room_type, width=120)
        l1_type.pack(side="left", padx=10)
        
        # Display room price
        l1_price = ctk.CTkLabel(row, text=f"₱{room_price:,}", width=100)
        l1_price.pack(side="left", padx=10)
        
        l2 = ctk.CTkLabel(row, text=bk['customer_name'], width=200, anchor="w")
        l2.pack(side="left", padx=10)
        
        # Display check-in date with month name
        checkin_date = bk.get('checkin_date', 'N/A')
        if checkin_date != 'N/A':
            try:
                date_obj = datetime.strptime(str(checkin_date), '%Y-%m-%d')
                checkin_date_display = f"{date_obj.strftime('%b %d, %Y')}"  # e.g., "Jan 15, 2024"
            except:
                checkin_date_display = checkin_date
        else:
            checkin_date_display = 'N/A'
        
        l3 = ctk.CTkLabel(row, text=checkin_date_display, width=120)
        l3.pack(side="left", padx=10)
        
        # Display check-in timestamp
        checkin_time = bk.get('checkin_timestamp', 'N/A')
        if checkin_time and checkin_time != 'N/A':
            try:
                # Parse and format time
                checkin_dt = datetime.strptime(str(checkin_time), '%Y-%m-%d %H:%M:%S')
                checkin_time_formatted = checkin_dt.strftime('%H:%M')
            except:
                checkin_time_formatted = 'N/A'
        else:
            checkin_time_formatted = 'N/A'
        
        l3_time = ctk.CTkLabel(row, text=checkin_time_formatted, width=120)
        l3_time.pack(side="left", padx=10)
        
        # Status with color
        l4 = ctk.CTkLabel(row, text="Occupied", width=100, text_color="red")
        l4.pack(side="left", padx=10)
        
        # Bind hover events to labels
        for label in [l1, l1_type, l1_price, l2, l3, l3_time, l4]:
            label.bind("<Enter>", on_enter)
            label.bind("<Leave>", on_leave)
        
        # Action Buttons Frame
        btn_box = ctk.CTkFrame(row, fg_color="transparent")
        btn_box.pack(side="right", padx=10)
        
        # Bind hover to button box area too
        btn_box.bind("<Enter>", on_enter)
        btn_box.bind("<Leave>", on_leave)
        
        # Check Out Button
        ctk.CTkButton(btn_box, text="Check Out", width=100, height=30, 
                     fg_color="#E04F5F", hover_color="#C03A4A",
                     command=lambda b=bk: self.perform_checkout(b)).pack(side="left", padx=2)

    def create_reservation_row(self, parent, bk):
        """Creates a row for reservations table matching manage rooms style"""
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=2)
        
        # Define Hover Colors
        hover_color = ["#CFCFCF", "#333333"] 
        default_color = "transparent"

        def on_enter(e):
            row.configure(fg_color=hover_color)
        
        def on_leave(e):
            row.configure(fg_color=default_color)

        row.bind("<Enter>", on_enter)
        row.bind("<Leave>", on_leave)

        # Create Labels
        l1 = ctk.CTkLabel(row, text=bk['room_id'], width=80)
        l1.pack(side="left", padx=10)
        
        # Get room type and price
        room_type = "Unknown"
        room_price = 0
        all_rooms = database.fetch_rooms()
        for room in all_rooms:
            if room['room_id'] == bk['room_id']:
                room_type = room.get('type', 'Unknown')
                room_price = room.get('price', 0)
                break
        
        # Display room type
        l1_type = ctk.CTkLabel(row, text=room_type, width=120)
        l1_type.pack(side="left", padx=10)
        
        # Display room price
        l1_price = ctk.CTkLabel(row, text=f"₱{room_price:,}", width=100)
        l1_price.pack(side="left", padx=10)
        
        l2 = ctk.CTkLabel(row, text=bk['customer_name'], width=200, anchor="w")
        l2.pack(side="left", padx=10)
        
        # Use expected_checkin if available, otherwise checkin_date
        expected_date = bk.get('expected_checkin', bk.get('checkin_date', 'N/A'))
        if expected_date != 'N/A':
            try:
                date_obj = datetime.strptime(str(expected_date), '%Y-%m-%d')
                expected_date_display = f"{date_obj.strftime('%b %d, %Y')}"  # e.g., "Jan 15, 2024"
            except:
                expected_date_display = expected_date
        else:
            expected_date_display = 'N/A'
        
        l3 = ctk.CTkLabel(row, text=expected_date_display, width=120)
        l3.pack(side="left", padx=10)
        
        # Display reservation time
        reservation_time = bk.get('reservation_time', 'N/A')
        if reservation_time and reservation_time != 'N/A':
            try:
                # Parse and format time
                res_dt = datetime.strptime(str(reservation_time), '%Y-%m-%d %H:%M:%S')
                reservation_time_formatted = res_dt.strftime('%H:%M')
            except:
                reservation_time_formatted = 'N/A'
        else:
            reservation_time_formatted = 'N/A'
        
        l3_time = ctk.CTkLabel(row, text=reservation_time_formatted, width=120)
        l3_time.pack(side="left", padx=10)
        
        # Status with color
        l4 = ctk.CTkLabel(row, text="Reserved", width=100, text_color="orange")
        l4.pack(side="left", padx=10)
        
        # Bind hover events to labels
        for label in [l1, l1_type, l1_price, l2, l3, l3_time, l4]:
            label.bind("<Enter>", on_enter)
            label.bind("<Leave>", on_leave)
        
        # Action Buttons Frame
        btn_box = ctk.CTkFrame(row, fg_color="transparent")
        btn_box.pack(side="right", padx=10)
        
        # Bind hover to button box area too
        btn_box.bind("<Enter>", on_enter)
        btn_box.bind("<Leave>", on_leave)
        
        # Start Stay Button
        ctk.CTkButton(btn_box, text="Start Stay", width=100, height=30,
                     fg_color="#2CC985", hover_color="#1EA56A",
                     command=lambda b=bk: self.convert_reservation(b)).pack(side="left", padx=2)
        
        # Cancel Button
        ctk.CTkButton(btn_box, text="Cancel", width=80, height=30,
                     fg_color="#6C757D", hover_color="#5A6268",
                     command=lambda b=bk: self.cancel_reservation(b)).pack(side="left", padx=2)

    def create_cleaning_row(self, parent, room):
        """Creates a row for cleaning table"""
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=2)
        
        # Define Hover Colors
        hover_color = ["#CFCFCF", "#333333"] 
        default_color = "transparent"

        def on_enter(e):
            row.configure(fg_color=hover_color)
        
        def on_leave(e):
            row.configure(fg_color=default_color)

        row.bind("<Enter>", on_enter)
        row.bind("<Leave>", on_leave)

        # Create Labels
        l1 = ctk.CTkLabel(row, text=room['room_id'], width=80)
        l1.pack(side="left", padx=10)
        
        # Display room type
        l1_type = ctk.CTkLabel(row, text=room['type'], width=120)
        l1_type.pack(side="left", padx=10)
        
        # Display room price
        l1_price = ctk.CTkLabel(row, text=f"₱{room['price']:,}", width=100)
        l1_price.pack(side="left", padx=10)
        
        # Get last guest from history
        last_guest = "N/A"
        check_out_date = "N/A"
        check_out_time = "N/A"
        
        try:
            # Query history for the last guest who checked out of this room
            history = database.fetch_history()
            for h in history:
                if h.get('room_id') == room['room_id'] and h.get('status') == 'Completed':
                    last_guest = h.get('customer_name', 'N/A')
                    check_out_date = h.get('checkout_date', 'N/A')
                    check_out_time_display = h.get('checkout_timestamp_display', 'N/A')
                    if check_out_time_display != 'N/A':
                        try:
                            check_out_dt = datetime.strptime(check_out_time_display, '%Y-%m-%d %H:%M:%S')
                            check_out_time = check_out_dt.strftime('%H:%M')
                        except:
                            check_out_time = 'N/A'
                    break
        except:
            pass
        
        l2 = ctk.CTkLabel(row, text=last_guest, width=200, anchor="w")
        l2.pack(side="left", padx=10)
        
        # Format check-out date
        if check_out_date != 'N/A':
            try:
                date_obj = datetime.strptime(str(check_out_date), '%Y-%m-%d')
                check_out_date_display = f"{date_obj.strftime('%b %d, %Y')}"
            except:
                check_out_date_display = check_out_date
        else:
            check_out_date_display = 'N/A'
        
        l3 = ctk.CTkLabel(row, text=check_out_date_display, width=120)
        l3.pack(side="left", padx=10)
        
        l3_time = ctk.CTkLabel(row, text=check_out_time, width=120)
        l3_time.pack(side="left", padx=10)
        
        # Status with color - UPDATED FOR 'Cleaning Required'
        status_text = room.get('status', 'Unavailable')
        status_color = "#FF5722" if status_text == "Cleaning Required" else "#FF9800"
        l4 = ctk.CTkLabel(row, text=status_text, width=100, text_color=status_color)
        l4.pack(side="left", padx=10)
        
        # Bind hover events to labels
        for label in [l1, l1_type, l1_price, l2, l3, l3_time, l4]:
            label.bind("<Enter>", on_enter)
            label.bind("<Leave>", on_leave)
        
        # Action Buttons Frame
        btn_box = ctk.CTkFrame(row, fg_color="transparent")
        btn_box.pack(side="right", padx=10)
        
        # Bind hover to button box area too
        btn_box.bind("<Enter>", on_enter)
        btn_box.bind("<Leave>", on_leave)
        
        # Clean Button - UPDATED TO CALL FIXED DATABASE FUNCTION
        ctk.CTkButton(btn_box, text="Clean", width=80, height=30,
                     fg_color="#2CC985", hover_color="#1EA56A",
                     command=lambda r=room: self.mark_room_clean(r['room_id'])).pack(side="left", padx=2)

    # FIXED: Enhanced mark_room_clean method with better error handling
    def mark_room_clean(self, room_id):
        """Mark a room as cleaned and available - FIXED VERSION"""
        if messagebox.askyesno("Confirm Cleaning", f"Mark Room {room_id} as cleaned and available?"):
            # Get current room status for debugging
            current_status = database.check_room_status(room_id)
            print(f"Debug: Room {room_id} current status: {current_status}")
            
            # Call the fixed database function
            if database.clean_room(room_id):
                messagebox.showinfo("Success", f"Room {room_id} marked as clean and available!")
                # Refresh the booking view to update all tabs
                self.show_booking()
            else:
                # Provide more specific error message
                error_msg = f"Failed to mark room {room_id} as clean.\n\n"
                error_msg += f"Current status: {current_status}\n"
                error_msg += "Possible reasons:\n"
                error_msg += "1. Room is not in 'Cleaning Required' or 'Unavailable' status\n"
                error_msg += "2. Room has active bookings\n"
                error_msg += "3. Database connection error\n"
                error_msg += "\nPlease check the room status and try again."
                messagebox.showerror("Error", error_msg)

    # --- ACTIONS ---
    def perform_checkin(self):
        rid = self.bk_room_var.get()
        
        if rid == "None":
            messagebox.showwarning("Warning", "No available rooms to check in")
            return
            
        guest_name = self.bk_guest.get().strip()
        
        if not guest_name:
            messagebox.showwarning("Warning", "Please enter guest name")
            return
        
        # Validate guest name (letters and spaces only)
        if not re.match(r'^[A-Za-z\s]+$', guest_name):
            messagebox.showerror("Error", "Guest name must contain only letters and spaces!")
            self.bk_guest.focus_set()
            return
            
        # Get room price and type
        all_rooms = database.fetch_rooms()
        price_per_day = 0
        room_type = "Unknown"
        for room in all_rooms:
            if room['room_id'] == rid:
                price_per_day = room.get('price', 0)
                room_type = room.get('type', 'Unknown')
                break
        
        # Calculate initial price (1 day minimum) - price includes 12% VAT
        initial_price = float(price_per_day)
        
        # Perform check-in with Manila timestamp
        if database.direct_check_in(rid, guest_name, initial_price):
            manila_time = database.get_manila_time()
            checkin_time = manila_time.strftime('%Y-%m-%d %H:%M:%S')
            
            messagebox.showinfo("Success", 
                              f"Guest {guest_name} checked into Room {rid} ({room_type}) successfully!\n"
                              f"Check-in time: {checkin_time} (Manila Time)\n"
                              f"Daily rate (including 12% VAT): ₱{float(price_per_day):,.2f}")
            self.show_booking()
        else:
            messagebox.showerror("Error", "Check-in failed. Please try again.")

    def perform_reservation(self):
        rid = self.bk_room_var.get()
        
        if rid == "None":
            messagebox.showwarning("Warning", "No available rooms for reservation")
            return
        
        guest_name = self.bk_guest.get().strip()
        
        # Get date from the date picker
        selected_date = self.date_picker.get_date()
        date_str = selected_date.strftime("%Y-%m-%d")
        
        if not guest_name:
            messagebox.showwarning("Warning", "Please enter guest name")
            return
        
        # Validate guest name (letters and spaces only)
        if not re.match(r'^[A-Za-z\s]+$', guest_name):
            messagebox.showerror("Error", "Guest name must contain only letters and spaces!")
            self.bk_guest.focus_set()
            return
        
        # Validate date is not in the past
        if selected_date < datetime.now().date():
            messagebox.showerror("Error", "Cannot make reservation for past dates")
            return
            
        # Validate date is not today (use check-in instead)
        if selected_date == datetime.now().date():
            response = messagebox.askyesno("Today's Date", 
                                         "Selected date is today. Would you like to check in instead?")
            if response:
                self.perform_checkin()
                return
            
        # Get room price and type
        all_rooms = database.fetch_rooms()
        price_per_day = 0
        room_type = "Unknown"
        for room in all_rooms:
            if room['room_id'] == rid:
                price_per_day = room.get('price', 0)
                room_type = room.get('type', 'Unknown')
                break
        
        # Create reservation
        if database.create_reservation(rid, guest_name, date_str, price_per_day):
            manila_time = database.get_manila_time()
            reservation_time = manila_time.strftime('%Y-%m-%d %H:%M:%S')
            
            messagebox.showinfo("Success", 
                              f"Room {rid} ({room_type}) reserved for {guest_name} on {date_str} successfully!\n"
                              f"Reservation made at: {reservation_time} (Manila Time)\n"
                              f"Daily rate (including 12% VAT): ₱{float(price_per_day):,.2f}")
            self.show_booking()
        else:
            messagebox.showerror("Error", "Reservation failed. Please try again.")

    # FIXED: perform_checkout with CORRECT earnings calculation AND GUI REFRESH
    def perform_checkout(self, bk):
        """Perform checkout with accurate day calculation and receipt generation"""
        if messagebox.askyesno("Confirm Checkout", f"Check out {bk['customer_name']} from Room {bk['room_id']}?"):
            # Get Manila time for checkout
            checkout_time = database.get_manila_time()
            
            # Parse check-in timestamp from the booking
            checkin_timestamp_str = bk.get('checkin_timestamp')
            
            # If no checkin_timestamp, use current time minus 1 day as fallback
            if not checkin_timestamp_str:
                checkin_time = checkout_time - timedelta(days=1)
                days_stayed = 1
            else:
                try:
                    # Parse check-in timestamp (Manila time)
                    checkin_time = datetime.strptime(str(checkin_timestamp_str), '%Y-%m-%d %H:%M:%S')
                    
                    # Calculate actual hours stayed
                    time_diff = checkout_time - checkin_time
                    total_hours = time_diff.total_seconds() / 3600
                    
                    # Calculate days stayed (rounded up to nearest day)
                    # Hotel standard: checkout after 12 PM = extra day
                    days_stayed = max(1, int(total_hours / 24) + (1 if total_hours % 24 > 0 else 0))
                    
                except Exception as e:
                    print(f"Error parsing timestamps: {e}")
                    days_stayed = 1  # Default to 1 day if timestamp parsing fails
            
            # Get room price and type from database
            all_rooms = database.fetch_rooms()
            price_per_day_with_vat = 0  # This includes VAT
            room_type = "Unknown"
            for room in all_rooms:
                if room['room_id'] == bk['room_id']:
                    price_per_day_with_vat = float(room.get('price', 0))
                    room_type = room.get('type', 'Unknown')
                    break
            
            # FIXED TAX CALCULATION - Room price already includes 12% VAT
            vat_rate = 0.12  # 12% VAT
            
            # The room price is already tax-inclusive (e.g., 1500 includes tax)
            # We need to calculate the base price and tax amount
            total_price_with_vat = price_per_day_with_vat * days_stayed  # This is the total amount including tax
            
            # Calculate base price (price before tax) for total stay
            # Formula: base_price_total = total_price_with_vat / (1 + vat_rate)
            base_price_total = total_price_with_vat / (1 + vat_rate)
            
            # Calculate tax amount for total stay
            tax_amount_total = total_price_with_vat - base_price_total
            
            # Calculate per day breakdown for display
            base_price_per_day = price_per_day_with_vat / (1 + vat_rate)
            vat_per_day = price_per_day_with_vat - base_price_per_day
            
            # Show confirmation with CORRECT time details
            confirm_msg = f"""
Check-out Details:
Customer: {bk['customer_name']}
Room: {bk['room_id']} ({room_type})
Check-in: {checkin_timestamp_str if checkin_timestamp_str else bk.get('checkin_date', 'N/A')}
Check-out: {checkout_time.strftime('%Y-%m-%d %H:%M:%S')}
Days Stayed: {days_stayed} day(s)

--- Price Breakdown ---
Price per Day (Including 12% VAT): ₱{price_per_day_with_vat:,.2f}
Base Price per Day (Excluding VAT): ₱{base_price_per_day:,.2f}
VAT per Day (12%): ₱{vat_per_day:,.2f}

Total for {days_stayed} day(s): ₱{total_price_with_vat:,.2f}
----------------------------------------
(Price Breakdown: ₱{base_price_total:,.2f} + ₱{tax_amount_total:,.2f} VAT)

Continue with check-out?
"""
        
            if not messagebox.askyesno("Confirm Check-out", confirm_msg):
                return
            
            # Call the database checkout function with correct parameters
            success = database.check_out(
                bk['id'], 
                bk['room_id'], 
                bk['customer_name'], 
                bk['checkin_date'],
                checkout_time.strftime('%Y-%m-%d %H:%M:%S')
            )
            
            if success:
                # Generate receipt data with CORRECT calculations
                receipt_data = {
                    'booking_id': bk['id'],
                    'customer_name': bk['customer_name'],
                    'room_id': bk['room_id'],
                    'room_type': room_type,
                    'checkin_date': checkin_timestamp_str if checkin_timestamp_str else bk.get('checkin_date', 'N/A'),
                    'checkout_date': checkout_time.strftime('%Y-%m-%d %H:%M:%S'),
                    'days_stayed': days_stayed,
                    'price_per_day_with_vat': price_per_day_with_vat,  # Price including VAT
                    'base_price_per_day': base_price_per_day,  # Base price per day
                    'vat_per_day': vat_per_day,  # VAT per day
                    'subtotal': base_price_total,
                    'vat_rate': vat_rate,
                    'vat_amount': tax_amount_total,
                    'total_price': total_price_with_vat,
                    'processed_by': self.full_name,
                    'timestamp': checkout_time.strftime('%Y-%m-%d %H:%M:%S')
                }
                
                # Save receipt to database
                database.save_receipt(
                    bk['id'],
                    bk['customer_name'],
                    bk['room_id'],
                    days_stayed,
                    base_price_total,
                    tax_amount_total,
                    total_price_with_vat,
                    checkout_time.strftime('%Y-%m-%d %H:%M:%S')
                )
                
                # Show checkout success with receipt option
                response = messagebox.askyesno("Checkout Successful", 
                    f"Room {bk['room_id']} ({room_type}) checked out successfully!\n\n"
                    f"Customer: {bk['customer_name']}\n"
                    f"Check-in: {checkin_timestamp_str if checkin_timestamp_str else bk.get('checkin_date', 'N/A')}\n"
                    f"Check-out: {checkout_time.strftime('%Y-%m-%d %H:%M:%S')} (Manila Time)\n"
                    f"Days Stayed: {days_stayed} day(s)\n\n"
                    f"Total Amount: ₱{total_price_with_vat:,.2f}\n"
                    f"(₱{base_price_total:,.2f} + ₱{tax_amount_total:,.2f} VAT)\n\n"
                    f"Room {bk['room_id']} is now marked as 'Cleaning Required'.\n\n"
                    f"Would you like to view the receipt?")
            
                if response:
                    self.show_receipt(receipt_data)
                
                # CRITICAL FIX: Refresh the entire Front Desk view to show updated room status
                # This ensures the room moves from "Occupied" tab to "Cleaning" tab
                self.show_booking()
                
            else:
                messagebox.showerror("Error", "Checkout failed. Please try again.")

    def show_receipt(self, receipt_data):
        """Display a receipt in a new window"""
        receipt_window = Toplevel(self)
        receipt_window.title("Hotel Receipt")
        receipt_window.geometry("500x700")
        receipt_window.configure(bg='white')
        receipt_window.resizable(False, False)
        
        # Center the window
        receipt_window.update_idletasks()
        width = receipt_window.winfo_width()
        height = receipt_window.winfo_height()
        x = (receipt_window.winfo_screenwidth() // 2) - (width // 2)
        y = (receipt_window.winfo_screenheight() // 2) - (height // 2)
        receipt_window.geometry(f'{width}x{height}+{x}+{y}')
        
        # Main receipt frame
        receipt_frame = ctk.CTkFrame(receipt_window, fg_color="white", corner_radius=0)
        receipt_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Hotel Header
        header_frame = ctk.CTkFrame(receipt_frame, fg_color="white")
        header_frame.pack(fill="x", pady=(0, 20))
        
        ctk.CTkLabel(header_frame, text="HOTEL MANAGEMENT SYSTEM", 
                    font=("Roboto", 24, "bold"), text_color="black").pack()
        ctk.CTkLabel(header_frame, text="Official Receipt", 
                    font=("Roboto", 18), text_color="gray").pack(pady=(5, 10))
        ctk.CTkLabel(header_frame, text="Date: " + receipt_data['timestamp'].split()[0], 
                    font=("Roboto", 12), text_color="black").pack()
        ctk.CTkLabel(header_frame, text="Time: " + receipt_data['timestamp'].split()[1], 
                    font=("Roboto", 12), text_color="black").pack()
        
        # Separator
        ctk.CTkFrame(receipt_frame, height=2, fg_color="black").pack(fill="x", pady=10)
        
        # Customer Information
        info_frame = ctk.CTkFrame(receipt_frame, fg_color="white")
        info_frame.pack(fill="x", pady=(0, 20))
        
        ctk.CTkLabel(info_frame, text="CUSTOMER INFORMATION", 
                    font=("Roboto", 14, "bold"), text_color="black").pack(anchor="w")
        ctk.CTkLabel(info_frame, text=f"Name: {receipt_data['customer_name']}", 
                    font=("Roboto", 12), text_color="black").pack(anchor="w", pady=(5, 0))
        ctk.CTkLabel(info_frame, text=f"Booking ID: {receipt_data['booking_id']}", 
                    font=("Roboto", 12), text_color="black").pack(anchor="w")
        
        # Room Information
        ctk.CTkLabel(info_frame, text="\nROOM INFORMATION", 
                    font=("Roboto", 14, "bold"), text_color="black").pack(anchor="w", pady=(10, 0))
        ctk.CTkLabel(info_frame, text=f"Room #: {receipt_data['room_id']}", 
                    font=("Roboto", 12), text_color="black").pack(anchor="w", pady=(5, 0))
        ctk.CTkLabel(info_frame, text=f"Room Type: {receipt_data['room_type']}", 
                    font=("Roboto", 12), text_color="black").pack(anchor="w")
        ctk.CTkLabel(info_frame, text=f"Check-in: {receipt_data['checkin_date']}", 
                    font=("Roboto", 12), text_color="black").pack(anchor="w")
        ctk.CTkLabel(info_frame, text=f"Check-out: {receipt_data['checkout_date']}", 
                    font=("Roboto", 12), text_color="black").pack(anchor="w")
        ctk.CTkLabel(info_frame, text=f"Days Stayed: {receipt_data['days_stayed']}", 
                    font=("Roboto", 12), text_color="black").pack(anchor="w")
        
        # Separator
        ctk.CTkFrame(receipt_frame, height=2, fg_color="black").pack(fill="x", pady=10)
        
        # Billing Details - UPDATED WITH CORRECT CALCULATION
        billing_frame = ctk.CTkFrame(receipt_frame, fg_color="white")
        billing_frame.pack(fill="x", pady=(0, 20))
        
        ctk.CTkLabel(billing_frame, text="BILLING DETAILS", 
                    font=("Roboto", 14, "bold"), text_color="black").pack(anchor="w")
        
        # Create a table-like structure for billing with CORRECT breakdown
        row_frame1 = ctk.CTkFrame(billing_frame, fg_color="white")
        row_frame1.pack(fill="x", pady=(10, 5))
        ctk.CTkLabel(row_frame1, text=f"Room Rate per Day (Excluding VAT):", 
                    font=("Roboto", 12), text_color="black").pack(side="left", expand=True)
        ctk.CTkLabel(row_frame1, text=f"₱{receipt_data['base_price_per_day']:,.2f} × {receipt_data['days_stayed']} days", 
                    font=("Roboto", 12), text_color="black").pack(side="right")
        
        row_frame2 = ctk.CTkFrame(billing_frame, fg_color="white")
        row_frame2.pack(fill="x", pady=5)
        ctk.CTkLabel(row_frame2, text=f"Subtotal:", 
                    font=("Roboto", 12), text_color="black").pack(side="left", expand=True)
        ctk.CTkLabel(row_frame2, text=f"₱{receipt_data['subtotal']:,.2f}", 
                    font=("Roboto", 12), text_color="black").pack(side="right")
        
        row_frame3 = ctk.CTkFrame(billing_frame, fg_color="white")
        row_frame3.pack(fill="x", pady=5)
        ctk.CTkLabel(row_frame3, text=f"VAT ({receipt_data['vat_rate']*100:.0f}%):", 
                    font=("Roboto", 12), text_color="black").pack(side="left", expand=True)
        ctk.CTkLabel(row_frame3, text=f"₱{receipt_data['vat_amount']:,.2f}", 
                    font=("Roboto", 12), text_color="black").pack(side="right")
        
        # Total row
        total_frame = ctk.CTkFrame(billing_frame, fg_color="#f0f0f0", height=40)
        total_frame.pack(fill="x", pady=(10, 0))
        ctk.CTkLabel(total_frame, text="TOTAL AMOUNT (Including VAT):", 
                    font=("Roboto", 14, "bold"), text_color="black").pack(side="left", padx=10)
        ctk.CTkLabel(total_frame, text=f"₱{receipt_data['total_price']:,.2f}", 
                    font=("Roboto", 16, "bold"), text_color="#2CC985").pack(side="right", padx=10)
        
        # Separator
        ctk.CTkFrame(receipt_frame, height=2, fg_color="black").pack(fill="x", pady=10)
        
        # Footer
        footer_frame = ctk.CTkFrame(receipt_frame, fg_color="white")
        footer_frame.pack(fill="x", pady=(10, 0))
        
        ctk.CTkLabel(footer_frame, text="Thank you for staying with us!", 
                    font=("Roboto", 12, "italic"), text_color="gray").pack()
        ctk.CTkLabel(footer_frame, text="Processed by: " + receipt_data['processed_by'], 
                    font=("Roboto", 11), text_color="gray").pack(pady=(5, 0))
        ctk.CTkLabel(footer_frame, text="This is an official receipt", 
                    font=("Roboto", 10), text_color="gray").pack(pady=(10, 0))
        
        # Buttons
        button_frame = ctk.CTkFrame(receipt_frame, fg_color="white")
        button_frame.pack(fill="x", pady=(20, 0))
        
        ctk.CTkButton(button_frame, text="Print Receipt", fg_color="#3B8ED0", hover_color="#36719D",
                      command=lambda: self.print_receipt(receipt_data)).pack(side="left", padx=5)
        ctk.CTkButton(button_frame, text="Save as PDF", fg_color="#2CC985", hover_color="#1EA56A",
                      command=lambda: self.save_receipt_as_pdf(receipt_data)).pack(side="left", padx=5)
        ctk.CTkButton(button_frame, text="Close", fg_color="gray", hover_color="darkgray",
                      command=receipt_window.destroy).pack(side="right", padx=5)

    def print_receipt(self, receipt_data):
        """Print the receipt"""
        try:
            # For now, just show a message. In a real application, you would connect to a printer
            messagebox.showinfo("Print Receipt", 
                              f"Receipt for {receipt_data['customer_name']} would be sent to printer.\n\n"
                              f"Total Amount: ₱{receipt_data['total_price']:,.2f}")
        except Exception as e:
            messagebox.showerror("Print Error", f"Failed to print receipt: {str(e)}")

    def save_receipt_as_pdf(self, receipt_data):
        """Save receipt as PDF"""
        try:
            # Ask for save location
            file_path = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
                initialfile=f"receipt_{receipt_data['booking_id']}.txt"
            )
            
            if not file_path:
                return  # User cancelled
            
            # Create receipt text with CORRECT calculations
            receipt_text = f"""
========================================
        HOTEL MANAGEMENT SYSTEM
           OFFICIAL RECEIPT
========================================
Date: {receipt_data['timestamp'].split()[0]}
Time: {receipt_data['timestamp'].split()[1]}

CUSTOMER INFORMATION:
Name: {receipt_data['customer_name']}
Booking ID: {receipt_data['booking_id']}

ROOM INFORMATION:
Room #: {receipt_data['room_id']}
Room Type: {receipt_data['room_type']}
Check-in: {receipt_data['checkin_date']}
Check-out: {receipt_data['checkout_date']}
Days Stayed: {receipt_data['days_stayed']}

BILLING DETAILS:
----------------------------------------
Room Rate per Day (Excluding VAT): ₱{receipt_data['base_price_per_day']:,.2f} × {receipt_data['days_stayed']} days
    Subtotal: ₱{receipt_data['subtotal']:,.2f}
VAT (12%):    ₱{receipt_data['vat_amount']:,.2f}
----------------------------------------
TOTAL AMOUNT (Including VAT): ₱{receipt_data['total_price']:,.2f}
----------------------------------------

Processed by: {receipt_data['processed_by']}
Timestamp: {receipt_data['timestamp']}

Thank you for staying with us!
This is an official receipt.
========================================
"""
            
            # Write to file
            with open(file_path, 'w', encoding='utf-8') as file:
                file.write(receipt_text)
            
            messagebox.showinfo("Save Successful", 
                              f"Receipt saved successfully!\n\n"
                              f"File: {os.path.basename(file_path)}\n"
                              f"Location: {file_path}")
            
        except Exception as e:
            messagebox.showerror("Save Error", f"Failed to save receipt: {str(e)}")

    def convert_reservation(self, bk):
        """Convert a reservation to an active booking"""
        if messagebox.askyesno("Confirm", f"Start stay for {bk['customer_name']} in Room {bk['room_id']}?"):
            manila_time = database.get_manila_time()
            
            # Get room price and type
            all_rooms = database.fetch_rooms()
            price_per_day = 0
            room_type = "Unknown"
            for room in all_rooms:
                if room['room_id'] == bk['room_id']:
                    price_per_day = room.get('price', 0)
                    room_type = room.get('type', 'Unknown')
                    break
            
            # Calculate initial price (1 day minimum) - price includes 12% VAT
            initial_price = float(price_per_day)
            
            if database.check_in_reservation(bk['id'], bk['room_id'], manila_time.strftime('%Y-%m-%d %H:%M:%S'), initial_price):
                messagebox.showinfo("Success", 
                                  f"Stay started for Room {bk['room_id']} ({room_type}) successfully!\n"
                                  f"Check-in time: {manila_time.strftime('%Y-%m-%d %H:%M:%S')} (Manila Time)\n"
                                  f"Daily rate (including 12% VAT): ₱{float(price_per_day):,.2f}")
                # Refresh the booking view to show updated status
                self.show_booking()
            else:
                messagebox.showerror("Error", "Failed to start stay. Please try again.")

    def cancel_reservation(self, bk):
        if messagebox.askyesno("Confirm", f"Cancel reservation for {bk['customer_name']} in Room {bk['room_id']}?"):
            if database.cancel_reservation(bk['id'], bk['room_id']):
                manila_time = database.get_manila_time()
                # Get room type
                room_type = "Unknown"
                all_rooms = database.fetch_rooms()
                for room in all_rooms:
                    if room['room_id'] == bk['room_id']:
                        room_type = room.get('type', 'Unknown')
                        break
                        
                messagebox.showinfo("Success", 
                                  f"Reservation cancelled for Room {bk['room_id']} ({room_type}) successfully!\n"
                                  f"Cancelled at: {manila_time.strftime('%Y-%m-%d %H:%M:%S')} (Manila Time)")
                # Refresh the booking view to show updated status
                self.show_booking()
            else:
                messagebox.showerror("Error", "Failed to cancel reservation. Please try again.")

    # ==========================
    # PAGE: HISTORY & REPORTS - FIXED EARNINGS CALCULATION
    # ==========================
    def show_history(self):
        self.clear_main()
        self.set_active_button("History")
        
        # Title
        ctk.CTkLabel(self.main_area, text="Booking History Analytics", font=("Roboto", 24)).pack(pady=(20, 10))
        
        # --- Search Bar for History ---
        search_frame = ctk.CTkFrame(self.main_area, height=60)
        search_frame.pack(fill="x", padx=20, pady=(0, 10))
        
        ctk.CTkLabel(search_frame, text="Search History:", font=("Roboto", 14)).pack(side="left", padx=(20, 10), pady=10)
        
        self.history_search_var = ctk.StringVar()
        self.history_search_entry = ctk.CTkEntry(search_frame, 
                                               placeholder_text="Search by customer name, room number, or status...",
                                               textvariable=self.history_search_var,
                                               width=300)
        self.history_search_entry.pack(side="left", padx=10, pady=10)
        
        ctk.CTkButton(search_frame, text="Search", width=100,
                      command=self.search_history).pack(side="left", padx=10, pady=10)
        
        ctk.CTkButton(search_frame, text="Clear Search", width=100, fg_color="gray", hover_color="darkgray",
                      command=self.clear_history_search).pack(side="left", padx=10, pady=10)
        
        # Filter Frame with Date Range Selector - Matching Reports tab
        filter_frame = ctk.CTkFrame(self.main_area, height=60)
        filter_frame.pack(fill="x", padx=20, pady=(0, 10))
        
        ctk.CTkLabel(filter_frame, text="Filter by Date Range:", font=("Roboto", 14)).pack(side="left", padx=(20, 10), pady=10)
        
        # Start Date
        ctk.CTkLabel(filter_frame, text="From:").pack(side="left", padx=(10, 5), pady=10)
        start_date_frame = tk.Frame(filter_frame, bg='#343638', height=30)
        start_date_frame.pack(side="left", padx=5, pady=10)
        
        self.history_start_date_picker = DateEntry(
            start_date_frame,
            width=15,
            background='#343638',
            foreground='white',
            borderwidth=2,
            date_pattern='yyyy-mm-dd',
            font=('Arial', 11)
        )
        self.history_start_date_picker.pack()
        
        # End Date
        ctk.CTkLabel(filter_frame, text="To:").pack(side="left", padx=(10, 5), pady=10)
        end_date_frame = tk.Frame(filter_frame, bg='#343638', height=30)
        end_date_frame.pack(side="left", padx=5, pady=10)
        
        self.history_end_date_picker = DateEntry(
            end_date_frame,
            width=15,
            background='#343638',
            foreground='white',
            borderwidth=2,
            date_pattern='yyyy-mm-dd',
            font=('Arial', 11)
        )
        self.history_end_date_picker.pack()
        
        # Set default to current month
        current_date = datetime.now()
        first_day_of_month = current_date.replace(day=1)
        last_day_of_month = (current_date.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        
        self.history_start_date_picker.set_date(first_day_of_month.date())
        self.history_end_date_picker.set_date(last_day_of_month.date())
        
        # Filter Button
        ctk.CTkButton(filter_frame, text="Apply Date Filter", width=120,
                     command=self.apply_history_date_filter).pack(side="left", padx=(20, 10), pady=10)
        
        # Clear Filter Button
        ctk.CTkButton(filter_frame, text="Clear Date Filter", width=120, fg_color="gray", hover_color="darkgray",
                     command=self.clear_history_date_filter).pack(side="left", padx=10, pady=10)
        
        # Check Expired Reservations Button
        ctk.CTkButton(filter_frame, text="Check Expired", width=120, fg_color="#FF7043", hover_color="#E65A33",
                     command=self.check_expired_reservations).pack(side="left", padx=10, pady=10)
        
        # Export Button
        ctk.CTkButton(filter_frame, text="Export to CSV", width=120, fg_color="#2CC985", hover_color="#1EA56A",
                     command=self.export_history_to_csv).pack(side="right", padx=(10, 20), pady=10)
        
        # View Receipts Button
        ctk.CTkButton(filter_frame, text="View All Receipts", width=120, fg_color="#7E57C2", hover_color="#6A45B5",
                     command=self.view_all_receipts).pack(side="right", padx=10, pady=10)
        
        # Results label for search
        self.history_results_label = ctk.CTkLabel(self.main_area, text="", font=("Roboto", 12))
        self.history_results_label.pack(pady=(0, 10))
        
        # Create a tabview for Analytics and Table
        history_tabview = ctk.CTkTabview(self.main_area)
        history_tabview.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Analytics Tab
        tab_analytics = history_tabview.add("Analytics")
        
        # Table Tab
        tab_table = history_tabview.add("History Table")
        
        # Store tab references for later use
        self.history_analytics_tab = tab_analytics
        self.history_table_tab = tab_table
        
        # Load initial data
        self.filtered_history_data = self.get_filtered_history_data(
            self.history_start_date_picker.get_date(),
            self.history_end_date_picker.get_date()
        )
        
        # Show analytics with current data
        self.load_history_analytics()
        
        # Show history table with current data
        self.load_history_table()
        
        # Update results label
        self.history_results_label.configure(text=f"Showing {len(self.filtered_history_data)} record(s) for selected date range")

    def load_history_analytics(self):
        """Load analytics tab with current filtered data"""
        # Clear the analytics tab
        for widget in self.history_analytics_tab.winfo_children():
            widget.destroy()
        
        # Create a frame for the analytics cards - Matching Reports tab
        analytics_frame = ctk.CTkFrame(self.history_analytics_tab)
        analytics_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Calculate statistics with date filter
        # Create grid for cards - Matching Reports tab layout
        grid = ctk.CTkFrame(analytics_frame, fg_color="transparent")
        grid.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Configure grid columns for equal spacing (4 columns)
        for i in range(4):
            grid.columnconfigure(i, weight=1, uniform="equal")
        
        # Create consistent card function - Same as Reports tab
        def create_card(parent, title, value, color, row, column):
            """Create a consistent card with title and value"""
            card = ctk.CTkFrame(parent, fg_color=color, corner_radius=15, height=180)
            card.grid(row=row, column=column, padx=10, pady=10, sticky="nsew")
            card.grid_propagate(False)
            
            # Make card expandable
            card.columnconfigure(0, weight=1)
            card.rowconfigure(0, weight=1)
            card.rowconfigure(1, weight=1)
            
            # Title
            title_label = ctk.CTkLabel(card, text=title, font=("Roboto", 16, "bold"), 
                                      text_color="white")
            title_label.grid(row=0, column=0, pady=(25, 5), sticky="n")
            
            # Value
            value_label = ctk.CTkLabel(card, text=str(value), font=("Roboto", 32, "bold"), 
                                      text_color="white")
            value_label.grid(row=1, column=0, pady=(5, 25), sticky="n")
            
            return card
        
        # Calculate history statistics - FIXED: Using price field which now correctly includes VAT
        completed_bookings = [h for h in self.filtered_history_data if h.get('status') == 'Completed']
        cancelled_bookings = [h for h in self.filtered_history_data if h.get('status') in ['Cancelled', 'Cancelled (Auto)', 'Cancelled (Manual)']]
        
        total_bookings = len(self.filtered_history_data)
        completed_count = len(completed_bookings)
        cancelled_count = len(cancelled_bookings)
        
        # FIXED: Calculate total earnings from completed bookings
        # The price field now correctly stores total amount with VAT
        total_earnings = sum(float(item.get('price', 0) or 0) for item in completed_bookings)
        
        # Calculate unique customers from completed bookings only
        unique_customers = len(set(item.get('customer_name', '') for item in completed_bookings))
        
        # Calculate average stay duration (in days) from completed bookings
        total_days = 0
        valid_stays = 0
        for item in completed_bookings:
            try:
                days = item.get('days_stayed', 1)
                if days > 0:
                    total_days += days
                    valid_stays += 1
            except (ValueError, TypeError):
                continue
        
        avg_stay_duration = total_days / valid_stays if valid_stays > 0 else 0
        
        # Calculate earnings per customer
        earnings_per_customer = total_earnings / unique_customers if unique_customers > 0 else 0
        
        # Get most booked room from completed bookings
        room_counts = {}
        for item in completed_bookings:
            room_id = item.get('room_id', '')
            if room_id:
                room_counts[room_id] = room_counts.get(room_id, 0) + 1
        
        most_booked_room = max(room_counts.items(), key=lambda x: x[1]) if room_counts else ("None", 0)
        
        # Calculate booking frequency (per month) from completed bookings
        if completed_bookings:
            # Get date range in months
            try:
                first_date = min(datetime.strptime(item.get('checkin_date', ''), '%Y-%m-%d') for item in completed_bookings)
                last_date = max(datetime.strptime(item.get('checkin_date', ''), '%Y-%m-%d') for item in completed_bookings)
                months_diff = (last_date.year - first_date.year) * 12 + last_date.month - first_date.month + 1
                if months_diff == 0:
                    months_diff = 1
                booking_frequency = completed_count / months_diff
            except:
                booking_frequency = completed_count
        else:
            booking_frequency = 0
        
        # Calculate average daily rate - FIXED: Using price field which includes VAT
        total_daily_rates = 0
        daily_rate_count = 0
        for item in completed_bookings:
            try:
                price = float(item.get('price', 0) or 0)  # This includes VAT
                days = item.get('days_stayed', 1)
                if days > 0:
                    daily_rate = price / days
                    total_daily_rates += daily_rate
                    daily_rate_count += 1
            except:
                continue
        
        avg_daily_rate = total_daily_rates / daily_rate_count if daily_rate_count > 0 else 0
        
        # Row 1: Basic Statistics
        create_card(grid, "Total Bookings", total_bookings, "#3B8ED0", 0, 0)
        create_card(grid, "Completed", completed_count, "#2CC985", 0, 1)
        create_card(grid, "Cancelled", cancelled_count, "#E04F5F", 0, 2)
        create_card(grid, "Unique Customers", unique_customers, "#7E57C2", 0, 3)
        
        # Row 2: Financial Statistics - FIXED EARNINGS
        create_card(grid, "Total Earnings", f"₱{total_earnings:,.2f}", "#FF7043", 1, 0)
        create_card(grid, "Avg. Stay Duration", f"{avg_stay_duration:.1f} days", "#ECA522", 1, 1)
        create_card(grid, "Avg. Daily Rate", f"₱{avg_daily_rate:,.2f}", "#26A69A", 1, 2)
        create_card(grid, "Avg. per Customer", f"₱{earnings_per_customer:,.2f}", "#42A5F5", 1, 3)
        
        # Row 3: Additional Statistics
        create_card(grid, "Most Booked Room", f"{most_booked_room[0]} ({most_booked_room[1]}x)", "#9C27B0", 2, 0)
        create_card(grid, "Monthly Average", f"{booking_frequency:.1f} bookings", "#00BCD4", 2, 1)
        
        # Add a card for date range
        start_date_str = self.history_start_date_picker.get_date().strftime("%Y-%m-%d")
        end_date_str = self.history_end_date_picker.get_date().strftime("%Y-%m-%d")
        create_card(grid, "Date Range", f"{start_date_str}\nto\n{end_date_str}", "#8BC34A", 2, 2)
        
        # Calculate total days in filtered range
        date_range_days = (self.history_end_date_picker.get_date() - self.history_start_date_picker.get_date()).days + 1
        create_card(grid, "Total Days", f"{date_range_days} days", "#FF9800", 2, 3)
        
        # Display date range information - Matching Reports tab
        date_info_frame = ctk.CTkFrame(analytics_frame, fg_color="transparent")
        date_info_frame.pack(pady=(10, 0))
        
        date_info = f"Showing data from {start_date_str} to {end_date_str}"
        if total_bookings == 0:
            date_info += " - No data in this date range"
        
        ctk.CTkLabel(date_info_frame, text=date_info, font=("Roboto", 12)).pack()

    def load_history_table(self):
        """Load history table with current filtered data"""
        # Clear the table tab
        for widget in self.history_table_tab.winfo_children():
            widget.destroy()
        
        # Table Title
        ctk.CTkLabel(self.history_table_tab, text="Booking History Details", font=("Roboto", 20)).pack(pady=20)
        
        # Headers with new columns for receipts
        header_history = ctk.CTkFrame(self.history_table_tab, height=30)
        header_history.pack(fill="x", padx=20, pady=(0, 10))
        ctk.CTkLabel(header_history, text="Customer Name", width=150, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_history, text="Room #", width=80, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_history, text="Check-In Date", width=120, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_history, text="Check-In Time", width=100, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_history, text="Month", width=80, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_history, text="Check-Out Date", width=120, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_history, text="Check-Out Time", width=100, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_history, text="Days Stayed", width=80, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_history, text="Total Price", width=100, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_history, text="Status", width=120, font=("Roboto", 12, "bold")).pack(side="left", padx=10)
        ctk.CTkLabel(header_history, text="Receipt", width=80, font=("Roboto", 12, "bold")).pack(side="right", padx=10)
        
        # Scrollable Frame for Table
        scroll_history = ctk.CTkScrollableFrame(self.history_table_tab, height=400)
        scroll_history.pack(fill="both", expand=True, padx=20, pady=(0, 10))
        
        # Display filtered history data in table
        if not self.filtered_history_data:
            ctk.CTkLabel(scroll_history, text="No booking history found in the selected date range", 
                        font=("Roboto", 14)).pack(pady=50)
        else:
            for h in self.filtered_history_data:
                self.create_history_row(scroll_history, h)

    def search_history(self):
        """Search history by customer name, room number, or status"""
        search_term = self.history_search_var.get().strip().lower()
        
        if not search_term:
            messagebox.showinfo("Search", "Please enter a search term")
            return
        
        # Get filtered data by date first
        start_date = self.history_start_date_picker.get_date()
        end_date = self.history_end_date_picker.get_date()
        date_filtered_data = self.get_filtered_history_data(start_date, end_date)
        
        if not date_filtered_data:
            # No data in date range
            self.filtered_history_data = []
            self.history_results_label.configure(text=f"No records found in date range")
            self.load_history_table()
            return
        
        # Filter further by search term
        filtered_data = []
        for item in date_filtered_data:
            customer_name = str(item.get('customer_name', '')).lower()
            room_id = str(item.get('room_id', '')).lower()
            status = str(item.get('status', '')).lower()
            
            if (search_term in customer_name or 
                search_term in room_id or 
                search_term in status):
                filtered_data.append(item)
        
        self.filtered_history_data = filtered_data
        
        # Update results label
        if filtered_data:
            self.history_results_label.configure(text=f"Found {len(filtered_data)} record(s) matching '{search_term}' in date range")
        else:
            self.history_results_label.configure(text=f"No records found matching '{search_term}' in date range")
        
        # Reload the table
        self.load_history_table()
        
        # Also update analytics tab
        self.load_history_analytics()

    def clear_history_search(self):
        """Clear search and show all records in date range"""
        self.history_search_var.set("")
        self.history_search_entry.delete(0, "end")
        
        # Get data for current date range
        start_date = self.history_start_date_picker.get_date()
        end_date = self.history_end_date_picker.get_date()
        self.filtered_history_data = self.get_filtered_history_data(start_date, end_date)
        
        # Update results label
        self.history_results_label.configure(text=f"Showing {len(self.filtered_history_data)} record(s) for selected date range")
        
        # Reload the table
        self.load_history_table()
        
        # Also update analytics tab
        self.load_history_analytics()

    def get_filtered_history_data(self, start_date, end_date):
        """Get history data filtered by date range - FIXED DATE PARSING"""
        # Fetch history data from database
        all_history = database.fetch_history()
        
        if not all_history:
            return []
        
        # Filter history by date range
        filtered_history = []
        for item in all_history:
            try:
                # Get checkin_date from history
                checkin_date_str = item.get('checkin_date', '')
                if not checkin_date_str:
                    continue
                
                # Handle different date formats - FIX FOR DATE FILTERING ERROR
                checkin_date = None
                if isinstance(checkin_date_str, datetime):
                    checkin_date = checkin_date_str.date()
                elif isinstance(checkin_date_str, date):
                    checkin_date = checkin_date_str
                else:
                    # Try to parse the string
                    try:
                        # Check if it's a datetime string
                        if ' ' in str(checkin_date_str):
                            checkin_date = datetime.strptime(str(checkin_date_str).split()[0], '%Y-%m-%d').date()
                        else:
                            checkin_date = datetime.strptime(str(checkin_date_str), '%Y-%m-%d').date()
                    except:
                        # Try with different format
                        try:
                            checkin_date = datetime.strptime(str(checkin_date_str), '%Y-%m-%d').date()
                        except:
                            continue
                
                # Check if date is within range
                if start_date <= checkin_date <= end_date:
                    # Add month name to the item for display
                    month_name = checkin_date.strftime('%B')  # Full month name e.g., "January"
                    item['month'] = month_name
                    
                    # Ensure days_stayed is at least 1
                    days_stayed = item.get('days_stayed', 1)
                    if days_stayed <= 0:
                        days_stayed = 1
                    item['days_stayed'] = days_stayed
                    
                    # Get receipt information
                    booking_id = item.get('id')
                    if booking_id:
                        receipt = database.get_receipt_by_booking_id(booking_id)
                        item['has_receipt'] = receipt is not None
                        item['receipt_id'] = receipt['id'] if receipt else None
                    else:
                        item['has_receipt'] = False
                        item['receipt_id'] = None
                    
                    filtered_history.append(item)
                    
            except (ValueError, TypeError) as e:
                print(f"Error parsing date for item {item}: {e}")
                continue
        
        return filtered_history

    def create_history_row(self, parent, h):
        """Creates a row for history table with receipt viewing option"""
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=2)
        
        # Define Hover Colors
        hover_color = ["#CFCFCF", "#333333"] 
        default_color = "transparent"

        def on_enter(e):
            row.configure(fg_color=hover_color)
        
        def on_leave(e):
            row.configure(fg_color=default_color)

        row.bind("<Enter>", on_enter)
        row.bind("<Leave>", on_leave)

        # Get data with safe defaults
        customer_name = h.get('customer_name', 'N/A')
        room_id = h.get('room_id', 'N/A')
        
        # Get timestamps
        checkin_timestamp = h.get('checkin_timestamp', '')
        checkout_timestamp = h.get('checkout_timestamp', '')
        
        # Format check-in information
        checkin_date = h.get('checkin_date', 'N/A')
        month_name = h.get('month', '')
        
        if checkin_date != 'N/A':
            try:
                if isinstance(checkin_date, datetime):
                    date_obj = checkin_date
                elif isinstance(checkin_date, date):
                    date_obj = datetime.combine(checkin_date, datetime.min.time())
                else:
                    date_obj = datetime.strptime(str(checkin_date), '%Y-%m-%d')
                
                checkin_display = f"{date_obj.strftime('%b %d, %Y')}"  # e.g., "Jan 15, 2024"
                # If month not already calculated, calculate it
                if not month_name:
                    month_name = date_obj.strftime('%B')  # Full month name
            except:
                checkin_display = checkin_date
        else:
            checkin_display = 'N/A'
        
        # Format check-out information
        checkout_date = h.get('checkout_date', 'N/A')
        
        if checkout_date != 'N/A':
            try:
                if isinstance(checkout_date, datetime):
                    date_obj = checkout_date
                elif isinstance(checkout_date, date):
                    date_obj = datetime.combine(checkout_date, datetime.min.time())
                else:
                    date_obj = datetime.strptime(str(checkout_date), '%Y-%m-%d')
                checkout_display = f"{date_obj.strftime('%b %d, %Y')}"  # e.g., "Jan 15, 2024"
            except:
                checkout_display = checkout_date
        else:
            checkout_display = 'N/A'
        
        # Format timestamps
        checkin_time_formatted = 'N/A'
        if checkin_timestamp:
            try:
                # Parse and format time (e.g., "2024-01-15 14:30:00" -> "14:30")
                if isinstance(checkin_timestamp, datetime):
                    checkin_dt = checkin_timestamp
                else:
                    checkin_dt = datetime.strptime(str(checkin_timestamp), '%Y-%m-%d %H:%M:%S')
                checkin_time_formatted = checkin_dt.strftime('%H:%M')
            except:
                checkin_time_formatted = 'N/A'
        
        checkout_time_formatted = 'N/A'
        if checkout_timestamp:
            try:
                if isinstance(checkout_timestamp, datetime):
                    checkout_dt = checkout_timestamp
                else:
                    checkout_dt = datetime.strptime(str(checkout_timestamp), '%Y-%m-%d %H:%M:%S')
                checkout_time_formatted = checkout_dt.strftime('%H:%M')
            except:
                checkout_time_formatted = 'N/A'
        else:
            checkout_time_formatted = 'N/A'
        
        # Get price and days_stayed from database - FIXED: Price now correctly includes VAT
        price = float(h.get('price', 0) or 0)  # This includes VAT
        days_stayed = h.get('days_stayed', 1)
        status = h.get('status', 'N/A')
        has_receipt = h.get('has_receipt', False)
        receipt_id = h.get('receipt_id')
        booking_id = h.get('id')
        
        # Status color coding
        status_color = "green"
        if status == "Cancelled (Auto)":
            status_color = "red"
        elif status == "Cancelled (Manual)":
            status_color = "orange"
        elif "Cancelled" in status:
            status_color = "#FF9800"  # Orange for other cancelled statuses

        # Create Labels (Widths match Headers)
        l1 = ctk.CTkLabel(row, text=customer_name, width=150, anchor="w")
        l1.pack(side="left", padx=10)
        
        l2 = ctk.CTkLabel(row, text=room_id, width=80)
        l2.pack(side="left", padx=10)
        
        l3 = ctk.CTkLabel(row, text=checkin_display, width=120)
        l3.pack(side="left", padx=10)
        
        # Check-in Time column
        l3_time = ctk.CTkLabel(row, text=checkin_time_formatted, width=100)
        l3_time.pack(side="left", padx=10)

        # Month column
        l3_month = ctk.CTkLabel(row, text=month_name, width=80)
        l3_month.pack(side="left", padx=10)

        l4 = ctk.CTkLabel(row, text=checkout_display, width=120)
        l4.pack(side="left", padx=10)
        
        # Check-out Time column
        l4_time = ctk.CTkLabel(row, text=checkout_time_formatted, width=100)
        l4_time.pack(side="left", padx=10)
        
        l5 = ctk.CTkLabel(row, text=f"{days_stayed} days", width=80)
        l5.pack(side="left", padx=10)

        # FIXED: Display total price including VAT
        l6 = ctk.CTkLabel(row, text=f"₱{float(price):,.2f}", width=100)
        l6.pack(side="left", padx=10)
        
        # Status with color
        l7 = ctk.CTkLabel(row, text=status, width=120, text_color=status_color)
        l7.pack(side="left", padx=10)

        # Receipt button or label
        receipt_frame = ctk.CTkFrame(row, fg_color="transparent", width=80)
        receipt_frame.pack(side="right", padx=10)
        
        if has_receipt and status == 'Completed':
            # Add view receipt button for completed bookings with receipts
            ctk.CTkButton(receipt_frame, text="View", width=60, height=25,
                         fg_color="#7E57C2", hover_color="#6A45B5",
                         command=lambda bid=booking_id, rid=receipt_id: self.view_receipt_from_history(bid, rid)).pack()
        else:
            # Show N/A for bookings without receipts
            ctk.CTkLabel(receipt_frame, text="N/A", width=60, text_color="gray").pack()

        # Bind hover to labels
        for label in [l1, l2, l3, l3_time, l3_month, l4, l4_time, l5, l6, l7]:
            label.bind("<Enter>", on_enter)
            label.bind("<Leave>", on_leave)

    def view_receipt_from_history(self, booking_id, receipt_id):
        """View receipt from history table"""
        try:
            # Get receipt data from database
            receipt = database.get_receipt_by_id(receipt_id)
            if not receipt:
                # Try to get by booking_id if receipt_id doesn't work
                receipt = database.get_receipt_by_booking_id(booking_id)
                if not receipt:
                    messagebox.showerror("Error", "Receipt not found in database.")
                    return
            
            # Get booking details for additional information
            booking = database.get_booking_by_id(booking_id)
            if not booking:
                # Try to get booking from history
                history = database.fetch_history()
                for h in history:
                    if h.get('id') == booking_id:
                        booking = h
                        break
            
            # Get room type
            all_rooms = database.fetch_rooms()
            room_type = "Unknown"
            for room in all_rooms:
                if room['room_id'] == receipt['room_id']:
                    room_type = room.get('type', 'Unknown')
                    break
            
            # Prepare receipt data for display
            receipt_data = {
                'booking_id': booking_id,
                'customer_name': receipt['customer_name'],
                'room_id': receipt['room_id'],
                'room_type': room_type,
                'checkin_date': booking.get('checkin_date', 'N/A') if booking else 'N/A',
                'checkout_date': receipt['checkout_date'],
                'days_stayed': receipt['days_stayed'],
                'price_per_day_with_vat': receipt['total_amount'] / receipt['days_stayed'] if receipt['days_stayed'] > 0 else 0,
                'base_price_per_day': receipt['subtotal'] / receipt['days_stayed'] if receipt['days_stayed'] > 0 else 0,
                'subtotal': receipt['subtotal'],
                'vat_rate': 0.12,  # 12% VAT
                'vat_amount': receipt['vat_amount'],
                'total_price': receipt['total_amount'],
                'processed_by': self.full_name,
                'timestamp': receipt['checkout_date']
            }
            
            # Show receipt
            self.show_receipt(receipt_data)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to view receipt: {str(e)}")

    def view_all_receipts(self):
        """View all receipts in a separate window"""
        try:
            # Get all receipts from database
            receipts = database.get_all_receipts()
            
            if not receipts:
                messagebox.showinfo("No Receipts", "No receipts found in the database.")
                return
            
            # Create receipts window
            receipts_window = Toplevel(self)
            receipts_window.title("All Receipts")
            receipts_window.geometry("900x600")
            receipts_window.configure(bg='white')
            
            # Center the window
            receipts_window.update_idletasks()
            width = receipts_window.winfo_width()
            height = receipts_window.winfo_height()
            x = (receipts_window.winfo_screenwidth() // 2) - (width // 2)
            y = (receipts_window.winfo_screenheight() // 2) - (height // 2)
            receipts_window.geometry(f'{width}x{height}+{x}+{y}')
            
            # Title
            title_frame = ctk.CTkFrame(receipts_window, fg_color="white")
            title_frame.pack(fill="x", padx=20, pady=20)
            
            ctk.CTkLabel(title_frame, text="All Receipts", 
                        font=("Roboto", 24, "bold"), text_color="black").pack()
            ctk.CTkLabel(title_frame, text=f"Total Receipts: {len(receipts)}", 
                        font=("Roboto", 14), text_color="gray").pack(pady=(5, 0))
            
            # Headers
            headers_frame = ctk.CTkFrame(receipts_window, fg_color="#f0f0f0", height=40)
            headers_frame.pack(fill="x", padx=20, pady=(0, 10))
            
            ctk.CTkLabel(headers_frame, text="Receipt ID", width=100, font=("Roboto", 12, "bold"), 
                        text_color="black").pack(side="left", padx=10)
            ctk.CTkLabel(headers_frame, text="Customer", width=150, font=("Roboto", 12, "bold"), 
                        text_color="black").pack(side="left", padx=10)
            ctk.CTkLabel(headers_frame, text="Room #", width=80, font=("Roboto", 12, "bold"), 
                        text_color="black").pack(side="left", padx=10)
            ctk.CTkLabel(headers_frame, text="Check-out Date", width=120, font=("Roboto", 12, "bold"), 
                        text_color="black").pack(side="left", padx=10)
            ctk.CTkLabel(headers_frame, text="Days", width=60, font=("Roboto", 12, "bold"), 
                        text_color="black").pack(side="left", padx=10)
            ctk.CTkLabel(headers_frame, text="Total Amount", width=120, font=("Roboto", 12, "bold"), 
                        text_color="black").pack(side="left", padx=10)
            ctk.CTkLabel(headers_frame, text="Actions", width=100, font=("Roboto", 12, "bold"), 
                        text_color="black").pack(side="right", padx=10)
            
            # Scrollable frame for receipts
            scroll_frame = ctk.CTkScrollableFrame(receipts_window, height=400)
            scroll_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
            
            # Display each receipt
            for receipt in receipts:
                self.create_receipt_row(scroll_frame, receipt)
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load receipts: {str(e)}")

    def create_receipt_row(self, parent, receipt):
        """Create a row for receipt list"""
        row = ctk.CTkFrame(parent, fg_color="transparent", height=40)
        row.pack(fill="x", pady=2)
        
        # Define Hover Colors
        hover_color = ["#CFCFCF", "#333333"] 
        default_color = "transparent"

        def on_enter(e):
            row.configure(fg_color=hover_color)
        
        def on_leave(e):
            row.configure(fg_color=default_color)

        row.bind("<Enter>", on_enter)
        row.bind("<Leave>", on_leave)

        # Receipt ID
        l1 = ctk.CTkLabel(row, text=receipt['id'], width=100)
        l1.pack(side="left", padx=10)
        
        # Customer Name
        l2 = ctk.CTkLabel(row, text=receipt['customer_name'], width=150, anchor="w")
        l2.pack(side="left", padx=10)
        
        # Room Number
        l3 = ctk.CTkLabel(row, text=receipt['room_id'], width=80)
        l3.pack(side="left", padx=10)
        
        # Check-out Date (formatted)
        checkout_date = receipt['checkout_date']
        if checkout_date:
            try:
                if isinstance(checkout_date, datetime):
                    date_obj = checkout_date
                else:
                    date_obj = datetime.strptime(str(checkout_date), '%Y-%m-%d %H:%M:%S')
                checkout_display = date_obj.strftime('%b %d, %Y')
            except:
                checkout_display = checkout_date
        else:
            checkout_display = 'N/A'
        
        l4 = ctk.CTkLabel(row, text=checkout_display, width=120)
        l4.pack(side="left", padx=10)
        
        # Days Stayed
        l5 = ctk.CTkLabel(row, text=str(receipt['days_stayed']), width=60)
        l5.pack(side="left", padx=10)
        
        # Total Amount - FIXED: This includes VAT
        l6 = ctk.CTkLabel(row, text=f"₱{float(receipt['total_amount']):,.2f}", width=120)
        l6.pack(side="left", padx=10)
        
        # Action Buttons
        btn_frame = ctk.CTkFrame(row, fg_color="transparent", width=100)
        btn_frame.pack(side="right", padx=10)
        
        ctk.CTkButton(btn_frame, text="View", width=60, height=25,
                     fg_color="#7E57C2", hover_color="#6A45B5",
                     command=lambda r=receipt: self.view_receipt_from_list(r)).pack()
        
        # Bind hover to labels
        for label in [l1, l2, l3, l4, l5, l6]:
            label.bind("<Enter>", on_enter)
            label.bind("<Leave>", on_leave)

    def view_receipt_from_list(self, receipt):
        """View receipt from receipts list"""
        try:
            # Get booking details for additional information
            # First try to get booking by receipt_id
            booking = database.get_booking_by_receipt_id(receipt['id'])
            
            # If not found by receipt_id, try to get by booking_id
            if not booking and receipt.get('booking_id'):
                booking = database.get_booking_by_id(receipt['booking_id'])
            
            # Get room type
            all_rooms = database.fetch_rooms()
            room_type = "Unknown"
            for room in all_rooms:
                if room['room_id'] == receipt['room_id']:
                    room_type = room.get('type', 'Unknown')
                    break
            
            # Prepare receipt data for display
            receipt_data = {
                'booking_id': receipt.get('booking_id', 'N/A'),
                'customer_name': receipt['customer_name'],
                'room_id': receipt['room_id'],
                'room_type': room_type,
                'checkin_date': booking.get('checkin_date', 'N/A') if booking else 'N/A',
                'checkout_date': receipt['checkout_date'],
                'days_stayed': receipt['days_stayed'],
                'price_per_day_with_vat': receipt['total_amount'] / receipt['days_stayed'] if receipt['days_stayed'] > 0 else 0,
                'base_price_per_day': receipt['subtotal'] / receipt['days_stayed'] if receipt['days_stayed'] > 0 else 0,
                'subtotal': receipt['subtotal'],
                'vat_rate': 0.12,  # 12% VAT
                'vat_amount': receipt['vat_amount'],
                'total_price': receipt['total_amount'],
                'processed_by': self.full_name,
                'timestamp': receipt['checkout_date']
            }
            
            # Show receipt
            self.show_receipt(receipt_data)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to view receipt: {str(e)}\n\nError details: {str(e)}")

    def check_expired_reservations(self):
        """Manually check for expired reservations"""
        cancelled_count = database.check_and_cancel_expired_reservations()
        if cancelled_count > 0:
            messagebox.showinfo("Expired Reservations", 
                              f"{cancelled_count} expired reservation(s) have been automatically cancelled.")
            # Refresh the view if we're on history page
            self.show_history()
        else:
            messagebox.showinfo("No Expired Reservations", 
                              "No expired reservations found. All reservations are up to date.")

    def apply_history_date_filter(self):
        """Apply date filter and refresh history"""
        start_date = self.history_start_date_picker.get_date()
        end_date = self.history_end_date_picker.get_date()
        
        if start_date > end_date:
            messagebox.showerror("Error", "Start date cannot be after end date")
            return
        
        # Store the filtered data for export
        self.filtered_history_data = self.get_filtered_history_data(start_date, end_date)
        
        # Update results label
        self.history_results_label.configure(text=f"Showing {len(self.filtered_history_data)} record(s) for selected date range")
        
        # Refresh the view
        self.load_history_table()
        self.load_history_analytics()
        
        # Show success message
        start_str = start_date.strftime("%Y-%m-%d")
        end_str = end_date.strftime("%Y-%m-%d")
        
        if self.filtered_history_data:
            # Calculate completed vs cancelled
            completed = len([h for h in self.filtered_history_data if h.get('status') == 'Completed'])
            cancelled = len([h for h in self.filtered_history_data if h.get('status') in ['Cancelled', 'Cancelled (Auto)', 'Cancelled (Manual)']])
            earnings = sum(float(h.get('price', 0) or 0) for h in self.filtered_history_data if h.get('status') == 'Completed')
            
            messagebox.showinfo("Filter Applied", 
                              f"Successfully filtered history data!\n\n"
                              f"Date Range: {start_str} to {end_str}\n"
                              f"Records Found: {len(self.filtered_history_data)}\n"
                              f"Completed: {completed}\n"
                              f"Cancelled: {cancelled}\n"
                              f"Total Earnings: ₱{earnings:,.2f}")
        else:
            # Show warning if no data found
            messagebox.showwarning("No Data", 
                                 f"No booking history found in the selected date range.\n"
                                 f"Please try a different date range.")

    def clear_history_date_filter(self):
        """Clear date filter and show all data"""
        # Reset to current month
        current_date = datetime.now()
        first_day_of_month = current_date.replace(day=1)
        last_day_of_month = (current_date.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        
        self.history_end_date_picker.set_date(last_day_of_month.date())
        self.history_start_date_picker.set_date(first_day_of_month.date())
        
        # Get filtered data
        self.filtered_history_data = self.get_filtered_history_data(
            self.history_start_date_picker.get_date(),
            self.history_end_date_picker.get_date()
        )
        
        # Clear any search
        self.history_search_var.set("")
        self.history_search_entry.delete(0, "end")
        
        # Update results label
        self.history_results_label.configure(text=f"Showing {len(self.filtered_history_data)} record(s) for selected date range")
        
        # Refresh the view
        self.load_history_table()
        self.load_history_analytics()
        
        # Show success message
        start_str = self.history_start_date_picker.get_date().strftime("%Y-%m-%d")
        end_str = self.history_end_date_picker.get_date().strftime("%Y-%m-%d")
        current_month = current_date.strftime("%B %Y")
        
        if self.filtered_history_data:
            # Calculate completed vs cancelled
            completed = len([h for h in self.filtered_history_data if h.get('status') == 'Completed'])
            cancelled = len([h for h in self.filtered_history_data if h.get('status') in ['Cancelled', 'Cancelled (Auto)', 'Cancelled (Manual)']])
            earnings = sum(float(h.get('price', 0) or 0) for h in self.filtered_history_data if h.get('status') == 'Completed')
            
            messagebox.showinfo("Filter Cleared", 
                              f"Date filter has been cleared.\n\n"
                              f"Showing data for current month ({current_month})\n"
                              f"Date Range: {start_str} to {end_str}\n"
                              f"Total Records: {len(self.filtered_history_data)}\n"
                              f"Completed: {completed}\n"
                              f"Cancelled: {cancelled}\n"
                              f"Total Earnings: ₱{earnings:,.2f}")
        else:
            messagebox.showwarning("No Data", 
                                 "No booking history found in the database.")

    def export_history_to_csv(self):
        """Export filtered history data to CSV file"""
        try:
            # Get filtered data
            if self.filtered_history_data is None or len(self.filtered_history_data) == 0:
                # Get current filtered data
                start_date = self.history_start_date_picker.get_date()
                end_date = self.history_end_date_picker.get_date()
                self.filtered_history_data = self.get_filtered_history_data(start_date, end_date)
            
            if not self.filtered_history_data:
                messagebox.showwarning("No Data", "No data to export in the selected date range")
                return
            
            # Ask for save location
            current_month = datetime.now().strftime('%B_%Y')
            default_filename = f"booking_history_{current_month}.csv"
            file_path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
                initialfile=default_filename
            )
            
            if not file_path:
                return  # User cancelled
            
            # Prepare data for CSV with timestamps and month
            csv_data = []
            for item in self.filtered_history_data:
                days_stayed = item.get('days_stayed', 1)
                price = float(item.get('price', 0) or 0)  # This includes VAT
                
                # Format dates with month names
                checkin_date = item.get('checkin_date', '')
                checkout_date = item.get('checkout_date', '')
                checkin_timestamp = item.get('checkin_timestamp', '')
                checkout_timestamp = item.get('checkout_timestamp', '')
                month_name = item.get('month', '')
                
                if checkin_date:
                    try:
                        if isinstance(checkin_date, datetime):
                            checkin_date_obj = checkin_date
                        elif isinstance(checkin_date, date):
                            checkin_date_obj = datetime.combine(checkin_date, datetime.min.time())
                        else:
                            checkin_date_obj = datetime.strptime(str(checkin_date), '%Y-%m-%d')
                        
                        checkin_display = checkin_date_obj.strftime('%B %d, %Y')
                        if not month_name:
                            month_name = checkin_date_obj.strftime('%B')
                    except:
                        checkin_display = checkin_date
                        month_name = ''
                else:
                    checkin_display = ''
                    month_name = ''
                
                if checkout_date:
                    try:
                        if isinstance(checkout_date, datetime):
                            checkout_date_obj = checkout_date
                        elif isinstance(checkout_date, date):
                            checkout_date_obj = datetime.combine(checkout_date, datetime.min.time())
                        else:
                            checkout_date_obj = datetime.strptime(str(checkout_date), '%Y-%m-%d')
                        checkout_display = checkout_date_obj.strftime('%B %d, %Y')
                    except:
                        checkout_display = checkout_date
                else:
                    checkout_display = ''
                
                csv_data.append({
                    'Booking ID': item.get('id', ''),
                    'Customer Name': item.get('customer_name', ''),
                    'Room Number': item.get('room_id', ''),
                    'Check-In Date': checkin_display,
                    'Check-In Time': checkin_timestamp,
                    'Month': month_name,
                    'Check-Out Date': checkout_display,
                    'Check-Out Time': checkout_timestamp,
                    'Days Stayed': days_stayed,
                    'Total Price': f"₱{price:,.2f}",
                    'Status': item.get('status', 'Completed'),
                    'Has Receipt': 'Yes' if item.get('has_receipt') else 'No'
                })
            
            # Write to CSV
            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                if csv_data:
                    fieldnames = csv_data[0].keys()
                    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                    
                    # Write header
                    writer.writeheader()
                    
                    # Write data rows
                    for row in csv_data:
                        writer.writerow(row)
            
            # Show success message
            start_date = self.history_start_date_picker.get_date().strftime("%Y-%m-%d")
            end_date = self.history_end_date_picker.get_date().strftime("%Y-%m-%d")
            messagebox.showinfo("Export Successful", 
                              f"History data exported successfully!\n\n"
                              f"File: {os.path.basename(file_path)}\n"
                              f"Date Range: {start_date} to {end_date}\n"
                              f"Records Exported: {len(self.filtered_history_data)}\n"
                              f"Saved to: {file_path}")
            
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export data: {str(e)}")

    # ==========================
    # PAGE: REPORTS - UPDATED with CORRECT earnings calculation
    # ==========================
    def show_reports(self):
        self.clear_main()
        self.set_active_button("Reports")
        
        # Title
        ctk.CTkLabel(self.main_area, text="Analytics Dashboard", font=("Roboto", 24)).pack(pady=(20, 10))
        
        # Filter Frame with Date Range Selector
        filter_frame = ctk.CTkFrame(self.main_area, height=60)
        filter_frame.pack(fill="x", padx=20, pady=(0, 10))
        
        ctk.CTkLabel(filter_frame, text="Filter by Date Range:", font=("Roboto", 14)).pack(side="left", padx=(20, 10), pady=10)
        
        # Start Date
        ctk.CTkLabel(filter_frame, text="From:").pack(side="left", padx=(10, 5), pady=10)
        start_date_frame = tk.Frame(filter_frame, bg='#343638', height=30)
        start_date_frame.pack(side="left", padx=5, pady=10)
        
        self.reports_start_date_picker = DateEntry(
            start_date_frame,
            width=15,
            background='#343638',
            foreground='white',
            borderwidth=2,
            date_pattern='yyyy-mm-dd',
            font=('Arial', 11)
        )
        self.reports_start_date_picker.pack()
        
        # End Date
        ctk.CTkLabel(filter_frame, text="To:").pack(side="left", padx=(10, 5), pady=10)
        end_date_frame = tk.Frame(filter_frame, bg='#343638', height=30)
        end_date_frame.pack(side="left", padx=5, pady=10)
        
        self.reports_end_date_picker = DateEntry(
            end_date_frame,
            width=15,
            background='#343638',
            foreground='white',
            borderwidth=2,
            date_pattern='yyyy-mm-dd',
            font=('Arial', 11)
        )
        self.reports_end_date_picker.pack()
        
        # Set default to current month
        current_date = datetime.now()
        first_day_of_month = current_date.replace(day=1)
        last_day_of_month = (current_date.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        
        self.reports_start_date_picker.set_date(first_day_of_month.date())
        self.reports_end_date_picker.set_date(last_day_of_month.date())
        
        # Filter Button
        ctk.CTkButton(filter_frame, text="Apply Filter", width=100,
                     command=self.apply_reports_date_filter).pack(side="left", padx=(20, 10), pady=10)
        
        # Clear Filter Button
        ctk.CTkButton(filter_frame, text="Clear Filter", width=100, fg_color="gray", hover_color="darkgray",
                     command=self.clear_reports_date_filter).pack(side="left", padx=10, pady=10)
        
        # Export Button
        ctk.CTkButton(filter_frame, text="Export to CSV", width=100, fg_color="#2CC985", hover_color="#1EA56A",
                     command=self.export_reports_to_csv).pack(side="right", padx=(10, 20), pady=10)
        
        # Create a frame for the analytics cards
        analytics_frame = ctk.CTkFrame(self.main_area)
        analytics_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Calculate statistics with date filter - FIXED EARNINGS
        filtered_history = self.get_filtered_history_data(
            self.reports_start_date_picker.get_date(),
            self.reports_end_date_picker.get_date()
        )
        rooms = database.fetch_rooms()
        
        # Calculate statistics
        total = len(rooms)
        occ = len([r for r in rooms if r['status'] == "Occupied"])
        res = len([r for r in rooms if r['status'] == "Reserved"])
        avl = total - occ - res
        
        # FIXED: Calculate earnings from completed bookings only - Price includes VAT
        completed_bookings = [h for h in filtered_history if h.get('status') == 'Completed']
        earnings = sum(float(item.get('price', 0) or 0) for item in completed_bookings)  # This includes VAT
        
        # Create grid for cards
        grid = ctk.CTkFrame(analytics_frame, fg_color="transparent")
        grid.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Configure grid columns for equal spacing
        for i in range(4):
            grid.columnconfigure(i, weight=1, uniform="equal")
        
        # Create consistent card function
        def create_card(parent, title, value, color, row, column):
            """Create a consistent card with title and value"""
            card = ctk.CTkFrame(parent, fg_color=color, corner_radius=15, height=180)
            card.grid(row=row, column=column, padx=10, pady=10, sticky="nsew")
            card.grid_propagate(False)
            
            # Make card expandable
            card.columnconfigure(0, weight=1)
            card.rowconfigure(0, weight=1)
            card.rowconfigure(1, weight=1)
            
            # Title
            title_label = ctk.CTkLabel(card, text=title, font=("Roboto", 16, "bold"), 
                                      text_color="white")
            title_label.grid(row=0, column=0, pady=(25, 5), sticky="n")
            
            # Value
            value_label = ctk.CTkLabel(card, text=str(value), font=("Roboto", 32, "bold"), 
                                      text_color="white")
            value_label.grid(row=1, column=0, pady=(5, 25), sticky="n")
            
            return card
        
        # Calculate additional statistics - FIXED
        total_bookings = len(filtered_history)
        completed_count = len(completed_bookings)
        cancelled_count = len([h for h in filtered_history if h.get('status') in ['Cancelled', 'Cancelled (Auto)', 'Cancelled (Manual)']])
        
        # Calculate average stay duration - FIXED: Use days_stayed field
        total_days = 0
        valid_stays = 0
        for item in completed_bookings:
            try:
                days = item.get('days_stayed', 1)
                if days > 0:
                    total_days += days
                    valid_stays += 1
            except:
                continue
        
        avg_stay_duration = total_days / valid_stays if valid_stays > 0 else 0
        
        # Calculate average daily rate - FIXED: Price includes VAT
        total_daily_rates = 0
        daily_rate_count = 0
        for item in completed_bookings:
            try:
                price = float(item.get('price', 0) or 0)  # Includes VAT
                days = item.get('days_stayed', 1)
                if days > 0:
                    daily_rate = price / days
                    total_daily_rates += daily_rate
                    daily_rate_count += 1
            except:
                continue
        
        avg_daily_rate = total_daily_rates / daily_rate_count if daily_rate_count > 0 else 0
        
        # Calculate earnings per booking - FIXED
        avg_earning = earnings / completed_count if completed_count > 0 else 0
        
        # Calculate occupancy rate
        occupancy_rate = (occ / total * 100) if total > 0 else 0
        
        # Row 1: Room Statistics
        create_card(grid, "Total Rooms", total, "#3B8ED0", 0, 0)
        create_card(grid, "Occupied", occ, "#E04F5F", 0, 1)
        create_card(grid, "Reserved", res, "#ECA522", 0, 2)
        create_card(grid, "Available", avl, "#2CC985", 0, 3)
        
        # Row 2: Financial Statistics - FIXED EARNINGS
        create_card(grid, "Total Earnings", f"₱{earnings:,.2f}", "#7E57C2", 1, 0)
        create_card(grid, "Total Bookings", total_bookings, "#FF7043", 1, 1)
        create_card(grid, "Avg. per Booking", f"₱{avg_earning:,.2f}", "#26A69A", 1, 2)
        create_card(grid, "Avg. Daily Rate", f"₱{avg_daily_rate:,.2f}", "#42A5F5", 1, 3)
        
        # Row 3: Performance Statistics
        create_card(grid, "Completed", completed_count, "#2CC985", 2, 0)
        create_card(grid, "Cancelled", cancelled_count, "#E04F5F", 2, 1)
        create_card(grid, "Avg. Stay", f"{avg_stay_duration:.1f} days", "#FF9800", 2, 2)
        create_card(grid, "Occupancy Rate", f"{occupancy_rate:.1f}%", "#9C27B0", 2, 3)
        
        # Display date range information
        date_info_frame = ctk.CTkFrame(analytics_frame, fg_color="transparent")
        date_info_frame.pack(pady=(10, 0))
        
        start_date_str = self.reports_start_date_picker.get_date().strftime("%Y-%m-%d")
        end_date_str = self.reports_end_date_picker.get_date().strftime("%Y-%m-%d")
        current_month = current_date.strftime("%B %Y")
        date_info = f"Showing data for {current_month} ({start_date_str} to {end_date_str})"
        if total_bookings == 0:
            date_info += " - No data in this date range"
        
        ctk.CTkLabel(date_info_frame, text=date_info, font=("Roboto", 12)).pack()

    def apply_reports_date_filter(self):
        """Apply date filter and refresh reports"""
        start_date = self.reports_start_date_picker.get_date()
        end_date = self.reports_end_date_picker.get_date()
        
        if start_date > end_date:
            messagebox.showerror("Error", "Start date cannot be after end date")
            return
        
        # Calculate date range
        date_range = (end_date - start_date).days + 1
        
        # Get filtered data and calculate statistics
        filtered_history = self.get_filtered_history_data(start_date, end_date)
        rooms = database.fetch_rooms()
        total = len(rooms)
        occ = len([r for r in rooms if r['status'] == "Occupied"])
        res = len([r for r in rooms if r['status'] == "Reserved"])
        avl = total - occ - res
        
        # FIXED: Calculate earnings from completed bookings only - Price includes VAT
        completed_bookings = [h for h in filtered_history if h.get('status') == 'Completed']
        earnings = sum(float(item.get('price', 0) or 0) for item in completed_bookings)  # Includes VAT
        
        # Calculate additional statistics
        total_bookings = len(filtered_history)
        completed_count = len(completed_bookings)
        cancelled_count = len([h for h in filtered_history if h.get('status') in ['Cancelled', 'Cancelled (Auto)', 'Cancelled (Manual)']])
        
        # Calculate average stay duration - FIXED: Use days_stayed field
        total_days = 0
        valid_stays = 0
        for item in completed_bookings:
            try:
                days = item.get('days_stayed', 1)
                if days > 0:
                    total_days += days
                    valid_stays += 1
            except:
                continue
        
        avg_stay_duration = total_days / valid_stays if valid_stays > 0 else 0
        
        # Calculate average daily rate - FIXED: Price includes VAT
        total_daily_rates = 0
        daily_rate_count = 0
        for item in completed_bookings:
            try:
                price = float(item.get('price', 0) or 0)  # Includes VAT
                days = item.get('days_stayed', 1)
                if days > 0:
                    daily_rate = price / days
                    total_daily_rates += daily_rate
                    daily_rate_count += 1
            except:
                continue
        
        avg_daily_rate = total_daily_rates / daily_rate_count if daily_rate_count > 0 else 0
        
        # Calculate earnings per booking - FIXED
        avg_earning = earnings / completed_count if completed_count > 0 else 0
        
        # Calculate occupancy rate
        occupancy_rate = (occ / total * 100) if total > 0 else 0
        
        # Show the reports view first
        self.show_reports()
        
        # Show success message with statistics
        start_str = start_date.strftime("%Y-%m-%d")
        end_str = end_date.strftime("%Y-%m-%d")
        
        if filtered_history:
            messagebox.showinfo("Filter Applied", 
                              f"Successfully filtered reports data!\n\n"
                              f"Date Range: {start_str} to {end_str}\n"
                              f"Total Days: {date_range}\n"
                              f"Bookings Found: {total_bookings}\n"
                              f"Completed: {completed_count}\n"
                              f"Cancelled: {cancelled_count}\n"
                              f"Total Earnings: ₱{earnings:,.2f}\n"
                              f"Average per Booking: ₱{avg_earning:,.2f}\n"
                              f"Average Stay: {avg_stay_duration:.1f} days\n"
                              f"Occupancy Rate: {occupancy_rate:.1f}%")
        else:
            # Show warning if no data found
            messagebox.showwarning("No Data", 
                                 f"No booking data found in the selected date range.\n"
                                 f"Please try a different date range.\n\n"
                                 f"Date Range: {start_str} to {end_str}")

    def clear_reports_date_filter(self):
        """Clear date filter and show current month data"""
        # Reset to current month
        current_date = datetime.now()
        first_day_of_month = current_date.replace(day=1)
        last_day_of_month = (current_date.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        
        self.reports_end_date_picker.set_date(last_day_of_month.date())
        self.reports_start_date_picker.set_date(first_day_of_month.date())
        
        # Get filtered data
        filtered_history = self.get_filtered_history_data(
            self.reports_start_date_picker.get_date(),
            self.reports_end_date_picker.get_date()
        )
        
        # Calculate statistics
        rooms = database.fetch_rooms()
        total = len(rooms)
        occ = len([r for r in rooms if r['status'] == "Occupied"])
        res = len([r for r in rooms if r['status'] == "Reserved"])
        avl = total - occ - res
        
        # FIXED: Calculate earnings from completed bookings only - Price includes VAT
        completed_bookings = [h for h in filtered_history if h.get('status') == 'Completed']
        earnings = sum(float(item.get('price', 0) or 0) for item in completed_bookings)  # Includes VAT
        
        # Calculate additional statistics
        total_bookings = len(filtered_history)
        completed_count = len(completed_bookings)
        cancelled_count = len([h for h in filtered_history if h.get('status') in ['Cancelled', 'Cancelled (Auto)', 'Cancelled (Manual)']])
        
        # Calculate average stay duration - FIXED: Use days_stayed field
        total_days = 0
        valid_stays = 0
        for item in completed_bookings:
            try:
                days = item.get('days_stayed', 1)
                if days > 0:
                    total_days += days
                    valid_stays += 1
            except:
                continue
        
        avg_stay_duration = total_days / valid_stays if valid_stays > 0 else 0
        
        # Calculate average daily rate - FIXED: Price includes VAT
        total_daily_rates = 0
        daily_rate_count = 0
        for item in completed_bookings:
            try:
                price = float(item.get('price', 0) or 0)  # Includes VAT
                days = item.get('days_stayed', 1)
                if days > 0:
                    daily_rate = price / days
                    total_daily_rates += daily_rate
                    daily_rate_count += 1
            except:
                continue
        
        avg_daily_rate = total_daily_rates / daily_rate_count if daily_rate_count > 0 else 0
        
        # Calculate earnings per booking - FIXED
        avg_earning = earnings / completed_count if completed_count > 0 else 0
        
        # Calculate occupancy rate
        occupancy_rate = (occ / total * 100) if total > 0 else 0
        
        # Show the reports view first
        self.show_reports()
        
        # Show success message
        start_str = self.reports_start_date_picker.get_date().strftime("%Y-%m-%d")
        end_str = self.reports_end_date_picker.get_date().strftime("%Y-%m-%d")
        current_month = current_date.strftime("%B %Y")
        
        if filtered_history:
            messagebox.showinfo("Filter Cleared", 
                              f"Date filter has been cleared.\n\n"
                              f"Showing data for {current_month}\n"
                              f"Date Range: {start_str} to {end_str}\n"
                              f"Total Bookings: {total_bookings}\n"
                              f"Completed: {completed_count}\n"
                              f"Cancelled: {cancelled_count}\n"
                              f"Total Earnings: ₱{earnings:,.2f}\n"
                              f"Average per Booking: ₱{avg_earning:,.2f}\n"
                              f"Average Stay: {avg_stay_duration:.1f} days\n"
                              f"Occupancy Rate: {occupancy_rate:.1f}%")
        else:
            messagebox.showwarning("No Data", 
                                 f"No booking data found for {current_month}.")

    def export_reports_to_csv(self):
        """Export filtered reports data to CSV file"""
        try:
            # Get filtered data
            start_date = self.reports_start_date_picker.get_date()
            end_date = self.reports_end_date_picker.get_date()
            filtered_history = self.get_filtered_history_data(start_date, end_date)
            
            if not filtered_history:
                messagebox.showwarning("No Data", "No data to export in the selected date range")
                return
            
            # Ask for save location
            current_month = datetime.now().strftime('%B_%Y')
            default_filename = f"hotel_report_{current_month}.csv"
            file_path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
                initialfile=default_filename
            )
            
            if not file_path:
                return  # User cancelled
            
            # Prepare data for CSV - include summary statistics
            csv_data = []
            
            # Add summary section
            rooms = database.fetch_rooms()
            total = len(rooms)
            occ = len([r for r in rooms if r['status'] == "Occupied"])
            res = len([r for r in rooms if r['status'] == "Reserved"])
            avl = total - occ - res
            
            # FIXED: Calculate earnings from completed bookings only - Price includes VAT
            completed_bookings = [h for h in filtered_history if h.get('status') == 'Completed']
            earnings = sum(float(item.get('price', 0) or 0) for item in completed_bookings)  # Includes VAT
            
            total_bookings = len(filtered_history)
            completed_count = len(completed_bookings)
            cancelled_count = len([h for h in filtered_history if h.get('status') in ['Cancelled', 'Cancelled (Auto)', 'Cancelled (Manual)']])
            
            # Calculate average stay duration - FIXED: Use days_stayed field
            total_days = 0
            valid_stays = 0
            for item in completed_bookings:
                try:
                    days = item.get('days_stayed', 1)
                    if days > 0:
                        total_days += days
                        valid_stays += 1
                except:
                    continue
            
            avg_stay_duration = total_days / valid_stays if valid_stays > 0 else 0
            
            # Calculate average daily rate - FIXED: Price includes VAT
            total_daily_rates = 0
            daily_rate_count = 0
            for item in completed_bookings:
                try:
                    price = float(item.get('price', 0) or 0)  # Includes VAT
                    days = item.get('days_stayed', 1)
                    if days > 0:
                        daily_rate = price / days
                        total_daily_rates += daily_rate
                        daily_rate_count += 1
                except:
                    continue
            
            avg_daily_rate = total_daily_rates / daily_rate_count if daily_rate_count > 0 else 0
            avg_earning = earnings / completed_count if completed_count > 0 else 0
            occupancy_rate = (occ / total * 100) if total > 0 else 0
            
            # Format dates with month names
            start_str = start_date.strftime("%B %d, %Y")
            end_str = end_date.strftime("%B %d, %Y")
            current_month = datetime.now().strftime("%B %Y")
            
            csv_data.append({'Category': 'HOTEL MANAGEMENT SYSTEM REPORT', 'Value': '', 'Details': ''})
            csv_data.append({'Category': 'Report Period', 'Value': current_month, 'Details': f'{start_str} to {end_str}'})
            csv_data.append({'Category': '', 'Value': '', 'Details': ''})
            csv_data.append({'Category': 'ROOM STATISTICS', 'Value': '', 'Details': ''})
            csv_data.append({'Category': 'Total Rooms', 'Value': total, 'Details': ''})
            csv_data.append({'Category': 'Occupied Rooms', 'Value': occ, 'Details': ''})
            csv_data.append({'Category': 'Reserved Rooms', 'Value': res, 'Details': ''})
            csv_data.append({'Category': 'Available Rooms', 'Value': avl, 'Details': ''})
            csv_data.append({'Category': 'Occupancy Rate', 'Value': f'{occupancy_rate:.1f}%', 'Details': ''})
            csv_data.append({'Category': '', 'Value': '', 'Details': ''})
            csv_data.append({'Category': 'BOOKING STATISTICS', 'Value': '', 'Details': ''})
            csv_data.append({'Category': 'Total Bookings', 'Value': total_bookings, 'Details': ''})
            csv_data.append({'Category': 'Completed Bookings', 'Value': completed_count, 'Details': ''})
            csv_data.append({'Category': 'Cancelled Bookings', 'Value': cancelled_count, 'Details': ''})
            csv_data.append({'Category': 'Average Stay Duration', 'Value': f'{avg_stay_duration:.1f} days', 'Details': ''})
            csv_data.append({'Category': '', 'Value': '', 'Details': ''})
            csv_data.append({'Category': 'FINANCIAL STATISTICS', 'Value': '', 'Details': ''})
            csv_data.append({'Category': 'Total Earnings', 'Value': f'₱{earnings:,.2f}', 'Details': ''})
            csv_data.append({'Category': 'Average per Booking', 'Value': f'₱{avg_earning:,.2f}', 'Details': ''})
            csv_data.append({'Category': 'Average Daily Rate', 'Value': f'₱{avg_daily_rate:,.2f}', 'Details': ''})
            csv_data.append({'Category': '', 'Value': '', 'Details': ''})
            csv_data.append({'Category': 'DETAILED BOOKING DATA', 'Value': '', 'Details': ''})
            
            # Add detailed booking data with timestamps and month
            for item in filtered_history:
                days_stayed = item.get('days_stayed', 1)
                price = float(item.get('price', 0) or 0)  # Includes VAT
                
                checkin_date = item.get('checkin_date', '')
                checkout_date = item.get('checkout_date', '')
                month_name = item.get('month', '')
                
                # Format dates with month names
                if checkin_date:
                    try:
                        if isinstance(checkin_date, datetime):
                            checkin_date_obj = checkin_date
                        elif isinstance(checkin_date, date):
                            checkin_date_obj = datetime.combine(checkin_date, datetime.min.time())
                        else:
                            checkin_date_obj = datetime.strptime(str(checkin_date), '%Y-%m-%d')
                        checkin_display = checkin_date_obj.strftime('%B %d, %Y')
                        if not month_name:
                            month_name = checkin_date_obj.strftime('%B')
                    except:
                        checkin_display = checkin_date
                else:
                    checkin_display = ''
                
                if checkout_date:
                    try:
                        if isinstance(checkout_date, datetime):
                            checkout_date_obj = checkout_date
                        elif isinstance(checkout_date, date):
                            checkout_date_obj = datetime.combine(checkout_date, datetime.min.time())
                        else:
                            checkout_date_obj = datetime.strptime(str(checkout_date), '%Y-%m-%d')
                        checkout_display = checkout_date_obj.strftime('%B %d, %Y')
                    except:
                        checkout_display = checkout_date
                else:
                    checkout_display = ''
                
                csv_data.append({
                    'Category': 'Booking',
                    'Value': f"Customer: {item.get('customer_name', '')}",
                    'Details': f"Room: {item.get('room_id', '')}, Month: {month_name}, Check-in: {checkin_display}, Check-out: {checkout_display}, Days: {days_stayed}, Total: ₱{price:,.2f}, Status: {item.get('status', '')}, Has Receipt: {'Yes' if item.get('has_receipt') else 'No'}"
                })
            
            # Write to CSV
            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = ['Category', 'Value', 'Details']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                # Write header
                writer.writeheader()
                
                # Write data rows
                for row in csv_data:
                    writer.writerow(row)
            
            # Show success message
            messagebox.showinfo("Export Successful", 
                              f"Report data exported successfully!\n\n"
                              f"File: {os.path.basename(file_path)}\n"
                              f"Month: {current_month}\n"
                              f"Date Range: {start_str} to {end_str}\n"
                              f"Records Exported: {len(filtered_history)}\n"
                              f"Total Earnings: ₱{earnings:,.2f}\n"
                              f"Saved to: {file_path}")
            
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export data: {str(e)}")

    # ==========================
    # PAGE: SETTINGS - UPDATED WITH EDITABLE USERNAME
    # ==========================
    def show_settings(self):
        self.clear_main()
        self.set_active_button("Settings")
        
        ctk.CTkLabel(self.main_area, text="Account Settings", font=("Roboto", 24)).pack(pady=20)
        
        # Get current user information - handle None case
        user_info = database.get_user_info(self.user_id)
        if not user_info:
            user_info = {}  # Ensure it's always a dictionary
        
        # Main settings frame
        settings_frame = ctk.CTkFrame(self.main_area)
        settings_frame.pack(fill="both", expand=True, padx=30, pady=20)
        
        # Tabview for different settings categories
        settings_tabview = ctk.CTkTabview(settings_frame)
        settings_tabview.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Personal Information Tab
        tab_personal = settings_tabview.add("Personal Info")
        
        # Profile Section
        profile_frame = ctk.CTkFrame(tab_personal)
        profile_frame.pack(fill="x", padx=20, pady=20)
        
        ctk.CTkLabel(profile_frame, text="Profile Information", font=("Roboto", 18, "bold")).pack(anchor="w", pady=(0, 15))
        
        # Username (editable now)
        ctk.CTkLabel(profile_frame, text="Username:", anchor="w").pack(fill="x", padx=10, pady=5)
        self.settings_username = ctk.CTkEntry(profile_frame, placeholder_text="Username")
        self.settings_username.pack(fill="x", padx=10, pady=5)
        self.settings_username.insert(0, user_info.get('username', self.username))
        # No readonly state - editable
        
        # Full Name - Only letters and spaces allowed
        ctk.CTkLabel(profile_frame, text="Full Name:", anchor="w").pack(fill="x", padx=10, pady=5)
        self.settings_fullname = ctk.CTkEntry(profile_frame, placeholder_text="Full Name")
        self.settings_fullname.pack(fill="x", padx=10, pady=5)
        self.settings_fullname.insert(0, user_info.get('full_name', ''))
        # Add validation for full name (only letters and spaces)
        def validate_full_name(char):
            return char.isalpha() or char.isspace() or char == ""
        self.settings_fullname.configure(validate="key")
        self.settings_fullname.configure(validatecommand=(self.register(validate_full_name), '%S'))
        
        # Email
        ctk.CTkLabel(profile_frame, text="Email Address:", anchor="w").pack(fill="x", padx=10, pady=5)
        self.settings_email = ctk.CTkEntry(profile_frame, placeholder_text="Email")
        self.settings_email.pack(fill="x", padx=10, pady=5)
        self.settings_email.insert(0, user_info.get('email', ''))
        
        # Phone - Only numbers allowed
        ctk.CTkLabel(profile_frame, text="Phone Number:", anchor="w").pack(fill="x", padx=10, pady=5)
        self.settings_phone = ctk.CTkEntry(profile_frame, placeholder_text="Phone")
        self.settings_phone.pack(fill="x", padx=10, pady=5)
        self.settings_phone.insert(0, user_info.get('phone', ''))
        # Add validation for phone (only numbers)
        def validate_phone(char):
            return char.isdigit() or char == "" or char in ['+', '-', ' ', '(', ')']
        self.settings_phone.configure(validate="key")
        self.settings_phone.configure(validatecommand=(self.register(validate_phone), '%S'))
        
        # Address
        ctk.CTkLabel(profile_frame, text="Address:", anchor="w").pack(fill="x", padx=10, pady=5)
        self.settings_address = ctk.CTkTextbox(profile_frame, height=80)
        self.settings_address.pack(fill="x", padx=10, pady=5)
        # FIXED: Handle None address properly
        address_text = user_info.get('address', '')
        if address_text is None:
            address_text = ''
        self.settings_address.insert("1.0", address_text)
        
        # Personal Info Buttons Frame
        personal_btn_frame = ctk.CTkFrame(profile_frame, fg_color="transparent")
        personal_btn_frame.pack(pady=20)
        
        # Update Button for Personal Info
        ctk.CTkButton(personal_btn_frame, text="Update", fg_color="green", hover_color="darkgreen",
                      width=120, command=self.save_personal_info).pack(side="left", padx=10)
        
        # Cancel Button for Personal Info
        ctk.CTkButton(personal_btn_frame, text="Cancel", fg_color="gray", hover_color="darkgray",
                      width=120, command=self.cancel_personal_info).pack(side="left", padx=10)
        
        # Security Tab
        tab_security = settings_tabview.add("Security")
        
        security_frame = ctk.CTkFrame(tab_security)
        security_frame.pack(fill="x", padx=20, pady=20)
        
        ctk.CTkLabel(security_frame, text="Change Password", font=("Roboto", 18, "bold")).pack(anchor="w", pady=(0, 15))
        
        # Current Password
        ctk.CTkLabel(security_frame, text="Current Password:", anchor="w").pack(fill="x", padx=10, pady=5)
        self.current_password = ctk.CTkEntry(security_frame, placeholder_text="Current Password", show="•")
        self.current_password.pack(fill="x", padx=10, pady=5)
        
        # Show Password Checkbox for Current Password
        self.show_current_pass_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(security_frame, text="Show Current Password", variable=self.show_current_pass_var,
                        command=self.toggle_current_password).pack(anchor="w", padx=10, pady=(0, 10))
        
        # New Password
        ctk.CTkLabel(security_frame, text="New Password:", anchor="w").pack(fill="x", padx=10, pady=5)
        self.new_password = ctk.CTkEntry(security_frame, placeholder_text="New Password", show="•")
        self.new_password.pack(fill="x", padx=10, pady=5)
        
        # Show Password Checkbox for New Password
        self.show_new_pass_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(security_frame, text="Show New Password", variable=self.show_new_pass_var,
                        command=self.toggle_new_password).pack(anchor="w", padx=10, pady=(0, 10))
        
        # Confirm New Password
        ctk.CTkLabel(security_frame, text="Confirm New Password:", anchor="w").pack(fill="x", padx=10, pady=5)
        self.confirm_password = ctk.CTkEntry(security_frame, placeholder_text="Confirm New Password", show="•")
        self.confirm_password.pack(fill="x", padx=10, pady=5)
        
        # Show Password Checkbox for Confirm Password
        self.show_confirm_pass_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(security_frame, text="Show Confirm Password", variable=self.show_confirm_pass_var,
                        command=self.toggle_confirm_password).pack(anchor="w", padx=10, pady=(0, 15))
        
        # Password requirements label
        ctk.CTkLabel(security_frame, text="Password must be at least 6 characters long", 
                     text_color="gray", font=("Roboto", 11)).pack(anchor="w", padx=10, pady=(5, 15))
        
        # Security Buttons Frame
        security_btn_frame = ctk.CTkFrame(security_frame, fg_color="transparent")
        security_btn_frame.pack(pady=10)
        
        # Update Button for Password
        ctk.CTkButton(security_btn_frame, text="Update Password", fg_color="#ECA522", hover_color="#D48F1A",
                      width=120, command=self.change_password).pack(side="left", padx=10)
        
        # Cancel Button for Password
        ctk.CTkButton(security_btn_frame, text="Cancel", fg_color="gray", hover_color="darkgray",
                      width=120, command=self.cancel_password_change).pack(side="left", padx=10)
        
        # Preferences Tab
        tab_preferences = settings_tabview.add("Preferences")
        
        preferences_frame = ctk.CTkFrame(tab_preferences)
        preferences_frame.pack(fill="x", padx=20, pady=20)
        
        ctk.CTkLabel(preferences_frame, text="User Preferences", font=("Roboto", 18, "bold")).pack(anchor="w", pady=(0, 15))
        
        # Notification preferences
        self.notify_email = ctk.CTkSwitch(preferences_frame, text="Email Notifications")
        self.notify_email.pack(anchor="w", padx=10, pady=10)
        notify_email_val = user_info.get('notify_email', 1)
        if notify_email_val:
            self.notify_email.select()
        else:
            self.notify_email.deselect()
        
        self.notify_sms = ctk.CTkSwitch(preferences_frame, text="SMS Notifications")
        self.notify_sms.pack(anchor="w", padx=10, pady=10)
        notify_sms_val = user_info.get('notify_sms', 0)
        if notify_sms_val:
            self.notify_sms.select()
        else:
            self.notify_sms.deselect()
        
        # Default view preference - FIXED: Match actual dashboard views
        ctk.CTkLabel(preferences_frame, text="Default Dashboard View:", anchor="w").pack(fill="x", padx=10, pady=(20, 5))
        
        # Create list of available views based on user role
        default_views = ["Front Desk", "History"]
        if self.role == "admin":
            default_views.extend(["Reports", "Rooms", "Users"])  # Fixed to match actual sidebar button names
        
        # Get current default view from database
        default_view_value = user_info.get('default_view', 'Front Desk')
        if default_view_value is None:
            default_view_value = 'Front Desk'
        
        # Ensure the value is in the list of available views
        if default_view_value not in default_views:
            default_view_value = 'Front Desk'
            
        self.default_view_var = ctk.StringVar(value=default_view_value)
        default_view_menu = ctk.CTkOptionMenu(preferences_frame, variable=self.default_view_var, values=default_views)
        default_view_menu.pack(fill="x", padx=10, pady=5)
        
        # Preferences Buttons Frame
        preferences_btn_frame = ctk.CTkFrame(preferences_frame, fg_color="transparent")
        preferences_btn_frame.pack(pady=20)
        
        # Save Preferences Button
        ctk.CTkButton(preferences_btn_frame, text="Save Preferences", fg_color="#3B8ED0", hover_color="#36719D",
                      width=120, command=self.save_preferences).pack(side="left", padx=10)
        
        # Cancel Preferences Button
        ctk.CTkButton(preferences_btn_frame, text="Cancel", fg_color="gray", hover_color="darkgray",
                      width=120, command=self.cancel_preferences).pack(side="left", padx=10)

    # Password toggle methods
    def toggle_current_password(self):
        if self.show_current_pass_var.get():
            self.current_password.configure(show="")
        else:
            self.current_password.configure(show="•")
    
    def toggle_new_password(self):
        if self.show_new_pass_var.get():
            self.new_password.configure(show="")
        else:
            self.new_password.configure(show="•")
    
    def toggle_confirm_password(self):
        if self.show_confirm_pass_var.get():
            self.confirm_password.configure(show="")
        else:
            self.confirm_password.configure(show="•")

    def save_personal_info(self):
        """Save personal information to database"""
        username = self.settings_username.get().strip()
        full_name = self.settings_fullname.get().strip()
        email = self.settings_email.get().strip()
        phone = self.settings_phone.get().strip()
        address = self.settings_address.get("1.0", "end-1c").strip()
        
        if not username:
            messagebox.showerror("Error", "Username is required!")
            return
            
        if not full_name:
            messagebox.showerror("Error", "Full name is required!")
            return
            
        if not email:
            messagebox.showerror("Error", "Email is required!")
            return
        
        # Basic email validation
        if '@' not in email or '.' not in email:
            messagebox.showerror("Error", "Please enter a valid email address!")
            return
        
        # Validate full name (letters and spaces only)
        if not re.match(r'^[A-Za-z\s]+$', full_name):
            messagebox.showerror("Error", "Full name must contain only letters and spaces!")
            self.settings_fullname.focus_set()
            return
        
        # Validate phone (basic format check)
        if phone and not re.match(r'^[\d\s\+\-\(\)]+$', phone):
            messagebox.showerror("Error", "Please enter a valid phone number (digits, +, -, (), and spaces only)!")
            self.settings_phone.focus_set()
            return
        
        # First update username if changed
        current_user_info = database.get_user_info(self.user_id)
        current_username = current_user_info.get('username', '')
        
        if username != current_username:
            if not database.update_username(self.user_id, username):
                messagebox.showerror("Error", "Username already exists. Please choose a different username.")
                return
        
        # Then update other user info
        if database.update_user_info(self.user_id, full_name, email, phone, address):
            messagebox.showinfo("Success", "Personal information updated successfully!")
            # Update username and full name in dashboard
            self.username = username
            self.full_name = full_name
            
            # Update sidebar label
            for widget in self.sidebar.winfo_children():
                if isinstance(widget, ctk.CTkLabel) and "User:" in widget.cget("text"):
                    widget.configure(text=f"User: {self.full_name} ({self.username})")
                    break
            # Refresh the settings page
            self.show_settings()
        else:
            messagebox.showerror("Error", "Failed to update personal information. Please try again.")

    def cancel_personal_info(self):
        """Cancel personal information changes and refresh"""
        if messagebox.askyesno("Cancel", "Are you sure you want to cancel? All unsaved changes will be lost."):
            self.show_settings()

    def change_password(self):
        """Change user password"""
        current_pw = self.current_password.get()
        new_pw = self.new_password.get()
        confirm_pw = self.confirm_password.get()
        
        if not current_pw or not new_pw or not confirm_pw:
            messagebox.showerror("Error", "All password fields are required!")
            return
            
        if new_pw != confirm_pw:
            messagebox.showerror("Error", "New passwords do not match!")
            return
            
        if len(new_pw) < 6:
            messagebox.showerror("Error", "Password must be at least 6 characters long!")
            return
            
        if database.change_user_password(self.user_id, current_pw, new_pw):
            messagebox.showinfo("Success", "Password changed successfully!")
            # Clear password fields
            self.current_password.delete(0, "end")
            self.new_password.delete(0, "end")
            self.confirm_password.delete(0, "end")
            # Reset show password checkboxes
            self.show_current_pass_var.set(False)
            self.show_new_pass_var.set(False)
            self.show_confirm_pass_var.set(False)
            # Reset password visibility
            self.current_password.configure(show="•")
            self.new_password.configure(show="•")
            self.confirm_password.configure(show="•")
        else:
            messagebox.showerror("Error", "Failed to change password. Please check your current password.")

    def cancel_password_change(self):
        """Cancel password change and clear fields"""
        if messagebox.askyesno("Cancel", "Are you sure you want to cancel password change?"):
            self.current_password.delete(0, "end")
            self.new_password.delete(0, "end")
            self.confirm_password.delete(0, "end")
            # Reset show password checkboxes
            self.show_current_pass_var.set(False)
            self.show_new_pass_var.set(False)
            self.show_confirm_pass_var.set(False)
            # Reset password visibility
            self.current_password.configure(show="•")
            self.new_password.configure(show="•")
            self.confirm_password.configure(show="•")

    def save_preferences(self):
        """Save user preferences to database"""
        notify_email = 1 if self.notify_email.get() == 1 else 0
        notify_sms = 1 if self.notify_sms.get() == 1 else 0
        default_view = self.default_view_var.get()
        
        if database.update_user_preferences(self.user_id, notify_email, notify_sms, default_view):
            messagebox.showinfo("Success", "Preferences saved successfully!\nDefault view will take effect on next login.")
            # Update local default view
            self.default_view = default_view
        else:
            messagebox.showerror("Error", "Failed to save preferences. Please try again.")

    def cancel_preferences(self):
        """Cancel preference changes"""
        if messagebox.askyesno("Cancel", "Are you sure you want to cancel preference changes?"):
            self.show_settings()