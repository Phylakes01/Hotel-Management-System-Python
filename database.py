import mysql.connector
from tkinter import messagebox
from datetime import datetime, timedelta, timezone, date
import pytz
import math
import traceback

# ==========================================
# CONFIGURATION
# ==========================================
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'hotel_db'
}

# Manila timezone (UTC+8)
MANILA_TZ = pytz.timezone('Asia/Manila')

def get_manila_time():
    """Get current time in Manila timezone"""
    utc_now = datetime.now(timezone.utc)
    manila_time = utc_now.astimezone(MANILA_TZ)
    return manila_time

def get_manila_time_naive():
    """Get Manila time as a naive datetime (without timezone info) for database compatibility"""
    utc_now = datetime.now(timezone.utc)
    manila_time = utc_now.astimezone(MANILA_TZ)
    # Convert to naive datetime by stripping timezone info
    return manila_time.replace(tzinfo=None)

def parse_to_manila_time(date_str, is_datetime=False):
    """Parse a date string to Manila timezone"""
    if is_datetime:
        naive_dt = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
        return MANILA_TZ.localize(naive_dt)
    else:
        naive_dt = datetime.strptime(date_str, '%Y-%m-%d')
        return MANILA_TZ.localize(naive_dt).replace(hour=0, minute=0, second=0)

def format_manila_time(dt, date_only=False):
    """Format Manila time to string"""
    if date_only:
        return dt.strftime('%Y-%m-%d')
    return dt.strftime('%Y-%m-%d %H:%M:%S')

def get_connection():
    """Establishes connection to MySQL database"""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except mysql.connector.Error as err:
        print(f"Database connection error: {err}")
        return None

def test_connection():
    """Test database connection"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            return True
        except:
            return False
        finally:
            conn.close()
    return False

# ==========================================
# AUTHENTICATION
# ==========================================
def login_user(username, password):
    """Login using username (keep for backward compatibility)"""
    return login_user_with_username_or_email(username, password)

def login_user_with_username_or_email(identifier, password):
    """Login using either username or email"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT id, username, role, email 
                FROM users 
                WHERE (username=%s OR email=%s) AND password=%s
            """, (identifier, identifier, password))
            result = cursor.fetchone()
            return result if result else None
        except mysql.connector.Error as e:
            print(f"Login error: {e}")
            return None
        finally:
            conn.close()
    return None

def register_user(username, password, role, email=None):
    conn = get_connection()
    if conn:
        cursor = conn.cursor()
        try:
            # First check if username already exists
            cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
            if cursor.fetchone():
                return False, "Username already exists"
            
            # Check if email already exists (if provided)
            if email:
                cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
                if cursor.fetchone():
                    return False, "Email already registered"
            
            # Insert new user
            if email:
                cursor.execute("""
                    INSERT INTO users (username, password, role, email) 
                    VALUES (%s, %s, %s, %s)
                """, (username, password, role, email))
            else:
                cursor.execute("""
                    INSERT INTO users (username, password, role) 
                    VALUES (%s, %s, %s)
                """, (username, password, role))
            
            conn.commit()
            return True, "Registration successful"
        except mysql.connector.IntegrityError as e:
            print(f"Integrity error: {e}")
            return False, "Username or email already exists"
        except mysql.connector.Error as e:
            print(f"Registration error: {e}")
            return False, f"Database error: {e}"
        finally:
            conn.close()
    return False, "Could not connect to database"

def email_exists(email):
    """Check if email exists in database"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            exists = cursor.fetchone() is not None
            return exists
        except mysql.connector.Error as e:
            print(f"Error checking email: {e}")
            return False
        finally:
            conn.close()
    return False

def update_password_by_email(email, new_password):
    """Update password using email address"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE users 
                SET password = %s 
                WHERE email = %s
            """, (new_password, email))
            conn.commit()
            success = cursor.rowcount > 0
            return success
        except mysql.connector.Error as e:
            print(f"Error updating password: {e}")
            return False
        finally:
            conn.close()
    return False

def update_user_table_for_email():
    """Update users table to include email column and make it UNIQUE"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            
            # Check if email column exists
            cursor.execute("""
                SELECT COLUMN_NAME 
                FROM INFORMATION_SCHEMA.COLUMNS 
                WHERE TABLE_SCHEMA = %s 
                AND TABLE_NAME = 'users' 
                AND COLUMN_NAME = 'email'
            """, (DB_CONFIG['database'],))
            
            email_column_exists = cursor.fetchone() is not None
            
            if not email_column_exists:
                # Add email column
                cursor.execute("ALTER TABLE users ADD COLUMN email VARCHAR(100) UNIQUE DEFAULT ''")
                print("Added email column to users table")
            
            conn.commit()
            return True
        except mysql.connector.Error as e:
            print(f"Error updating users table: {e}")
            return False
        finally:
            conn.close()
    return False

# ==========================================
# NEW FUNCTION: UPDATE USERNAME
# ==========================================
def update_username(user_id, new_username):
    """Update username for a user"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            
            # Check if new username already exists
            cursor.execute("SELECT id FROM users WHERE username = %s AND id != %s", (new_username, user_id))
            if cursor.fetchone():
                return False  # Username already in use by another user
            
            cursor.execute("""
                UPDATE users 
                SET username = %s
                WHERE id = %s
            """, (new_username, user_id))
            
            conn.commit()
            return True
        except mysql.connector.Error as e:
            print(f"Error updating username: {e}")
            return False
        finally:
            conn.close()
    return False

# ==========================================
# RECEIPT MANAGEMENT FUNCTIONS - FIXED
# ==========================================

def create_receipts_table():
    """Create receipts table if it doesn't exist"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS receipts (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    booking_id INT NOT NULL,
                    customer_name VARCHAR(100) NOT NULL,
                    room_id VARCHAR(10) NOT NULL,
                    days_stayed INT DEFAULT 1,
                    subtotal DECIMAL(10,2) DEFAULT 0,
                    vat_amount DECIMAL(10,2) DEFAULT 0,
                    total_amount DECIMAL(10,2) DEFAULT 0,
                    checkout_date DATETIME NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
            print("Receipts table created/verified successfully")
            return True
        except mysql.connector.Error as e:
            print(f"Error creating receipts table: {e}")
            return False
        finally:
            conn.close()
    return False

def save_receipt(booking_id, customer_name, room_id, days_stayed, subtotal, vat_amount, total_amount, checkout_date):
    """Save receipt information to database - FIXED VERSION"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            
            # Insert new receipt
            cursor.execute("""
                INSERT INTO receipts (booking_id, customer_name, room_id, days_stayed, 
                                   subtotal, vat_amount, total_amount, checkout_date)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (booking_id, customer_name, room_id, days_stayed, subtotal, vat_amount, total_amount, checkout_date))
            
            conn.commit()
            return True
        except mysql.connector.Error as e:
            print(f"Error saving receipt: {e}")
            return False
        finally:
            conn.close()
    return False

def get_receipt_by_booking_id(booking_id):
    """Get receipt by booking ID"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT * FROM receipts WHERE booking_id = %s ORDER BY id DESC LIMIT 1
            """, (booking_id,))
            receipt = cursor.fetchone()
            return receipt
        except mysql.connector.Error as e:
            print(f"Error getting receipt by booking ID: {e}")
            return None
        finally:
            conn.close()
    return None

def get_receipt_by_id(receipt_id):
    """Get receipt by receipt ID"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM receipts WHERE id = %s", (receipt_id,))
            receipt = cursor.fetchone()
            return receipt
        except mysql.connector.Error as e:
            print(f"Error getting receipt by ID: {e}")
            return None
        finally:
            conn.close()
    return None

