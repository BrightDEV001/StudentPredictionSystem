import mysql.connector
db = mysql.connector.connect(host='localhost',user='root',password='root',database='student_prediction_db')
c = db.cursor()

# Check students table columns
c.execute("DESCRIBE students")
columns = c.fetchall()
print("Students table columns:")
for col in columns:
    print(" ", col[0], "-", col[1])