from flask_mysqldb import MySQL
import bcrypt
from datetime import datetime

mysql = MySQL()

def init_db(app):
    mysql.init_app(app)


# ------------------------- USER TABLE -------------------------
class User:
    @staticmethod
    def create_table():
        conn = mysql.connection
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                email VARCHAR(255) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                user_type ENUM('admin', 'staff', 'parent') NOT NULL,
                phone VARCHAR(20),
                carings_id VARCHAR(100),
                address TEXT,
                status ENUM('pending', 'verified', 'rejected') DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()

    @staticmethod
    def create_user(name, email, password, user_type, phone=None, carings_id=None, address=None):
        conn = mysql.connection
        cursor = conn.cursor()
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        cursor.execute('''
            INSERT INTO users (name, email, password, user_type, phone, carings_id, address)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        ''', (name, email, hashed_password, user_type, phone, carings_id, address))
        conn.commit()
        return cursor.lastrowid

    @staticmethod
    def get_user_by_email(email):
        conn = mysql.connection
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE email = %s', (email,))
        return cursor.fetchone()

    @staticmethod
    def get_user_by_id(user_id):
        conn = mysql.connection
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE id = %s', (user_id,))
        return cursor.fetchone()

    @staticmethod
    def verify_password(stored_password, provided_password):
        return bcrypt.checkpw(provided_password.encode('utf-8'), stored_password.encode('utf-8'))


# ------------------------- CHILD TABLE -------------------------
class Child:
    @staticmethod
    def create_table():
        conn = mysql.connection
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS children (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                date_of_birth DATE NOT NULL,
                gender ENUM('male', 'female') NOT NULL,
                background TEXT,
                special_needs TEXT,
                status ENUM('available', 'pending', 'adopted') DEFAULT 'available',
                photo_url VARCHAR(500),
                joined_date DATE,
                adopted_date DATE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()

    @staticmethod
    def create_child(name, date_of_birth, gender, background=None, special_needs=None, photo_url=None, joined_date=None):
        conn = mysql.connection
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO children (name, date_of_birth, gender, background, special_needs, photo_url, joined_date)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        ''', (name, date_of_birth, gender, background, special_needs, photo_url, joined_date or datetime.now().date()))
        conn.commit()
        return cursor.lastrowid

    @staticmethod
    def get_all_children():
        conn = mysql.connection
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM children ORDER BY created_at DESC')
        return cursor.fetchall()

    @staticmethod
    def get_child_by_id(child_id):
        conn = mysql.connection
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM children WHERE id = %s', (child_id,))
        return cursor.fetchone()


# ------------------------- ADOPTION APPLICATION TABLE -------------------------
class AdoptionApplication:
    @staticmethod
    def create_table():
        conn = mysql.connection
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS adoption_applications (
                id INT AUTO_INCREMENT PRIMARY KEY,
                parent_id INT NOT NULL,
                child_id INT NOT NULL,
                application_date DATE NOT NULL,
                status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
                assigned_staff_id INT,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (parent_id) REFERENCES users(id),
                FOREIGN KEY (child_id) REFERENCES children(id),
                FOREIGN KEY (assigned_staff_id) REFERENCES users(id)
            )
        ''')
        conn.commit()

    @staticmethod
    def create_application(parent_id, child_id, notes=None):
        conn = mysql.connection
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO adoption_applications (parent_id, child_id, application_date, notes)
            VALUES (%s, %s, %s, %s)
        ''', (parent_id, child_id, datetime.now().date(), notes))
        conn.commit()
        return cursor.lastrowid


# ------------------------- DOCUMENT TABLE -------------------------
class Document:
    @staticmethod
    def create_table():
        conn = mysql.connection
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS documents (
                id INT AUTO_INCREMENT PRIMARY KEY,
                parent_id INT NOT NULL,
                document_type VARCHAR(255) NOT NULL,
                file_name VARCHAR(500) NOT NULL,
                file_path VARCHAR(500) NOT NULL,
                status ENUM('pending', 'verified', 'rejected') DEFAULT 'pending',
                submitted_date DATE NOT NULL,
                verified_by INT,
                verified_date DATE,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (parent_id) REFERENCES users(id),
                FOREIGN KEY (verified_by) REFERENCES users(id)
            )
        ''')
        conn.commit()


# ------------------------- HOME VISIT TABLE -------------------------
class HomeVisit:
    @staticmethod
    def create_table():
        conn = mysql.connection
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS home_visits (
                id INT AUTO_INCREMENT PRIMARY KEY,
                parent_id INT NOT NULL,
                staff_id INT NOT NULL,
                visit_date DATETIME NOT NULL,
                purpose TEXT NOT NULL,
                status ENUM('scheduled', 'completed', 'cancelled') DEFAULT 'scheduled',
                report TEXT,
                report_date DATE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (parent_id) REFERENCES users(id),
                FOREIGN KEY (staff_id) REFERENCES users(id)
            )
        ''')
        conn.commit()


# ------------------------- STAFF ASSIGNMENT TABLE -------------------------
class StaffAssignment:
    @staticmethod
    def create_table():
        conn = mysql.connection
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS staff_assignments (
                id INT AUTO_INCREMENT PRIMARY KEY,
                staff_id INT NOT NULL,
                parent_id INT NOT NULL,
                assignment_type VARCHAR(255) NOT NULL,
                description TEXT,
                deadline DATE,
                status ENUM('pending', 'in-progress', 'completed') DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (staff_id) REFERENCES users(id),
                FOREIGN KEY (parent_id) REFERENCES users(id)
            )
        ''')
        conn.commit()


# ------------------------- HEALTH RECORD TABLE (FIXED) -------------------------
class HealthRecord:
    @staticmethod
    def create_table():
        conn = mysql.connection
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS health_records (
                id INT AUTO_INCREMENT PRIMARY KEY,
                child_id INT NOT NULL,
                record_date DATE NOT NULL,
                health_condition VARCHAR(255) NOT NULL,
                treatment TEXT,
                doctor VARCHAR(255),
                status ENUM('scheduled', 'completed', 'cancelled') DEFAULT 'scheduled',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (child_id) REFERENCES children(id)
            )
        ''')
        conn.commit()


# ------------------------- INIT ALL TABLES -------------------------
def init_tables():
    User.create_table()
    Child.create_table()
    AdoptionApplication.create_table()
    Document.create_table()
    HomeVisit.create_table()
    StaffAssignment.create_table()
    HealthRecord.create_table()