def get_all_receipts():
    """Get all receipts from database"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT * FROM receipts 
                ORDER BY checkout_date DESC, id DESC
            """)
            receipts = cursor.fetchall()
            return receipts
        except mysql.connector.Error as e:
            print(f"Error getting all receipts: {e}")
            return []
        finally:
            conn.close()
    return []

def get_booking_by_id(booking_id):
    """Get booking details by ID"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT * FROM bookings WHERE id = %s
            """, (booking_id,))
            booking = cursor.fetchone()
            return booking
        except mysql.connector.Error as e:
            print(f"Error getting booking by ID: {e}")
            return None
        finally:
            conn.close()
    return None

def get_booking_by_receipt_id(receipt_id):
    """Get booking details by receipt ID"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT booking_id FROM receipts WHERE id = %s", (receipt_id,))
            receipt = cursor.fetchone()
            if receipt:
                booking_id = receipt['booking_id']
                cursor.execute("SELECT * FROM bookings WHERE id = %s", (booking_id,))
                booking = cursor.fetchone()
                return booking
        except mysql.connector.Error as e:
            print(f"Error getting booking by receipt ID: {e}")
            return None
        finally:
            conn.close()
    return None

# ==========================================
# NEW FUNCTIONS FOR DAYS STAYED AND AUTO-CANCELLATION
# ==========================================

def check_booking_exists(booking_id):
    """Check if a booking exists in the database"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT id FROM bookings WHERE id = %s", (booking_id,))
            result = cursor.fetchone()
            return result is not None
        except Exception as e:
            print(f"Error checking booking existence: {e}")
            return False
        finally:
            conn.close()
    return False

def check_and_cancel_expired_reservations():
    """Check for reservations that have passed their date without check-in and cancel them"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            today = datetime.now().date()
            
            cursor.execute("""
                SELECT b.id, b.room_id, b.customer_name, b.expected_checkin 
                FROM bookings b 
                WHERE b.status = 'Reserved' 
                AND b.expected_checkin < %s
            """, (today,))
            
            expired_reservations = cursor.fetchall()
            
            cancelled_count = 0
            for booking_id, room_id, customer_name, expected_checkin in expired_reservations:
                manila_time = get_manila_time_naive()
                cursor.execute("""
                    INSERT INTO history (room_id, customer_name, checkin_date, checkout_date, 
                                       checkin_timestamp, checkout_timestamp,
                                       price, days_stayed, price_per_day, status) 
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (room_id, customer_name, expected_checkin, today.strftime('%Y-%m-%d'),
                      None, manila_time.strftime('%Y-%m-%d %H:%M:%S'),
                      0, 0, 0, 'Cancelled (Auto)'))
                
                cursor.execute("DELETE FROM bookings WHERE id=%s", (booking_id,))
                cursor.execute("UPDATE rooms SET status='Available' WHERE room_id=%s", (room_id,))
                cancelled_count += 1
            
            if expired_reservations:
                conn.commit()
                print(f"Cancelled {cancelled_count} expired reservation(s)")
            
            return cancelled_count
        except mysql.connector.Error as e:
            print(f"Error checking expired reservations: {e}")
            return 0
        finally:
            conn.close()
    return 0

def get_room_price(room_id):
    """Get the price of a room"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT price FROM rooms WHERE room_id=%s", (room_id,))
            result = cursor.fetchone()
            return result[0] if result else 0
        except mysql.connector.Error as e:
            print(f"Error getting room price: {e}")
            return 0
        finally:
            conn.close()
    return 0

# ==========================================
# FIXED CHECK_OUT FUNCTION - ENSURES DATABASE UPDATES
# ==========================================
def check_out(booking_id, room_id, customer, checkin, checkout_timestamp_str):
    """Check out a guest with receipt generation - FIXED DATABASE VERSION"""
    conn = None
    try:
        conn = get_connection()
        if not conn:
            print("Failed to get database connection")
            return False
        
        cursor = conn.cursor()
        
        print(f"\n=== CHECKOUT PROCESS STARTED ===")
        print(f"Booking ID: {booking_id}")
        print(f"Room ID: {room_id}")
        print(f"Customer: {customer}")
        
        # 1. First, verify the room exists and get current status
        cursor.execute("SELECT room_id, type, price, status FROM rooms WHERE room_id = %s", (room_id,))
        room_result = cursor.fetchone()
        
        if not room_result:
            print(f"ERROR: Room {room_id} not found in rooms table")
            return False
            
        room_id_found, room_type, room_price, current_room_status = room_result
        print(f"Room found: {room_id_found}, Type: {room_type}, Current Status: {current_room_status}, Price: {room_price}")
        
        # 2. Check if there's an active booking for this room
        cursor.execute("""
            SELECT id, customer_name, checkin_timestamp, price, status, checkin_date 
            FROM bookings 
            WHERE id = %s AND room_id = %s
        """, (booking_id, room_id))
        booking_result = cursor.fetchone()
        
        if not booking_result:
            print(f"ERROR: No booking found with ID {booking_id} for room {room_id}")
            return False
        
        booking_id_found, customer_name, checkin_timestamp_db, initial_price, booking_status, checkin_date_db = booking_result
        initial_price = float(initial_price) if initial_price else 0
        
        print(f"Booking found: ID={booking_id_found}, Customer={customer_name}, Status={booking_status}, Initial Price={initial_price}")
        
        # 3. Parse timestamps
        checkin_time = None
        if isinstance(checkin_timestamp_db, datetime):
            checkin_time = checkin_timestamp_db.replace(tzinfo=None) if checkin_timestamp_db.tzinfo else checkin_timestamp_db
        elif isinstance(checkin_timestamp_db, str):
            try:
                checkin_time = datetime.strptime(str(checkin_timestamp_db), '%Y-%m-%d %H:%M:%S')
            except:
                checkin_time = datetime.strptime(checkin_date_db + " 12:00:00", '%Y-%m-%d %H:%M:%S') if checkin_date_db else datetime.strptime(checkin + " 12:00:00", '%Y-%m-%d %H:%M:%S')
        else:
            checkin_time = datetime.strptime(checkin + " 12:00:00", '%Y-%m-%d %H:%M:%S')
        
        # Parse checkout time
        checkout_time = None
        if isinstance(checkout_timestamp_str, datetime):
            checkout_time = checkout_timestamp_str.replace(tzinfo=None) if checkout_timestamp_str.tzinfo else checkout_timestamp_str
        else:
            try:
                checkout_time = datetime.strptime(str(checkout_timestamp_str), '%Y-%m-%d %H:%M:%S')
            except:
                checkout_time = datetime.now()
        
        # 4. Calculate days stayed
        time_diff = checkout_time - checkin_time
        hours_stayed = time_diff.total_seconds() / 3600
        days_stayed = max(1, int(hours_stayed / 24) + (1 if hours_stayed % 24 > 0 else 0))
        
        print(f"Checkin time: {checkin_time}")
        print(f"Checkout time: {checkout_time}")
        print(f"Hours stayed: {hours_stayed:.2f}")
        print(f"Days stayed: {days_stayed}")
        
        # 5. Room price already includes 12% VAT
        price_with_vat = float(room_price) if room_price else 0
        print(f"Room price (with VAT): {price_with_vat}")
        
        # 6. Calculate amounts CORRECTLY
        vat_rate = 0.12  # 12% VAT
        
        # Calculate total price for the stay (including VAT)
        total_price_with_vat = price_with_vat * days_stayed
        
        # Calculate base price (without VAT) for the total stay
        base_price_total = total_price_with_vat / (1 + vat_rate)
        
        # Calculate VAT amount for the total stay
        vat_amount_total = total_price_with_vat - base_price_total
        
        checkout_date = checkout_time.date()
        
        # Format timestamps for database
        checkin_timestamp_db_str = checkin_time.strftime('%Y-%m-%d %H:%M:%S')
        checkout_timestamp_db_str = checkout_time.strftime('%Y-%m-%d %H:%M:%S')
        
        print(f"\n=== UPDATING ROOM STATUS ===")
        print(f"Changing room {room_id} status from '{current_room_status}' to 'Cleaning Required'")
        
        # 7. CRITICAL: UPDATE ROOM STATUS TO 'Cleaning Required' 
        update_query = "UPDATE rooms SET status = %s WHERE room_id = %s"
        cursor.execute(update_query, ('Cleaning Required', room_id))
        
        # Get the number of rows affected by the update
        rows_affected = cursor.rowcount
        print(f"Room update query executed. Rows affected: {rows_affected}")
        
        if rows_affected == 0:
            print(f"ERROR: No rows updated for room {room_id}")
            return False
        
        # 8. Insert into history
        print(f"\n=== CREATING HISTORY RECORD ===")
        cursor.execute("""
            INSERT INTO history 
            (room_id, customer_name, checkin_date, checkout_date, 
             checkin_timestamp, checkout_timestamp, price, days_stayed, price_per_day, status) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'Completed')
        """, (room_id, customer, checkin, checkout_date.strftime('%Y-%m-%d'),
              checkin_timestamp_db_str, checkout_timestamp_db_str, total_price_with_vat, 
              days_stayed, price_with_vat))
        
        history_id = cursor.lastrowid
        print(f"History record created with ID: {history_id}")
        
        # 9. Save receipt
        print(f"\n=== SAVING RECEIPT ===")
        cursor.execute("""
            INSERT INTO receipts 
            (booking_id, customer_name, room_id, days_stayed, 
             subtotal, vat_amount, total_amount, checkout_date) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (booking_id, customer, room_id, days_stayed, 
              base_price_total, vat_amount_total, total_price_with_vat, checkout_timestamp_db_str))
        
        receipt_id = cursor.lastrowid
        print(f"Receipt saved with ID: {receipt_id}")
        
        # 10. Delete booking
        print(f"\n=== DELETING BOOKING ===")
        cursor.execute("DELETE FROM bookings WHERE id = %s", (booking_id,))
        deleted_rows = cursor.rowcount
        print(f"Booking {booking_id} deleted. Rows affected: {deleted_rows}")
        
        # 11. COMMIT ALL CHANGES TO DATABASE
        conn.commit()
        print("All changes committed to database")
        
        # 12. Verify room status was updated
        cursor.execute("SELECT status FROM rooms WHERE room_id = %s", (room_id,))
        verification_result = cursor.fetchone()
        
        if verification_result:
            final_status = verification_result[0]
            print(f"Final verification - Room {room_id} status: {final_status}")
            
            if final_status != 'Cleaning Required':
                print(f"WARNING: Room status verification failed. Status is {final_status} instead of 'Cleaning Required'")
                # Try to fix it
                cursor.execute("UPDATE rooms SET status = 'Cleaning Required' WHERE room_id = %s", (room_id,))
                conn.commit()
                print("Attempted to fix room status")
        
        print(f"\n=== CHECKOUT COMPLETED SUCCESSFULLY ===")
        print(f"Summary:")
        print(f"  Booking ID: {booking_id}")
        print(f"  Room: {room_id}")
        print(f"  Customer: {customer}")
        print(f"  Days Stayed: {days_stayed}")
        print(f"  Total Amount: ₱{total_price_with_vat:.2f}")
        print(f"  Room Status: Cleaning Required (UNAVAILABLE)")
        print(f"  History ID: {history_id}")
        print(f"  Receipt ID: {receipt_id}")
        
        return True
        
    except Exception as e:
        print(f"\n=== CHECKOUT FAILED ===")
        print(f"Error checking out: {e}")
        traceback.print_exc()
        if conn:
            conn.rollback()
            print("Transaction rolled back due to error")
        return False
    finally:
        if conn:
            conn.close()
            print("Database connection closed")

