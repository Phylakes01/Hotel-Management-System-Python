import customtkinter as ctk
from tkinter import messagebox
from auth_ui import AuthApp
from dashboard_ui import HotelDashboard
import session_manager

# Config
ctk.set_appearance_mode("Light")  # Modes: "System" (default), "Dark", "Light"
ctk.set_default_color_theme("blue") # Themes: "blue" (default), "dark-blue", "green"
class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Hotel Management System")
        
        # Get screen information (optional - for logging/debugging)
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        print(f"Screen resolution: {screen_width}x{screen_height}")
        
        # BEST OPTION: Maximized window with window controls
        self.state('zoomed')  # Fills screen, shows title bar
        
        # Prevent resizing (both width and height)
        self.resizable(False, False)
        
        # Center the window on screen (optional - not needed for zoomed)
        # self.center_window()
        
        # Handle window closing
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Check for existing session
        session = session_manager.load_session()
        if session:
            print(f"Restoring session for {session['username']}")
            self.show_dashboard(session['user_id'], session['role'], session['username'])
        else:
            self.show_auth()
    
    def center_window(self):
        """Center the window on screen (not needed when zoomed)"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')
    
    def show_auth(self):
        self.clear_window()
        self.auth_screen = AuthApp(self, self.on_login_success)

    def on_login_success(self, user_id, role, username):
        session_manager.save_session(user_id, username, role)
        self.show_dashboard(user_id, role, username)

    def show_dashboard(self, user_id, role, username):
        self.clear_window()
        self.dashboard = HotelDashboard(
            self, 
            role, 
            self.logout,
            user_id,
            username
        )

    def logout(self):
        session_manager.clear_session()
        self.show_auth()

    def clear_window(self):
        for widget in self.winfo_children():
            widget.destroy()

    def on_closing(self):
        """Validation when clicking the X button"""
        if messagebox.askyesno("Exit", "Do you really want to close the application?"):
            self.destroy()

if __name__ == "__main__":
    app = App()
    app.mainloop()