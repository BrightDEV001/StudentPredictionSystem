import mysql.connector
from mysql.connector import Error

# MySQL connection details
config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'root',  # The password you set during MySQL installation
    'port': 3306
}

try:
    # Connect to MySQL
    connection = mysql.connector.connect(**config)
    cursor = connection.cursor()
    
    # Create database
    print("Creating database: student_prediction_db...")
    cursor.execute("DROP DATABASE IF EXISTS student_prediction_db")
    cursor.execute("CREATE DATABASE student_prediction_db")
    print("✓ Database created successfully!")
    
    # Select the database
    cursor.execute("USE student_prediction_db")
    
    # Create students table
    print("\nCreating students table...")
    cursor.execute("""
        CREATE TABLE students (
            student_id INT AUTO_INCREMENT PRIMARY KEY,
            jamb_number VARCHAR(50) UNIQUE,
            first_name VARCHAR(100),
            last_name VARCHAR(100),
            email VARCHAR(100),
            
            -- Academic Background
            olevel_sitting INT,  -- 1 for first sitting, 2 for second sitting
            olevel_math_grade VARCHAR(2),
            olevel_english_grade VARCHAR(2),
            olevel_credits INT,
            
            -- Entrance Exam
            utme_score INT,
            utme_subject_alignment INT,  -- 1 if subjects match course, 0 otherwise
            
            -- Demographics
            gender VARCHAR(10),  -- Male or Female
            age_at_admission INT,
            state_of_origin VARCHAR(50),
            school_type VARCHAR(50),  -- Private, Public, Federal Government College, Mission School
            
            -- Institutional
            department VARCHAR(100),
            admission_year INT,
            admission_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            
            -- Optional
            academic_awards TEXT,
            previous_cgpa DECIMAL(3, 2),
            
            -- Status
            prediction_made BOOLEAN DEFAULT FALSE,
            predicted_cgpa DECIMAL(3, 2),
            
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    print("✓ Students table created!")
    
    # Create predictions table
    print("Creating predictions table...")
    cursor.execute("""
        CREATE TABLE predictions (
            prediction_id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT,
            predicted_cgpa DECIMAL(3, 2),
            performance_class VARCHAR(50),  -- First Class, Second Class Upper, etc.
            confidence_level DECIMAL(5, 2),
            prediction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)
    print("✓ Predictions table created!")
    
    # Create model_info table
    print("Creating model_info table...")
    cursor.execute("""
        CREATE TABLE model_info (
            model_id INT AUTO_INCREMENT PRIMARY KEY,
            model_name VARCHAR(100),
            training_date TIMESTAMP,
            accuracy DECIMAL(5, 2),
            mse DECIMAL(10, 6),
            rmse DECIMAL(10, 6),
            r_squared DECIMAL(5, 2),
            total_training_samples INT,
            model_version VARCHAR(50),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    print("✓ Model info table created!")
    
    # Create users table for login
    print("Creating users table...")
    cursor.execute("""
        CREATE TABLE users (
            user_id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(50) UNIQUE,
            password VARCHAR(255),
            full_name VARCHAR(100),
            email VARCHAR(100),
            role VARCHAR(50),  -- admin, officer
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    print("✓ Users table created!")
    
    # Insert default admin user
    print("Creating default admin user...")
    cursor.execute("""
        INSERT INTO users (username, password, full_name, email, role)
        VALUES ('admin', 'admin123', 'Administrator', 'admin@fuo.edu.ng', 'admin')
    """)
    print("✓ Default admin user created!")
    print("   Username: admin")
    print("   Password: admin123")
    
    # Commit all changes
    connection.commit()
    
    print("\n" + "="*50)
    print("✓ DATABASE SETUP COMPLETED SUCCESSFULLY!")
    print("="*50)
    print("\nDatabase: student_prediction_db")
    print("Tables created: students, predictions, model_info, users")
    print("\nYou can now run the next scripts!")
    
except Error as e:
    print(f"Error: {e}")
    
finally:
    if connection.is_connected():
        cursor.close()
        connection.close()
        print("\nDatabase connection closed.")