# ==========================================
# NEW DEBUGGING FUNCTIONS
# ==========================================
def check_room_status(room_id):
    """Check the current status of a room"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT status FROM rooms WHERE room_id = %s", (room_id,))
            result = cursor.fetchone()
            return result[0] if result else "Not found"
        except Exception as e:
            print(f"Error checking room status: {e}")
            return "Error"
        finally:
            conn.close()
    return "No connection"

def get_rooms_needing_cleaning():
    """Get all rooms that need cleaning"""
    conn = get_connection()
    rooms = []
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT room_id, type, price, status 
                FROM rooms 
                WHERE status = 'Cleaning Required' 
                ORDER BY room_id ASC
            """)
            rooms = cursor.fetchall()
            print(f"Found {len(rooms)} rooms needing cleaning")
        except mysql.connector.Error as e:
            print(f"Error fetching rooms needing cleaning: {e}")
        finally:
            conn.close()
    return rooms

def debug_room_status(room_id):
    """Debug function to check room status and bookings"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            
            print(f"\n=== DEBUG INFO FOR ROOM {room_id} ===")
            
            # Check room status
            cursor.execute("SELECT room_id, type, price, status FROM rooms WHERE room_id = %s", (room_id,))
            room_info = cursor.fetchone()
            print(f"Room info: {room_info}")
            
            # Check if there are any bookings for this room
            cursor.execute("SELECT id, status, customer_name, checkin_date FROM bookings WHERE room_id = %s", (room_id,))
            bookings = cursor.fetchall()
            print(f"Active bookings for room {room_id}: {len(bookings)}")
            for booking in bookings:
                print(f"  Booking ID: {booking['id']}, Status: {booking['status']}, Customer: {booking['customer_name']}, Checkin: {booking['checkin_date']}")
            
            # Check recent history
            cursor.execute("""
                SELECT id, customer_name, status, checkout_date 
                FROM history 
                WHERE room_id = %s 
                ORDER BY checkout_date DESC 
                LIMIT 3
            """, (room_id,))
            history = cursor.fetchall()
            print(f"Recent history for room {room_id}: {len(history)}")
            for item in history:
                print(f"  History ID: {item['id']}, Customer: {item['customer_name']}, Status: {item['status']}, Checkout: {item['checkout_date']}")
            
            return room_info
        except Exception as e:
            print(f"Error in debug_room_status: {e}")
            return None
        finally:
            conn.close()
    return None

# ==========================================
# HISTORY FUNCTIONS
# ==========================================
def fetch_history():
    conn = get_connection()
    data = []
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT h.id, h.room_id, h.customer_name, h.checkin_date, h.checkout_date,
                       h.checkin_timestamp, h.checkout_timestamp,
                       h.price, h.days_stayed, h.price_per_day, h.status
                FROM history h
                ORDER BY h.checkout_date DESC, h.checkout_timestamp DESC, h.id DESC
            """)
            data = cursor.fetchall()
            
            for item in data:
                if item.get('days_stayed', 0) <= 0:
                    item['days_stayed'] = 1
                
                item['price'] = float(item.get('price', 0) or 0)
                
                if isinstance(item.get('checkin_date'), date):
                    item['checkin_date'] = item['checkin_date'].strftime('%Y-%m-%d')
                
                if isinstance(item.get('checkout_date'), date):
                    item['checkout_date'] = item['checkout_date'].strftime('%Y-%m-%d')
                
                if item.get('checkin_timestamp'):
                    try:
                        if isinstance(item['checkin_timestamp'], datetime):
                            item['checkin_timestamp_display'] = item['checkin_timestamp'].strftime('%Y-%m-%d %H:%M:%S')
                        else:
                            dt = datetime.strptime(str(item['checkin_timestamp']), '%Y-%m-%d %H:%M:%S')
                            item['checkin_timestamp_display'] = dt.strftime('%Y-%m-%d %H:%M:%S')
                    except:
                        item['checkin_timestamp_display'] = str(item['checkin_timestamp'])
                
                if item.get('checkout_timestamp'):
                    try:
                        if isinstance(item['checkout_timestamp'], datetime):
                            item['checkout_timestamp_display'] = item['checkout_timestamp'].strftime('%Y-%m-%d %H:%M:%S')
                        else:
                            dt = datetime.strptime(str(item['checkout_timestamp']), '%Y-%m-%d %H:%M:%S')
                            item['checkout_timestamp_display'] = dt.strftime('%Y-%m-%d %H:%M:%S')
                    except:
                        item['checkout_timestamp_display'] = str(item['checkout_timestamp'])
                        
        except mysql.connector.Error as e:
            print(f"Error fetching history: {e}")
        finally:
            conn.close()
    return data

