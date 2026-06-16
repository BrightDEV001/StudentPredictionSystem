from flask import Flask, render_template, request, jsonify, redirect, url_for, session, send_file
import mysql.connector
import numpy as np
import joblib
import json
import os
from tensorflow import keras
from datetime import datetime
import io

app = Flask(__name__)
app.secret_key = 'fuo_prediction_system_2025'

# Database configuration
config = {
    'host': os.environ.get('MYSQLHOST', 'sql10.freesqldatabase.com'),
    'user': os.environ.get('MYSQLUSER', 'sql10830446'),
    'password': os.environ.get('MYSQLPASSWORD', 'ZcHpQfp3Jy'),
    'database': os.environ.get('MYSQLDATABASE', 'sql10830446'),
    'port': int(os.environ.get('MYSQLPORT', 3306))
}

# Load trained model and preprocessors
model      = keras.models.load_model('models/ann_model.keras')
scaler     = joblib.load('models/scaler.pkl')
le_state   = joblib.load('models/le_state.pkl')
le_school  = joblib.load('models/le_school.pkl')
le_dept    = joblib.load('models/le_department.pkl')

# Load metrics
with open('models/metrics.json') as f:
    metrics = json.load(f)

# ── HELPERS ──────────────────────────────────────────────────
def get_db():
    return mysql.connector.connect(**config)

def classify_cgpa(cgpa):
    if cgpa >= 4.50: return 'First Class'
    elif cgpa >= 3.50: return 'Second Class Upper'
    elif cgpa >= 2.40: return 'Second Class Lower'
    elif cgpa >= 1.50: return 'Third Class'
    else: return 'Pass'

def classify_color(cgpa):
    if cgpa >= 4.50: return 'success'
    elif cgpa >= 3.50: return 'primary'
    elif cgpa >= 2.40: return 'warning'
    elif cgpa >= 1.50: return 'danger'
    else: return 'secondary'

grade_map   = {'A': 5, 'B': 4, 'C': 3, 'D': 2, 'E': 1, 'F': 0}
states_list = ['Abia','Adamawa','Akwa Ibom','Anambra','Bauchi','Bayelsa','Benue','Borno',
               'Cross River','Delta','Ebonyi','Edo','Ekiti','Enugu','FCT','Gombe','Imo',
               'Jigawa','Kaduna','Kano','Katsina','Kebbi','Kogi','Kwara','Lagos','Nasarawa',
               'Niger','Ogun','Ondo','Osun','Oyo','Plateau','Rivers','Sokoto','Taraba',
               'Yobe','Zamfara']
school_types  = ['Federal Government College','Mission School','Private','Public']
departments   = ['Biology','Business Administration','Chemistry','Computer Science',
                 'Economics','Education','Engineering','Geology','Law','Mathematics',
                 'Medicine','Nursing','Pharmacy','Physics','Psychology','Sociology']

# ── AUTH ROUTES ──────────────────────────────────────────────
@app.route('/')
def index():
    if 'user' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET','POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        import hashlib
        password = hashlib.md5(password.encode()).hexdigest()
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            
           "SELECT * FROM admission_officers WHERE username=%s AND password=%s",
            (username, password)
        )
        user = cursor.fetchone()
        db.close()
        if user:
            session['user'] = user['username']
            session['name'] = user['full_name']
            return redirect(url_for('dashboard'))
        else:
            error = 'Invalid username or password.'
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ── DASHBOARD ────────────────────────────────────────────────
@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT COUNT(*) as total FROM predictions")
    total = cursor.fetchone()['total']
    cursor.execute("SELECT COUNT(*) as fc FROM predictions WHERE classification='First Class'")
    fc = cursor.fetchone()['fc']
    cursor.execute("SELECT COUNT(*) as at_risk FROM predictions WHERE predicted_cgpa < 2.40")
    at_risk = cursor.fetchone()['at_risk']
    cursor.execute("SELECT AVG(predicted_cgpa) as avg_cgpa FROM predictions")
    avg = cursor.fetchone()['avg_cgpa'] or 0
    cursor.execute("""
    SELECT p.*, s.first_name, s.last_name, s.department
    FROM predictions p
    JOIN students s ON p.student_id = s.student_id
    ORDER BY p.created_at DESC LIMIT 5
""")
    recent = cursor.fetchall()
    db.close()
    return render_template('dashboard.html',
        name=session['name'], total=total, fc=fc,
        at_risk=at_risk, avg=round(avg,2),
        recent=recent, metrics=metrics)

