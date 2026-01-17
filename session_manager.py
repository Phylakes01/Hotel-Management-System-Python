import json
import os

SESSION_FILE = "session.json"

def save_session(user_id, username, role):
    """Save login session to file"""
    session_data = {
        'user_id': user_id,
        'username': username,
        'role': role
    }
    
    try:
        with open(SESSION_FILE, 'w') as f:
            json.dump(session_data, f)
        return True
    except Exception as e:
        print(f"Error saving session: {e}")
        return False

def load_session():
    """Load session from file if exists"""
    if not os.path.exists(SESSION_FILE):
        return None
    
    try:
        with open(SESSION_FILE, 'r') as f:
            session_data = json.load(f)
        
        # Ensure all required fields exist
        if all(key in session_data for key in ['user_id', 'username', 'role']):
            return session_data
        else:
            clear_session()  # Clear invalid session
            return None
    except Exception as e:
        print(f"Error loading session: {e}")
        clear_session()
        return None

def clear_session():
    """Clear the saved session"""
    try:
        if os.path.exists(SESSION_FILE):
            os.remove(SESSION_FILE)
        return True
    except Exception as e:
        print(f"Error clearing session: {e}")
        return False

def get_current_user():
    """Get current user information from session"""
    session = load_session()
    if session:
        return {
            'id': session.get('user_id'),
            'username': session.get('username'),
            'role': session.get('role')
        }
    return None