def update_history_table_for_days_stayed():
    """Update history table to include all new columns"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            
            columns_to_add = [
                ('days_stayed', 'INT DEFAULT 1'),
                ('price_per_day', 'DECIMAL(10,2) DEFAULT 0'),
                ('status', 'VARCHAR(20) DEFAULT "Completed"'),
                ('checkin_timestamp', 'DATETIME'),
                ('checkout_timestamp', 'DATETIME'),
                ('actual_hours_stayed', 'DECIMAL(10,2)')
            ]
            
            for column_name, column_def in columns_to_add:
                cursor.execute("""
                    SELECT COLUMN_NAME 
                    FROM INFORMATION_SCHEMA.COLUMNS 
                    WHERE TABLE_SCHEMA = %s 
                    AND TABLE_NAME = 'history' 
                    AND COLUMN_NAME = %s
                """, (DB_CONFIG['database'], column_name))
                
                column_exists = cursor.fetchone() is not None
                
                if not column_exists:
                    cursor.execute(f"ALTER TABLE history ADD COLUMN {column_name} {column_def}")
                    print(f"Added {column_name} column to history table")
            
            cursor.execute("""
                UPDATE history 
                SET days_stayed = GREATEST(1, DATEDIFF(checkout_date, checkin_date))
                WHERE days_stayed = 0 OR days_stayed IS NULL
            """)
            
            cursor.execute("""
                UPDATE history 
                SET status = 'Completed'
                WHERE status IS NULL OR status = ''
            """)
            
            conn.commit()
            return True
        except mysql.connector.Error as e:
            print(f"Error updating history table: {e}")
            return False
        finally:
            conn.close()
    return False

def calculate_average_stay_duration():
    """Calculate average stay duration from history"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT AVG(days_stayed) as avg_days 
                FROM history 
                WHERE status = 'Completed' AND days_stayed > 0
            """)
            result = cursor.fetchone()
            return float(result[0]) if result and result[0] else 0
        except mysql.connector.Error as e:
            print(f"Error calculating average stay: {e}")
            return 0
        finally:
            conn.close()
    return 0

# ==========================================
# USER MANAGEMENT (CRUD)
# ==========================================
def fetch_all_users():
    """Fetch all users from the database"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT id, username, full_name, email, phone, address, role FROM users ORDER BY id")
            users = cursor.fetchall()
            
            result = []
            for user in users:
                result.append({
                    'id': user['id'],
                    'username': user.get('username', ''),
                    'full_name': user.get('full_name', ''),
                    'email': user.get('email', ''),
                    'phone': user.get('phone', ''),
                    'address': user.get('address', ''),
                    'role': user.get('role', 'staff')
                })
            return result
        except mysql.connector.Error as e:
            print(f"Error fetching users: {e}")
            return []
        finally:
            conn.close()
    return []

def create_user(username, password, full_name, email, role):
    """Create a new user in the database"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            
            cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
            if cursor.fetchone():
                return False
            
            if email:
                cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
                if cursor.fetchone():
                    return False
            
            cursor.execute("""
                INSERT INTO users (username, password, full_name, email, role) 
                VALUES (%s, %s, %s, %s, %s)
            """, (username, password, full_name, email, role))
            
            conn.commit()
            return True
        except mysql.connector.IntegrityError as e:
            print(f"Integrity error creating user: {e}")
            return False
        except mysql.connector.Error as e:
            print(f"Error creating user: {e}")
            return False
        finally:
            conn.close()
    return False

def update_user(user_id, full_name, email, role):
    """Update user information (without changing password)"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            
            if email:
                cursor.execute("SELECT id FROM users WHERE email = %s AND id != %s", (email, user_id))
                if cursor.fetchone():
                    return False
            
            cursor.execute("""
                UPDATE users 
                SET full_name = %s, email = %s, role = %s
                WHERE id = %s
            """, (full_name, email, role, user_id))
            
            conn.commit()
            return True
        except mysql.connector.Error as e:
            print(f"Error updating user: {e}")
            return False
        finally:
            conn.close()
    return False

def update_user_with_password(user_id, full_name, email, role, password):
    """Update user information with new password"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            
            if email:
                cursor.execute("SELECT id FROM users WHERE email = %s AND id != %s", (email, user_id))
                if cursor.fetchone():
                    return False
            
            cursor.execute("""
                UPDATE users 
                SET full_name = %s, email = %s, role = %s, password = %s
                WHERE id = %s
            """, (full_name, email, role, password, user_id))
            
            conn.commit()
            return True
        except mysql.connector.Error as e:
            print(f"Error updating user with password: {e}")
            return False
        finally:
            conn.close()
    return False

def delete_user(user_id):
    """Delete a user from the database"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            
            cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
            
            if cursor.rowcount == 0:
                return False
            
            conn.commit()
            return True
        except mysql.connector.Error as e:
            print(f"Error deleting user: {e}")
            return False
        finally:
            conn.close()
    return False

def get_user_by_id(user_id):
    """Get a specific user by ID"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT id, username, full_name, email, phone, address, role,
                       notify_email, notify_sms, default_view
                FROM users 
                WHERE id = %s
            """, (user_id,))
            
            user = cursor.fetchone()
            if user:
                user['full_name'] = user.get('full_name') or ''
                user['email'] = user.get('email') or ''
                user['phone'] = user.get('phone') or ''
                user['address'] = user.get('address') or ''
                user['role'] = user.get('role') or 'staff'
                user['notify_email'] = user.get('notify_email', 1)
                user['notify_sms'] = user.get('notify_sms', 0)
                user['default_view'] = user.get('default_view') or 'Front Desk'
            return user
        except mysql.connector.Error as e:
            print(f"Error getting user by ID: {e}")
            return None
        finally:
            conn.close()
    return None

def search_users(search_term):
    """Search users by username, full name, or email"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            search_pattern = f"%{search_term}%"
            cursor.execute("""
                SELECT id, username, full_name, email, role
                FROM users 
                WHERE username LIKE %s 
                   OR full_name LIKE %s 
                   OR email LIKE %s
                ORDER BY username
            """, (search_pattern, search_pattern, search_pattern))
            
            return cursor.fetchall()
        except mysql.connector.Error as e:
            print(f"Error searching users: {e}")
            return []
        finally:
            conn.close()
    return []

def count_users_by_role():
    """Count users by role for statistics"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT role, COUNT(*) as count
                FROM users 
                GROUP BY role
            """)
            
            return cursor.fetchall()
        except mysql.connector.Error as e:
            print(f"Error counting users by role: {e}")
            return []
        finally:
            conn.close()
    return []

def reset_user_password(user_id, new_password):
    """Reset user password (admin function)"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE users 
                SET password = %s
                WHERE id = %s
            """, (new_password, user_id))
            
            conn.commit()
            return cursor.rowcount > 0
        except mysql.connector.Error as e:
            print(f"Error resetting password: {e}")
            return False
        finally:
            conn.close()
    return False

def get_user_statistics():
    """Get user statistics for reports"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            
            cursor.execute("SELECT COUNT(*) as total_users FROM users")
            total_users = cursor.fetchone()['total_users']
            
            cursor.execute("""
                SELECT role, COUNT(*) as count
                FROM users 
                GROUP BY role
            """)
            users_by_role = cursor.fetchall()
            
            cursor.execute("""
                SELECT COUNT(*) as recent_users
                FROM users 
                WHERE created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
            """)
            recent_users = cursor.fetchone()['recent_users']
            
            return {
                'total_users': total_users,
                'users_by_role': users_by_role,
                'recent_users': recent_users
            }
        except mysql.connector.Error as e:
            print(f"Error getting user statistics: {e}")
            return {
                'total_users': 0,
                'users_by_role': [],
                'recent_users': 0
            }
        finally:
            conn.close()
    return {
        'total_users': 0,
        'users_by_role': [],
        'recent_users': 0
    }

