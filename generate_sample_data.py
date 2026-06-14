import mysql.connector
import random
import string
from datetime import datetime

# Database configuration
config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'root',
    'database': 'student_prediction_db'
}

# Sample data lists
first_names = ['Chioma', 'Chukwu', 'Amina', 'David', 'Zainab', 'Emeka', 'Fatima', 'John', 'Mary', 'Ahmed', 
               'Blessing', 'Kunle', 'Aisha', 'Segun', 'Glory', 'Ibrahim', 'Ngozi', 'Victor', 'Hauwa', 'Tunde']

last_names = ['Okonkwo', 'Adeyemi', 'Hassan', 'Nwankwo', 'Ibrahim', 'Oluwaseun', 'Aminu', 'Eze', 
              'Adeleke', 'Muhammad', 'Akpan', 'Oyeyemi', 'Iqbal', 'Okoro', 'Afolayan', 'Bello', 
              'Ekpenyong', 'Agwu', 'Yusuf', 'Okafor']

states = ['Lagos', 'Ogun', 'Bayelsa', 'Rivers', 'Delta', 'Edo', 'Kano', 'Kaduna', 'Katsina', 
          'Sokoto', 'Enugu', 'Anambra', 'Imo', 'Abia', 'Akwa Ibom', 'Cross River', 'Osun', 
          'Ondo', 'Ekiti', 'Kwara', 'Niger', 'Nasarawa', 'Plateau', 'Taraba', 'Adamawa', 'Yobe', 'Borno']

school_types = ['Private', 'Public', 'Federal Government College', 'Mission School']

departments = ['Computer Science', 'Engineering', 'Medicine', 'Law', 'Business Administration',
               'Education', 'Pharmacy', 'Nursing', 'Psychology', 'Sociology', 'Economics',
               'Geology', 'Physics', 'Chemistry', 'Biology', 'Mathematics']

grades = ['A', 'B', 'C', 'D', 'E', 'F']

def generate_jamb_number():
    """Generate a realistic JAMB number"""
    return f"{''.join(random.choices(string.digits, k=7))}"

def generate_realistic_student_data():
    """Generate realistic student records"""
    students = []
    
    for i in range(5000):
        # Basic info
        first_name = random.choice(first_names)
        last_name = random.choice(last_names)
        gender = random.choice(['Male', 'Female'])
        age = random.randint(17, 35)
        state = random.choice(states)
        school_type = random.choice(school_types)
        department = random.choice(departments)
        
        # O'Level info
        olevel_sitting = random.choice([1, 2])  # 1st or 2nd sitting
        olevel_math = random.choice(grades)
        olevel_english = random.choice(grades)
        olevel_credits = random.randint(0, 9)
        
        # UTME info
        utme_score = random.randint(100, 400)  # UTME scores typically 100-400
        utme_alignment = random.choice([0, 1])  # 1 if subjects match course, 0 otherwise
        
        # Admission year
        admission_year = random.choice([2022, 2023, 2024, 2025])
        
        # Academic awards (optional)
        academic_awards = None
        if random.random() > 0.85:  # 15% of students have awards
            academic_awards = "Secondary School Award"
        
        # Create realistic relationship between inputs and CGPA
        # Better students have: better O'Levels, higher UTME, first sitting, better alignment
        grade_points = {'A': 4, 'B': 3.5, 'C': 3, 'D': 2.5, 'E': 2, 'F': 1}
        
        # Calculate predicted CGPA based on features (for training purposes)
        # This creates realistic patterns in the data
        olevel_factor = (grade_points[olevel_math] + grade_points[olevel_english]) / 8  # 0-1
        utme_factor = (utme_score - 100) / 300  # Normalize to 0-1
        sitting_factor = 0.9 if olevel_sitting == 1 else 0.7
        alignment_factor = 1.0 if utme_alignment == 1 else 0.85
        
        # Combine factors to get CGPA (with some randomness)
        base_cgpa = (olevel_factor * 0.25 + utme_factor * 0.4 + sitting_factor * 0.2 + alignment_factor * 0.15) * 5
        noise = random.gauss(0, 0.3)  # Add realistic variation
        predicted_cgpa = max(1.0, min(5.0, base_cgpa + noise))  # Keep between 1.0 and 5.0
        
        # Round to 2 decimal places
        predicted_cgpa = round(predicted_cgpa, 2)
        
        student = {
            'jamb_number': generate_jamb_number(),
            'first_name': first_name,
            'last_name': last_name,
            'email': f"{first_name.lower()}.{last_name.lower()}@student.fuo.edu.ng",
            'olevel_sitting': olevel_sitting,
            'olevel_math_grade': olevel_math,
            'olevel_english_grade': olevel_english,
            'olevel_credits': olevel_credits,
            'utme_score': utme_score,
            'utme_subject_alignment': utme_alignment,
            'gender': gender,
            'age_at_admission': age,
            'state_of_origin': state,
            'school_type': school_type,
            'department': department,
            'admission_year': admission_year,
            'academic_awards': academic_awards,
            'previous_cgpa': None,
            'predicted_cgpa': predicted_cgpa
        }
        
        students.append(student)
        
        # Print progress
        if (i + 1) % 500 == 0:
            print(f"Generated {i + 1} student records...")
    
    return students

def insert_students_into_db(students):
    """Insert generated students into database"""
    try:
        connection = mysql.connector.connect(**config)
        cursor = connection.cursor()
        
        print(f"\nInserting {len(students)} student records into database...")
        
        insert_query = """
            INSERT INTO students (jamb_number, first_name, last_name, email, olevel_sitting,
                                 olevel_math_grade, olevel_english_grade, olevel_credits,
                                 utme_score, utme_subject_alignment, gender, age_at_admission,
                                 state_of_origin, school_type, department, admission_year,
                                 academic_awards, previous_cgpa, predicted_cgpa)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        # Insert in batches
        batch_size = 100
        for i in range(0, len(students), batch_size):
            batch = students[i:i+batch_size]
            
            for student in batch:
                values = (
                    student['jamb_number'], student['first_name'], student['last_name'],
                    student['email'], student['olevel_sitting'], student['olevel_math_grade'],
                    student['olevel_english_grade'], student['olevel_credits'],
                    student['utme_score'], student['utme_subject_alignment'],
                    student['gender'], student['age_at_admission'],
                    student['state_of_origin'], student['school_type'],
                    student['department'], student['admission_year'],
                    student['academic_awards'], student['previous_cgpa'],
                    student['predicted_cgpa']
                )
                cursor.execute(insert_query, values)
            
            connection.commit()
            print(f"Inserted {min(i + batch_size, len(students))} records...")
        
        print(f"\n✓ All {len(students)} student records inserted successfully!")
        
        # Show some statistics
        cursor.execute("SELECT COUNT(*) FROM students")
        total_students = cursor.fetchone()[0]
        
        cursor.execute("SELECT AVG(predicted_cgpa) FROM students")
        avg_cgpa = cursor.fetchone()[0]
        
        print(f"\nDatabase Statistics:")
        print(f"  Total students: {total_students}")
        print(f"  Average predicted CGPA: {avg_cgpa:.2f}")
        
        cursor.close()
        connection.close()
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    print("="*50)
    print("SAMPLE DATA GENERATOR FOR ANN TRAINING")
    print("="*50)
    
    print("\nGenerating 5000 realistic student records...")
    students = generate_realistic_student_data()
    
    print(f"\n✓ Generated {len(students)} student records")
    
    print("\nInserting into database...")
    insert_students_into_db(students)
    
    print("\n" + "="*50)
    print("✓ DATA GENERATION COMPLETED!")
    print("="*50)