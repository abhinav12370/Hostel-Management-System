import mysql.connector
from datetime import datetime

def get_db():
    return mysql.connector.connect(host="enter the host ", user="enter the username ", password="enter the password ", database="enter the name ")

def get_current_date():
    return str(datetime.now().strftime("%Y-%m-%d"))

def get_current_time():
    return str(datetime.now().strftime("%H:%M, %Y-%m-%d"))

def setup_database():
    try:
        conn = mysql.connector.connect(host="enter the host ", user="enter the username ", password="enter the password ", database="enter the name ")
        cursor = conn.cursor()
        cursor.execute("CREATE DATABASE IF NOT EXISTS hostel_pro")
        cursor.execute("enter the name ")
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS students (
                contact VARCHAR(20) PRIMARY KEY, name VARCHAR(100), father VARCHAR(100), 
                mother VARCHAR(100), dob VARCHAR(50), email VARCHAR(100), workplace VARCHAR(100), 
                vehicle VARCHAR(50), date VARCHAR(50), bed VARCHAR(10), room VARCHAR(20), gender VARCHAR(20),
                fee_total INT DEFAULT 45000, fee_paid INT DEFAULT 0
            )
        """)
        
        try:
            cursor.execute("ALTER TABLE students ADD COLUMN fee_total INT DEFAULT 45000")
            cursor.execute("ALTER TABLE students ADD COLUMN fee_paid INT DEFAULT 0")
        except:
            pass

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS rooms (
                room_no VARCHAR(20) PRIMARY KEY, gender VARCHAR(20), 
                bed1 VARCHAR(50) DEFAULT 'NA', bed2 VARCHAR(50) DEFAULT 'NA', bed3 VARCHAR(50) DEFAULT 'NA'
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS inouttime (
                id INT AUTO_INCREMENT PRIMARY KEY, hostel_id VARCHAR(50), purpose VARCHAR(255), 
                out_time VARCHAR(50), in_time VARCHAR(50) DEFAULT 'NOT RETURNED', remark VARCHAR(50) DEFAULT 'PENDING'
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS visitors (
                id INT AUTO_INCREMENT PRIMARY KEY, student_name VARCHAR(100), visitor_name VARCHAR(100), 
                contact VARCHAR(20), reason VARCHAR(255), address VARCHAR(255), visit_date VARCHAR(50)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS leaves (
                id INT AUTO_INCREMENT PRIMARY KEY, hostel_id VARCHAR(50), name VARCHAR(100), 
                room_no VARCHAR(20), mobile VARCHAR(20), reason VARCHAR(255), leave_date VARCHAR(50), return_date VARCHAR(50)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS complaints (
                id INT AUTO_INCREMENT PRIMARY KEY, student_id VARCHAR(50), category VARCHAR(50), 
                issue TEXT, status VARCHAR(20) DEFAULT 'PENDING', log_date VARCHAR(50)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS mess_menu (
                day VARCHAR(20) PRIMARY KEY, breakfast TEXT, lunch TEXT, dinner TEXT
            )
        """)
        
        cursor.execute("SELECT COUNT(*) FROM mess_menu")
        if cursor.fetchone()[0] == 0:
            days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
            for d in days:
                cursor.execute("INSERT INTO mess_menu (day, breakfast, lunch, dinner) VALUES (%s, 'Not Set', 'Not Set', 'Not Set')", (d,))

        conn.commit()
    except Exception as e:
        print(f"DB Error: {e}")
    finally:
        if 'conn' in locals() and conn.is_connected():
            conn.close()