# ==========================================
# USER SETTINGS & PROFILE MANAGEMENT
# ==========================================
def update_user_info(user_id, full_name, email, phone, address):
    """Update user personal information"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            
            if email:
                cursor.execute("SELECT id FROM users WHERE email = %s AND id != %s", (email, user_id))
                if cursor.fetchone():
                    return False
            
            cursor.execute("""
                UPDATE users 
                SET full_name = %s, email = %s, phone = %s, address = %s
                WHERE id = %s
            """, (full_name, email, phone, address, user_id))
            conn.commit()
            return True
        except mysql.connector.Error as e:
            print(f"Error updating user info: {e}")
            return False
        finally:
            conn.close()
    return False

def change_user_password(user_id, current_password, new_password):
    """Change user password after verifying current password"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT password FROM users WHERE id = %s", (user_id,))
            result = cursor.fetchone()
            
            if not result:
                return False
                
            if result['password'] != current_password:
                return False
                
            cursor.execute("UPDATE users SET password = %s WHERE id = %s", 
                         (new_password, user_id))
            conn.commit()
            return True
        except mysql.connector.Error as e:
            print(f"Error changing password: {e}")
            return False
        finally:
            conn.close()
    return False

def update_user_preferences(user_id, notify_email, notify_sms, default_view):
    """Update user preferences"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE users 
                SET notify_email = %s, notify_sms = %s, default_view = %s
                WHERE id = %s
            """, (notify_email, notify_sms, default_view, user_id))
            conn.commit()
            return True
        except mysql.connector.Error as e:
            print(f"Error updating preferences: {e}")
            return False
        finally:
            conn.close()
    return False

def get_user_info(user_id):
    """Get user information by ID"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT id, username, full_name, email, phone, address, 
                       notify_email, notify_sms, default_view, role
                FROM users 
                WHERE id = %s
            """, (user_id,))
            user = cursor.fetchone()
            
            if user:
                user['full_name'] = user.get('full_name') or ''
                user['email'] = user.get('email') or ''
                user['phone'] = user.get('phone') or ''
                user['address'] = user.get('address') or ''
                user['role'] = user.get('role') or 'staff'
                user['notify_email'] = user.get('notify_email', 1)
                user['notify_sms'] = user.get('notify_sms', 0)
                user['default_view'] = user.get('default_view') or 'Front Desk'
                return user
            else:
                return {}
        except mysql.connector.Error as e:
            print(f"Error getting user info: {e}")
            return {}
        finally:
            conn.close()
    return {}

# ==========================================
# ROOM MANAGEMENT (CRUD)
# ==========================================
def fetch_rooms():
    conn = get_connection()
    rooms = []
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM rooms ORDER BY room_id ASC")
            rooms = cursor.fetchall()
        except mysql.connector.Error as e:
            print(f"Error fetching rooms: {e}")
        finally:
            conn.close()
    return rooms

def add_room(r_id, r_type, price):
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO rooms (room_id, type, price, status) VALUES (%s, %s, %s, 'Available')", 
                          (r_id, r_type, price))
            conn.commit()
            return True
        except mysql.connector.Error as e:
            print(f"Error adding room: {e}")
            return False
        finally:
            conn.close()
    return False

def update_room(r_id, r_type, price):
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("UPDATE rooms SET type=%s, price=%s WHERE room_id=%s", (r_type, price, r_id))
            conn.commit()
            return True
        except mysql.connector.Error as e:
            print(f"Error updating room: {e}")
            return False
        finally:
            conn.close()
    return False

def delete_room(r_id):
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM bookings WHERE room_id=%s", (r_id,))
            if cursor.fetchone():
                return False
            
            cursor.execute("DELETE FROM rooms WHERE room_id=%s", (r_id,))
            conn.commit()
            return True
        except mysql.connector.Error as e:
            print(f"Error deleting room: {e}")
            return False
        finally:
            conn.close()
    return False

# ==========================================
# BOOKINGS & RESERVATIONS
# ==========================================

def create_reservation(room_id, customer, date_str, price_per_day=None):
    """Create a reservation with price"""
    check_and_cancel_expired_reservations()
    
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            manila_time = get_manila_time_naive()
            
            if price_per_day is None:
                cursor.execute("SELECT price FROM rooms WHERE room_id=%s", (room_id,))
                result = cursor.fetchone()
                price_per_day = float(result[0]) if result else 0
            
            cursor.execute("""
                INSERT INTO bookings (room_id, customer_name, expected_checkin, checkin_date, 
                                   status, price, days_stayed, created_at) 
                VALUES (%s, %s, %s, %s, 'Reserved', %s, 1, %s)
            """, (room_id, customer, date_str, date_str, price_per_day, 
                  manila_time.strftime('%Y-%m-%d %H:%M:%S')))
            cursor.execute("UPDATE rooms SET status='Reserved' WHERE room_id=%s", (room_id,))
            conn.commit()
            return True
        except mysql.connector.Error as e:
            print(f"Error creating reservation: {e}")
            return False
        finally:
            conn.close()
    return False

