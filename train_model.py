import mysql.connector
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
import joblib
import json
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
warnings.filterwarnings('ignore')

# Database configuration
config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'root',
    'database': 'student_prediction_db'
}

print("="*60)
print("ANN MODEL TRAINING - FUO STUDENT PERFORMANCE PREDICTOR")
print("="*60)

# ── 1. LOAD DATA FROM DATABASE ──────────────────────────────
print("\n[1/7] Loading data from database...")
connection = mysql.connector.connect(**config)
query = """
    SELECT olevel_sitting, olevel_math_grade, olevel_english_grade,
           olevel_credits, utme_score, utme_subject_alignment,
           gender, age_at_admission, state_of_origin, school_type,
           department, admission_year, academic_awards, predicted_cgpa
    FROM students
"""
df = pd.read_sql(query, connection)
connection.close()
print(f"✓ Loaded {len(df)} student records")

# ── 2. PREPROCESS DATA ───────────────────────────────────────
print("\n[2/7] Preprocessing data...")

# Encode grade letters to numbers
grade_map = {'A': 5, 'B': 4, 'C': 3, 'D': 2, 'E': 1, 'F': 0}
df['olevel_math_grade']    = df['olevel_math_grade'].map(grade_map)
df['olevel_english_grade'] = df['olevel_english_grade'].map(grade_map)

# Encode gender
df['gender'] = (df['gender'] == 'Male').astype(int)

# Encode academic_awards
df['academic_awards'] = df['academic_awards'].notna().astype(int)

# Label encode categorical columns
le_state      = LabelEncoder()
le_school     = LabelEncoder()
le_department = LabelEncoder()

df['state_of_origin'] = le_state.fit_transform(df['state_of_origin'])
df['school_type']     = le_school.fit_transform(df['school_type'])
df['department']      = le_department.fit_transform(df['department'])

# Save encoders for use during prediction
joblib.dump(le_state,      'models/le_state.pkl')
joblib.dump(le_school,     'models/le_school.pkl')
joblib.dump(le_department, 'models/le_department.pkl')

print("✓ Categorical variables encoded")

# ── 3. SPLIT FEATURES AND TARGET ────────────────────────────
print("\n[3/7] Splitting features and target...")
feature_cols = [
    'olevel_sitting', 'olevel_math_grade', 'olevel_english_grade',
    'olevel_credits', 'utme_score', 'utme_subject_alignment',
    'gender', 'age_at_admission', 'state_of_origin', 'school_type',
    'department', 'admission_year', 'academic_awards'
]

X = df[feature_cols].values
y = df['predicted_cgpa'].values

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)
print(f"✓ Training set: {len(X_train)} | Test set: {len(X_test)}")

# ── 4. SCALE FEATURES ────────────────────────────────────────
print("\n[4/7] Scaling features...")
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled  = scaler.transform(X_test)
joblib.dump(scaler, 'models/scaler.pkl')
print("✓ Features scaled and scaler saved")

# ── 5. BUILD ANN MODEL ───────────────────────────────────────
print("\n[5/7] Building ANN architecture...")
import os
os.makedirs('models', exist_ok=True)

model = keras.Sequential([
    layers.Dense(128, activation='relu', input_shape=(13,)),
    layers.Dropout(0.2),
    layers.Dense(64, activation='relu'),
    layers.Dropout(0.2),
    layers.Dense(32, activation='relu'),
    layers.Dense(1, activation='linear')
])

model.compile(
    optimizer=keras.optimizers.Adam(learning_rate=0.001),
    loss='mse',
    metrics=['mae']
)

model.summary()
print("✓ ANN model built")

# ── 6. TRAIN MODEL ───────────────────────────────────────────
print("\n[6/7] Training model (this may take a minute)...")
early_stop = keras.callbacks.EarlyStopping(
    monitor='val_loss', patience=15, restore_best_weights=True
)

history = model.fit(
    X_train_scaled, y_train,
    validation_split=0.2,
    epochs=200,
    batch_size=32,
    callbacks=[early_stop],
    verbose=1
)

model.save('models/ann_model.keras')
print("✓ Model trained and saved")

# ── 7. EVALUATE MODEL ────────────────────────────────────────
print("\n[7/7] Evaluating model...")
y_pred = model.predict(X_test_scaled).flatten()

mse  = mean_squared_error(y_test, y_pred)
rmse = np.sqrt(mse)
mae  = mean_absolute_error(y_test, y_pred)
r2   = r2_score(y_test, y_pred)

print(f"\n  MSE  : {mse:.4f}")
print(f"  RMSE : {rmse:.4f}")
print(f"  MAE  : {mae:.4f}")
print(f"  R²   : {r2:.4f}")

# Save metrics for chapter 4
metrics = {'MSE': round(mse,4), 'RMSE': round(rmse,4),
           'MAE': round(mae,4),  'R2':   round(r2,4)}
with open('models/metrics.json', 'w') as f:
    json.dump(metrics, f)

# ── PLOT TRAINING HISTORY ────────────────────────────────────
os.makedirs('static/charts', exist_ok=True)

plt.figure(figsize=(10, 4))
plt.subplot(1, 2, 1)
plt.plot(history.history['loss'],     label='Train Loss')
plt.plot(history.history['val_loss'], label='Val Loss')
plt.title('Model Loss (MSE)')
plt.xlabel('Epoch'); plt.ylabel('Loss')
plt.legend()

plt.subplot(1, 2, 2)
plt.plot(history.history['mae'],     label='Train MAE')
plt.plot(history.history['val_mae'], label='Val MAE')
plt.title('Model MAE')
plt.xlabel('Epoch'); plt.ylabel('MAE')
plt.legend()

plt.tight_layout()
plt.savefig('static/charts/training_history.png', dpi=150)
plt.close()
print("✓ Training chart saved")

# ── ACTUAL vs PREDICTED PLOT ─────────────────────────────────
plt.figure(figsize=(6, 6))
plt.scatter(y_test, y_pred, alpha=0.3, color='steelblue')
plt.plot([1, 5], [1, 5], 'r--')
plt.xlabel('Actual CGPA')
plt.ylabel('Predicted CGPA')
plt.title('Actual vs Predicted CGPA')
plt.tight_layout()
plt.savefig('static/charts/actual_vs_predicted.png', dpi=150)
plt.close()
print("✓ Actual vs Predicted chart saved")

print("\n" + "="*60)
print("✓ TRAINING COMPLETE! MODEL IS READY.")
print("="*60)