# ── PREDICT ──────────────────────────────────────────────────
@app.route('/predict', methods=['GET','POST'])
def predict():
    if 'user' not in session:
        return redirect(url_for('login'))
    result = None
    if request.method == 'POST':
        f = request.form
        # Encode inputs
        state_enc  = le_state.transform([f['state_of_origin']])[0]  \
                     if f['state_of_origin'] in le_state.classes_ else 0
        school_enc = le_school.transform([f['school_type']])[0]     \
                     if f['school_type'] in le_school.classes_ else 0
        dept_enc   = le_dept.transform([f['department']])[0]        \
                     if f['department'] in le_dept.classes_ else 0

        features = np.array([[
            int(f['olevel_sitting']),
            grade_map.get(f['olevel_math_grade'], 0),
            grade_map.get(f['olevel_english_grade'], 0),
            int(f['olevel_credits']),
            int(f['utme_score']),
            int(f['utme_subject_alignment']),
            1 if f['gender'] == 'Male' else 0,
            int(f['age_at_admission']),
            state_enc, school_enc, dept_enc,
            int(f['admission_year']),
            1 if f.get('academic_awards') else 0
        ]])

        scaled   = scaler.transform(features)
        cgpa     = float(model.predict(scaled)[0][0])
        cgpa     = round(max(1.0, min(5.0, cgpa)), 2)
        category = classify_cgpa(cgpa)
        color    = classify_color(cgpa)

        # Save to DB
        db = get_db()
        cursor = db.cursor()
        cursor.execute("""
    SELECT student_id FROM students
    WHERE first_name=%s AND last_name=%s
    ORDER BY student_id DESC LIMIT 1
""", (f['first_name'], f['last_name']))
        row = cursor.fetchone()
        student_id = row[0] if row else None

        if student_id:
            cursor.execute("""
                INSERT INTO predictions
                (student_id, predicted_cgpa, classification, predicted_by, created_at)
                VALUES (%s, %s, %s, %s, %s)
            """, (student_id, cgpa, category, session['user'], datetime.now()))
            db.commit()
        db.close()

        result = {
            'cgpa': cgpa, 'category': category, 'color': color,
            'name': f"{f['first_name']} {f['last_name']}",
            'department': f['department']
        }

    return render_template('predict.html',
        result=result, states=states_list,
        school_types=school_types, departments=departments)

# ── REPORTS ──────────────────────────────────────────────────
@app.route('/reports')
def reports():
    if 'user' not in session:
        return redirect(url_for('login'))
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
    SELECT p.*, s.first_name, s.last_name, s.department,
           s.utme_score, s.state_of_origin
    FROM predictions p
    JOIN students s ON p.student_id = s.student_id
    ORDER BY p.created_at DESC
""")
    predictions = cursor.fetchall()
    cursor.execute("""
        SELECT classification, COUNT(*) as count
        FROM predictions GROUP BY classification
    """)
    dist = cursor.fetchall()
    db.close()
    return render_template('reports.html',
        predictions=predictions, dist=dist)

# ── PDF EXPORT ───────────────────────────────────────────────
@app.route('/export_pdf/<int:pred_id>')
def export_pdf(pred_id):
    if 'user' not in session:
        return redirect(url_for('login'))
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
    SELECT p.*, s.first_name, s.last_name, s.department,
           s.utme_score, s.olevel_math_grade, s.olevel_english_grade,
           s.state_of_origin, s.school_type, s.gender, s.age_at_admission
    FROM predictions p
    JOIN students s ON p.student_id = s.student_id
    WHERE p.id = %s
""", (pred_id,))
    data = cursor.fetchone()
    db.close()

    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm

    buffer = io.BytesIO()
    doc    = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story  = []

    title_style = ParagraphStyle('title', parent=styles['Title'],
                                  fontSize=16, textColor=colors.darkblue)
    story.append(Paragraph("Federal University Otuoke", title_style))
    story.append(Paragraph("Student Performance Prediction Report", styles['Title']))
    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%B %d, %Y %H:%M')}", styles['Normal']))
    story.append(Spacer(1, 0.5*cm))

    table_data = [
        ['Field', 'Details'],
        ['Student Name',    f"{data['first_name']} {data['last_name']}"],
        ['Department',      data['department']],
        ['Gender',          data['gender']],
        ['Age at Admission',str(data['age_at_admission'])],
        ['State of Origin', data['state_of_origin']],
        ['School Type',     data['school_type']],
        ['UTME Score',      str(data['utme_score'])],
        ['Math Grade',      data['olevel_math_grade']],
        ['English Grade',   data['olevel_english_grade']],
        ['Predicted CGPA',  str(data['predicted_cgpa'])],
        ['Classification',  data['classification']],
        ['Predicted By',    data['predicted_by']],
    ]

    t = Table(table_data, colWidths=[6*cm, 10*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.darkblue),
        ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
        ('FONTNAME',   (0,0), (-1,0), 'Helvetica-Bold'),
        ('BACKGROUND', (0,1), (0,-1), colors.lightblue),
        ('GRID',       (0,0), (-1,-1), 0.5, colors.grey),
        ('FONTSIZE',   (0,0), (-1,-1), 11),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.lightgrey]),
    ]))
    story.append(t)
    doc.build(story)
    buffer.seek(0)
    return send_file(buffer, as_attachment=True,
                     download_name=f"prediction_{pred_id}.pdf",
                     mimetype='application/pdf')

if __name__ == '__main__':
    app.run(debug=True)