def check_in_reservation(booking_id, room_id, checkin_timestamp=None, initial_price=None):
    """Converts a Reservation into an Active Check-In with timestamp and price"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            
            if checkin_timestamp is None:
                manila_time = get_manila_time_naive()
                checkin_timestamp = manila_time.strftime('%Y-%m-%d %H:%M:%S')
            
            checkin_date = datetime.strptime(checkin_timestamp, '%Y-%m-%d %H:%M:%S').strftime('%Y-%m-%d')
            
            if initial_price is None:
                cursor.execute("SELECT price FROM rooms WHERE room_id=%s", (room_id,))
                result = cursor.fetchone()
                initial_price = float(result[0]) if result else 0
            
            cursor.execute("""
                UPDATE bookings 
                SET status='Active', checkin_date=%s, checkin_timestamp=%s, price=%s
                WHERE id=%s
            """, (checkin_date, checkin_timestamp, initial_price, booking_id))
            cursor.execute("UPDATE rooms SET status='Occupied' WHERE room_id=%s", (room_id,))
            conn.commit()
            return True
        except mysql.connector.Error as e:
            print(f"Error checking in: {e}")
            return False
        finally:
            conn.close()
    return False

def direct_check_in(room_id, customer, initial_price=None):
    """Immediate Walk-in Check-in with timestamp and price - ENHANCED"""
    conn = get_connection()
    if not conn:
        print("Failed to get database connection")
        return False
        
    try:
        cursor = conn.cursor()
        
        # 1. First check if room is available
        cursor.execute("SELECT status FROM rooms WHERE room_id = %s", (room_id,))
        room_result = cursor.fetchone()
        
        if not room_result:
            print(f"Room {room_id} not found")
            return False
            
        current_status = room_result[0]
        
        # 2. Validate the room can be checked into
        if current_status not in ['Available']:
            print(f"Cannot check into room {room_id}. Current status: {current_status}")
            return False
        
        manila_time = get_manila_time_naive()
        checkin_date = manila_time.strftime('%Y-%m-%d')
        checkin_timestamp = manila_time.strftime('%Y-%m-%d %H:%M:%S')
        
        if initial_price is None:
            cursor.execute("SELECT price FROM rooms WHERE room_id=%s", (room_id,))
            result = cursor.fetchone()
            initial_price = float(result[0]) if result else 0
        
        # 3. Create booking
        cursor.execute("""
            INSERT INTO bookings (room_id, customer_name, checkin_date, checkin_timestamp, 
                               status, price, days_stayed) 
            VALUES (%s, %s, %s, %s, 'Active', %s, 1)
        """, (room_id, customer, checkin_date, checkin_timestamp, initial_price))
        
        # 4. Update room status to Occupied
        cursor.execute("UPDATE rooms SET status='Occupied' WHERE room_id=%s", (room_id,))
        
        conn.commit()
        print(f"Direct check-in successful for room {room_id}")
        return True
        
    except mysql.connector.Error as e:
        print(f"Error with direct check-in: {e}")
        if conn:
            conn.rollback()
        return False
    finally:
        if conn:
            conn.close()

def cancel_reservation(booking_id, room_id):
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            manila_time = get_manila_time_naive()
            
            cursor.execute("SELECT customer_name, expected_checkin, checkin_date FROM bookings WHERE id=%s", (booking_id,))
            booking_info = cursor.fetchone()
            
            if booking_info:
                customer_name, expected_checkin, checkin_date = booking_info
                today = manila_time.strftime('%Y-%m-%d')
                timestamp = manila_time.strftime('%Y-%m-%d %H:%M:%S')
                
                checkin_date_to_use = expected_checkin if expected_checkin else checkin_date
                
                cursor.execute("""
                    INSERT INTO history (room_id, customer_name, checkin_date, checkout_date, 
                                       checkin_timestamp, checkout_timestamp,
                                       price, days_stayed, price_per_day, status) 
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (room_id, customer_name, checkin_date_to_use, today,
                      None, timestamp,
                      0, 0, 0, 'Cancelled (Manual)'))
            
            cursor.execute("DELETE FROM bookings WHERE id=%s", (booking_id,))
            cursor.execute("UPDATE rooms SET status='Available' WHERE room_id=%s", (room_id,))
            conn.commit()
            return True
        except mysql.connector.Error as e:
            print(f"Error canceling reservation: {e}")
            return False
        finally:
            conn.close()
    return False

def fetch_bookings(status_filter):
    if status_filter == "Reserved":
        check_and_cancel_expired_reservations()
    
    conn = get_connection()
    data = []
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            if status_filter == "All":
                cursor.execute("""
                    SELECT id, room_id, customer_name, checkin_date, checkin_timestamp, 
                           expected_checkin, checkout_timestamp, status, created_at, price, days_stayed
                    FROM bookings 
                    ORDER BY id DESC
                """)
            else:
                cursor.execute("""
                    SELECT id, room_id, customer_name, checkin_date, checkin_timestamp, 
                           expected_checkin, checkout_timestamp, status, created_at, price, days_stayed
                    FROM bookings 
                    WHERE status=%s
                """, (status_filter,))
            data = cursor.fetchall()
            
            for item in data:
                item['price'] = float(item.get('price', 0) or 0)
                item['days_stayed'] = item.get('days_stayed', 1)
        except mysql.connector.Error as e:
            print(f"Error fetching bookings: {e}")
        finally:
            conn.close()
    return data

# ==========================================
# ENHANCED CLEANING SYSTEM - MAKES ROOMS AVAILABLE AFTER CLEANING
# ==========================================
def clean_room(room_id):
    """Mark a room as clean and available after checkout - FIXED VERSION"""
    conn = None
    try:
        conn = get_connection()
        if not conn:
            print("Failed to get database connection")
            return False
        
        cursor = conn.cursor()
        
        print(f"\n=== CLEANING ROOM {room_id} ===")
        
        # 1. First check current status
        cursor.execute("SELECT status FROM rooms WHERE room_id = %s", (room_id,))
        result = cursor.fetchone()
        
        if not result:
            print(f"Room {room_id} not found")
            return False
        
        current_status = result[0]
        print(f"Room {room_id} current status: {current_status}")
        
        # 2. Only allow cleaning if room needs cleaning
        if current_status not in ['Cleaning Required', 'Unavailable']:
            print(f"Cannot clean room {room_id}. Current status: {current_status}")
            return False
        
        # 3. Update to Available
        cursor.execute("UPDATE rooms SET status = 'Available' WHERE room_id = %s", (room_id,))
        rows_affected = cursor.rowcount
        
        if rows_affected == 0:
            print(f"No rows updated for room {room_id}")
            return False
        
        # 4. Commit the change
        conn.commit()
        print(f"Room {room_id} cleaned and set to Available. Rows affected: {rows_affected}")
        
        # 5. Verify the update
        cursor.execute("SELECT status FROM rooms WHERE room_id = %s", (room_id,))
        verify_result = cursor.fetchone()
        
        if verify_result and verify_result[0] == 'Available':
            print(f"Verification: Room {room_id} is now Available")
            return True
        else:
            print(f"Verification failed. Room {room_id} status: {verify_result[0] if verify_result else 'unknown'}")
            return False
            
    except Exception as e:
        print(f"Error cleaning room: {e}")
        if conn:
            conn.rollback()
        return False
    finally:
        if conn:
            conn.close()

def get_unavailable_rooms():
    """Get all rooms marked as 'Cleaning Required' or 'Unavailable'"""
    conn = get_connection()
    rooms = []
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT * FROM rooms 
                WHERE status='Cleaning Required' OR status='Unavailable' 
                ORDER BY room_id ASC
            """)
            rooms = cursor.fetchall()
        except mysql.connector.Error as e:
            print(f"Error fetching unavailable rooms: {e}")
        finally:
            conn.close()
    return rooms

# ==========================================
# NEW FUNCTIONS FOR STATUS MANAGEMENT
# ==========================================

def set_room_status(room_id, new_status):
    """Force set a room's status (admin/debug function)"""
    valid_statuses = ['Available', 'Occupied', 'Reserved', 'Cleaning Required', 'Unavailable', 'Maintenance']
    
    if new_status not in valid_statuses:
        print(f"Invalid status: {new_status}. Valid statuses: {valid_statuses}")
        return False
        
    conn = get_connection()
    if not conn:
        return False
        
    try:
        cursor = conn.cursor()
        
        # Check if room exists
        cursor.execute("SELECT room_id FROM rooms WHERE room_id = %s", (room_id,))
        if not cursor.fetchone():
            print(f"Room {room_id} does not exist")
            return False
        
        # Update status
        cursor.execute("UPDATE rooms SET status = %s WHERE room_id = %s", (new_status, room_id))
        conn.commit()
        
        print(f"Room {room_id} status changed to: {new_status}")
        return True
        
    except Exception as e:
        print(f"Error setting room status: {e}")
        if conn:
            conn.rollback()
        return False
    finally:
        if conn:
            conn.close()

def validate_room_status_transition(room_id, current_status, new_status):
    """Validate if a room status transition is valid"""
    valid_transitions = {
        'Available': ['Reserved', 'Occupied', 'Unavailable', 'Maintenance'],
        'Reserved': ['Available', 'Occupied', 'Cancelled'],
        'Occupied': ['Cleaning Required', 'Available'],  # When checked out
        'Cleaning Required': ['Available', 'Unavailable'],
        'Unavailable': ['Available', 'Cleaning Required', 'Maintenance'],
        'Maintenance': ['Available', 'Unavailable']
    }
    
    if current_status not in valid_transitions:
        print(f"Invalid current status: {current_status}")
        return False
        
    if new_status not in valid_transitions[current_status]:
        print(f"Invalid transition: {current_status} -> {new_status}")
        print(f"Valid transitions from {current_status}: {valid_transitions[current_status]}")
        return False
        
    return True

def get_room_status_log(room_id, limit=10):
    """Get recent status changes for a room (simulated through history)"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            
            # Get booking history for this room
            cursor.execute("""
                SELECT 
                    'Booking' as source,
                    id,
                    customer_name,
                    status,
                    checkin_date,
                    checkin_timestamp,
                    created_at
                FROM bookings 
                WHERE room_id = %s
                ORDER BY created_at DESC
                LIMIT %s
            """, (room_id, limit))
            
            bookings = cursor.fetchall()
            
            # Get history records for this room
            cursor.execute("""
                SELECT 
                    'History' as source,
                    id,
                    customer_name,
                    status,
                    checkin_date,
                    checkout_date,
                    checkout_timestamp
                FROM history 
                WHERE room_id = %s
                ORDER BY checkout_timestamp DESC
                LIMIT %s
            """, (room_id, limit))
            
            history = cursor.fetchall()
            
            return {
                'bookings': bookings,
                'history': history
            }
            
        except Exception as e:
            print(f"Error getting room status log: {e}")
            return {'bookings': [], 'history': []}
        finally:
            conn.close()
    return {'bookings': [], 'history': []}

def validate_all_room_statuses():
    """Validate all room statuses are consistent with bookings"""
    conn = get_connection()
    if not conn:
        return []
        
    try:
        cursor = conn.cursor(dictionary=True)
        
        # Get all rooms
        cursor.execute("SELECT room_id, status FROM rooms ORDER BY room_id")
        rooms = cursor.fetchall()
        
        inconsistencies = []
        
        for room in rooms:
            room_id = room['room_id']
            room_status = room['status']
            
            # Check for active bookings
            cursor.execute("""
                SELECT COUNT(*) as count, status as booking_status 
                FROM bookings 
                WHERE room_id = %s
                GROUP BY status
            """, (room_id,))
            
            booking_counts = cursor.fetchall()
            total_bookings = sum(b['count'] for b in booking_counts)
            
            # Check for status inconsistencies
            if room_status == 'Occupied' and total_bookings == 0:
                inconsistencies.append({
                    'room_id': room_id,
                    'issue': 'Marked as Occupied but has no active bookings',
                    'room_status': room_status,
                    'bookings': booking_counts
                })
            elif room_status == 'Available' and total_bookings > 0:
                # Check if bookings are all 'Reserved' (which is okay)
                active_occupancy = any(b['booking_status'] == 'Active' for b in booking_counts)
                if active_occupancy:
                    inconsistencies.append({
                        'room_id': room_id,
                        'issue': 'Marked as Available but has active occupancy',
                        'room_status': room_status,
                        'bookings': booking_counts
                    })
        
        return inconsistencies
        
    except Exception as e:
        print(f"Error validating room statuses: {e}")
        return []
    finally:
        if conn:
            conn.close()

# ==========================================
# NEW FUNCTIONS FOR ENHANCED CHECKOUT SYSTEM
# ==========================================
def batch_checkout(booking_ids):
    """Check out multiple bookings at once"""
    results = []
    for booking_id in booking_ids:
        # Get booking details first
        conn = get_connection()
        if conn:
            try:
                cursor = conn.cursor(dictionary=True)
                cursor.execute("""
                    SELECT b.id, b.room_id, b.customer_name, b.checkin_date, b.checkin_timestamp
                    FROM bookings b
                    WHERE b.id = %s AND b.status = 'Active'
                """, (booking_id,))
                
                booking = cursor.fetchone()
                if booking:
                    # Perform checkout
                    success = check_out(
                        booking['id'],
                        booking['room_id'],
                        booking['customer_name'],
                        booking['checkin_date'],
                        get_manila_time_naive().strftime('%Y-%m-%d %H:%M:%S')
                    )
                    results.append({
                        'booking_id': booking_id,
                        'room_id': booking['room_id'],
                        'customer': booking['customer_name'],
                        'success': success
                    })
            except Exception as e:
                print(f"Error processing batch checkout for booking {booking_id}: {e}")
                results.append({
                    'booking_id': booking_id,
                    'room_id': 'Unknown',
                    'customer': 'Unknown',
                    'success': False,
                    'error': str(e)
                })
            finally:
                conn.close()
    
    return results

def get_rooms_ready_for_checkout():
    """Get all occupied rooms that are ready for checkout"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT b.id as booking_id, b.room_id, b.customer_name, 
                       b.checkin_date, b.checkin_timestamp,
                       b.price, b.days_stayed,
                       r.type, r.price as room_price
                FROM bookings b
                JOIN rooms r ON b.room_id = r.room_id
                WHERE b.status = 'Active' AND r.status = 'Occupied'
                ORDER BY b.room_id ASC
            """)
            rooms = cursor.fetchall()
            
            # Calculate estimated checkout amounts
            for room in rooms:
                room['estimated_days'] = room['days_stayed']
                room['estimated_total'] = float(room['room_price']) * room['estimated_days']
            
            return rooms
        except Exception as e:
            print(f"Error getting rooms ready for checkout: {e}")
            return []
        finally:
            conn.close()
    return []

def quick_checkout_by_room(room_id):
    """Quick checkout by room number (for front desk use)"""
    conn = get_connection()
    if not conn:
        return False, "Database connection failed"
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        # Find active booking for this room
        cursor.execute("""
            SELECT id, customer_name, checkin_date, checkin_timestamp
            FROM bookings 
            WHERE room_id = %s AND status = 'Active'
            ORDER BY id DESC LIMIT 1
        """, (room_id,))
        
        booking = cursor.fetchone()
        
        if not booking:
            return False, f"No active booking found for room {room_id}"
        
        # Perform checkout
        success = check_out(
            booking['id'],
            room_id,
            booking['customer_name'],
            booking['checkin_date'],
            get_manila_time_naive().strftime('%Y-%m-%d %H:%M:%S')
        )
        
        if success:
            return True, f"Room {room_id} checked out successfully. Status set to 'Cleaning Required'."
        else:
            return False, f"Failed to check out room {room_id}"
            
    except Exception as e:
        print(f"Error in quick checkout: {e}")
        return False, f"Error: {str(e)}"
    finally:
        conn.close()

# ==========================================
# NEW FIXED DATABASE FUNCTIONS
# ==========================================
def force_update_room_status(room_id, new_status):
    """Force update a room's status with verification"""
    conn = None
    try:
        conn = get_connection()
        if not conn:
            return False, "No database connection"
        
        cursor = conn.cursor()
        
        # Check if room exists
        cursor.execute("SELECT room_id FROM rooms WHERE room_id = %s", (room_id,))
        if not cursor.fetchone():
            return False, f"Room {room_id} does not exist"
        
        # Update status
        cursor.execute("UPDATE rooms SET status = %s WHERE room_id = %s", (new_status, room_id))
        rows_affected = cursor.rowcount
        
        # Commit immediately
        conn.commit()
        
        # Verify update
        cursor.execute("SELECT status FROM rooms WHERE room_id = %s", (room_id,))
        result = cursor.fetchone()
        
        if result and result[0] == new_status:
            return True, f"Room {room_id} status successfully updated to '{new_status}'"
        else:
            return False, f"Failed to update room {room_id} status. Current status: {result[0] if result else 'unknown'}"
            
    except Exception as e:
        print(f"Error in force_update_room_status: {e}")
        if conn:
            conn.rollback()
        return False, f"Error: {str(e)}"
    finally:
        if conn:
            conn.close()

def direct_room_status_update(room_id, new_status):
    """Directly update room status without any other operations"""
    conn = None
    try:
        conn = get_connection()
        if not conn:
            return False
        
        cursor = conn.cursor()
        
        # Simple update query
        cursor.execute("UPDATE rooms SET status = %s WHERE room_id = %s", (new_status, room_id))
        rows_affected = cursor.rowcount
        
        conn.commit()
        
        print(f"Direct update: Room {room_id} status set to '{new_status}', Rows affected: {rows_affected}")
        return rows_affected > 0
        
    except Exception as e:
        print(f"Error in direct_room_status_update: {e}")
        if conn:
            conn.rollback()
        return False
    finally:
        if conn:
            conn.close()

def diagnose_room_status_issue(room_id):
    """Diagnose why room status might not be updating"""
    print(f"\n=== DIAGNOSING ROOM {room_id} STATUS ISSUE ===")
    
    # 1. Check current status in database
    current_status = check_room_status(room_id)
    print(f"1. Current status from database: {current_status}")
    
    # 2. Check if room exists
    conn = get_connection()
    if not conn:
        print("2. Cannot connect to database")
        return
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        # Check room details
        cursor.execute("SELECT * FROM rooms WHERE room_id = %s", (room_id,))
        room = cursor.fetchone()
        
        if not room:
            print(f"2. Room {room_id} does not exist in rooms table")
            return
        
        print(f"2. Room exists: {room}")
        
        # 3. Check for foreign key constraints or triggers
        cursor.execute("""
            SELECT TABLE_NAME, COLUMN_NAME, CONSTRAINT_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
            FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
            WHERE TABLE_SCHEMA = %s 
            AND TABLE_NAME = 'rooms' 
            AND COLUMN_NAME = 'room_id'
        """, (DB_CONFIG['database'],))
        
        constraints = cursor.fetchall()
        print(f"3. Constraints on rooms table: {len(constraints)}")
        for constraint in constraints:
            print(f"   - {constraint}")
        
        # 4. Try a simple direct update
        print("4. Testing direct update...")
        test_success = direct_room_status_update(room_id, 'Cleaning Required')
        print(f"   Direct update result: {'SUCCESS' if test_success else 'FAILED'}")
        
        # 5. Check updated status
        updated_status = check_room_status(room_id)
        print(f"5. Status after direct update: {updated_status}")
        
    except Exception as e:
        print(f"Diagnostic error: {e}")
    finally:
        conn.close()

def test_room_status_update():
    """Test function to verify room status updates work"""
    print("\n=== TESTING ROOM STATUS UPDATE ===")
    
    # Test with a sample room
    room_id = "101"  # Change this to an actual room in your database
    
    # Test 1: Simple direct update
    success = direct_room_status_update(room_id, 'Cleaning Required')
    
    if success:
        print(f"Test 1 PASSED: Room {room_id} status updated to 'Cleaning Required'")
        
        # Test 2: Verify the update
        status = check_room_status(room_id)
        print(f"Test 2: Current status of room {room_id}: {status}")
        
        if status == 'Cleaning Required':
            print("Test 2 PASSED: Status verification successful")
        else:
            print(f"Test 2 FAILED: Expected 'Cleaning Required', got '{status}'")
            
        return True
    else:
        print("Test 1 FAILED: Could not update room status")
        return False

# ==========================================
# DATABASE SETUP - ADD 'Cleaning Required' STATUS SUPPORT
# ==========================================
def setup_database_tables():
    """Create necessary tables if they don't exist"""
    conn = get_connection()
    if conn:
        cursor = conn.cursor()
        
        try:
            # Users table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    password VARCHAR(100) NOT NULL,
                    role VARCHAR(20) DEFAULT 'staff',
                    full_name VARCHAR(100) DEFAULT '',
                    email VARCHAR(100) UNIQUE DEFAULT '',
                    phone VARCHAR(20) DEFAULT '',
                    address TEXT,
                    notify_email BOOLEAN DEFAULT TRUE,
                    notify_sms BOOLEAN DEFAULT FALSE,
                    default_view VARCHAR(50) DEFAULT 'Front Desk',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Rooms table - supports 'Cleaning Required' status
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS rooms (
                    room_id VARCHAR(10) PRIMARY KEY,
                    type VARCHAR(50),
                    price DECIMAL(10,2),
                    status VARCHAR(20) DEFAULT 'Available'
                )
            """)
            
            # Bookings table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS bookings (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    room_id VARCHAR(10),
                    customer_name VARCHAR(100),
                    checkin_date DATE,
                    checkin_timestamp DATETIME,
                    expected_checkin DATE,
                    checkout_timestamp DATETIME,
                    status VARCHAR(20),
                    price DECIMAL(10,2) DEFAULT 0,
                    days_stayed INT DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (room_id) REFERENCES rooms(room_id) ON DELETE CASCADE
                )
            """)
            
            # History table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS history (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    room_id VARCHAR(10),
                    customer_name VARCHAR(100),
                    checkin_date DATE,
                    checkout_date DATE,
                    checkin_timestamp DATETIME,
                    checkout_timestamp DATETIME,
                    actual_hours_stayed DECIMAL(10,2),
                    price DECIMAL(10,2),
                    days_stayed INT DEFAULT 1,
                    price_per_day DECIMAL(10,2) DEFAULT 0,
                    status VARCHAR(20) DEFAULT 'Completed'
                )
            """)
            
            # Receipts table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS receipts (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    booking_id INT NOT NULL,
                    customer_name VARCHAR(100) NOT NULL,
                    room_id VARCHAR(10) NOT NULL,
                    days_stayed INT DEFAULT 1,
                    subtotal DECIMAL(10,2) DEFAULT 0,
                    vat_amount DECIMAL(10,2) DEFAULT 0,
                    total_amount DECIMAL(10,2) DEFAULT 0,
                    checkout_date DATETIME NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
            print("Database tables created/verified successfully")
            
        except mysql.connector.Error as e:
            print(f"Error creating tables: {e}")
        finally:
            conn.close()
    return False

def add_price_to_bookings_table():
    """Add price column to bookings table if it doesn't exist"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT COLUMN_NAME 
                FROM INFORMATION_SCHEMA.COLUMNS 
                WHERE TABLE_SCHEMA = %s 
                AND TABLE_NAME = 'bookings' 
                AND COLUMN_NAME = 'price'
            """, (DB_CONFIG['database'],))
            
            price_column_exists = cursor.fetchone() is not None
            
            if not price_column_exists:
                cursor.execute("ALTER TABLE bookings ADD COLUMN price DECIMAL(10,2) DEFAULT 0")
                print("Added price column to bookings table")
            
            cursor.execute("""
                SELECT COLUMN_NAME 
                FROM INFORMATION_SCHEMA.COLUMNS 
                WHERE TABLE_SCHEMA = %s 
                AND TABLE_NAME = 'bookings' 
                AND COLUMN_NAME = 'days_stayed'
            """, (DB_CONFIG['database'],))
            
            days_stayed_column_exists = cursor.fetchone() is not None
            
            if not days_stayed_column_exists:
                cursor.execute("ALTER TABLE bookings ADD COLUMN days_stayed INT DEFAULT 1")
                print("Added days_stayed column to bookings table")
            
            conn.commit()
            return True
        except mysql.connector.Error as e:
            print(f"Error updating bookings table: {e}")
            return False
        finally:
            conn.close()
    return False

# Run database setup on import
setup_database_tables()
update_user_table_for_email()
update_history_table_for_days_stayed()
add_price_to_bookings_table()
create_receipts_table()
check_and_cancel_expired_reservations()