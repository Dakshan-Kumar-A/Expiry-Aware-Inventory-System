import numpy as np
import pandas as pd
import pickle
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report, roc_auc_score
)
from sklearn.model_selection import cross_val_score, GridSearchCV
import xgboost as xgb
from pymongo import MongoClient
import warnings
warnings.filterwarnings('ignore')

print("=" * 80)
print("EXPIRY PREDICTION MODEL TRAINING")
print("=" * 80)

# -------------------------------
# STEP 0: MongoDB Connection
# -------------------------------
try:
    client = MongoClient('mongodb://localhost:27017/')
    db = client['App']  # ✅ Use your actual DB name
    print("\n✓ Connected to MongoDB (Database: App)")
except Exception as e:
    print(f"\n❌ MongoDB connection failed: {e}")
    exit(1)

# -------------------------------
# STEP 1: Load Training Data
# -------------------------------
print("\n[1] Loading Training Data...")

try:
    X_train = np.load('X_train.npy', allow_pickle=True)
    X_test = np.load('X_test.npy', allow_pickle=True)
    y_train = np.load('y_train.npy', allow_pickle=True)
    y_test = np.load('y_test.npy', allow_pickle=True)
    feature_names = np.load('feature_names.npy', allow_pickle=True)

    # Convert object dtype to float if needed
    if X_train.dtype == 'O':
        X_train = X_train.astype(float)
        X_test = X_test.astype(float)

    print(f"   ✓ Training samples: {X_train.shape[0]}")
    print(f"   ✓ Testing samples: {X_test.shape[0]}")
    print(f"   ✓ Features: {X_train.shape[1]}")
    print(f"   ✓ Feature names loaded: {len(feature_names)}")

except Exception as e:
    print(f"   ❌ Error loading data: {e}")
    print("   Please run data_preprocessing.py first.")
    exit(1)

# -------------------------------
# STEP 2: Train Multiple Models
# -------------------------------
print("\n[2] Training Multiple Models...")

models = {
    'XGBoost': xgb.XGBClassifier(
        n_estimators=100,
        random_state=42,
        eval_metric='logloss',
        max_depth=7,
        learning_rate=0.1,
        use_label_encoder=False
    )
}

results = {}

for name, model in models.items():
    print(f"\n   Training {name}...")
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    y_pred_proba = model.predict_proba(X_test)[:, 1]

    accuracy = accuracy_score(y_test, y_pred)
    precision = precision_score(y_test, y_pred, zero_division=0)
    recall = recall_score(y_test, y_pred, zero_division=0)
    f1 = f1_score(y_test, y_pred, zero_division=0)
    roc_auc = roc_auc_score(y_test, y_pred_proba)
    cv_scores = cross_val_score(model, X_train, y_train, cv=5, scoring='accuracy')

    results[name] = {
        'model': model,
        'accuracy': accuracy,
        'precision': precision,
        'recall': recall,
        'f1': f1,
        'roc_auc': roc_auc,
        'cv_mean': cv_scores.mean(),
        'cv_std': cv_scores.std(),
        'y_pred': y_pred
    }

    print(f"      Accuracy: {accuracy:.4f}")
    print(f"      Precision: {precision:.4f}")
    print(f"      Recall: {recall:.4f}")
    print(f"      F1-Score: {f1:.4f}")
    print(f"      ROC-AUC: {roc_auc:.4f}")
    print(f"      CV Score: {cv_scores.mean():.4f} (+/- {cv_scores.std():.4f})")

# -------------------------------
# STEP 3: Select Best Model
# -------------------------------
print("\n[3] Selecting Best Model...")
best_model_name = max(results, key=lambda x: results[x]['f1'])
best_model = results[best_model_name]['model']

print(f"\n   ✓ Best Model: {best_model_name}")
print(f"   - Accuracy: {results[best_model_name]['accuracy']:.4f}")
print(f"   - Precision: {results[best_model_name]['precision']:.4f}")
print(f"   - Recall: {results[best_model_name]['recall']:.4f}")
print(f"   - F1-Score: {results[best_model_name]['f1']:.4f}")
print(f"   - ROC-AUC: {results[best_model_name]['roc_auc']:.4f}")

# -------------------------------
# STEP 4: Hyperparameter Tuning
# -------------------------------
print("\n[4] Hyperparameter Tuning for Best Model...")

if best_model_name == 'Random Forest':
    param_grid = {
        'n_estimators': [100, 150, 200],
        'max_depth': [10, 15, 20],
        'min_samples_split': [2, 5, 10]
    }
    base_model = RandomForestClassifier(random_state=42, n_jobs=-1)
elif best_model_name == 'XGBoost':
    param_grid = {
        'n_estimators': [100, 150, 200],
        'max_depth': [5, 7, 10],
        'learning_rate': [0.01, 0.1, 0.2]
    }
    base_model = xgb.XGBClassifier(random_state=42, eval_metric='logloss', use_label_encoder=False)
else:  # Gradient Boosting
    param_grid = {
        'n_estimators': [100, 150, 200],
        'learning_rate': [0.05, 0.1, 0.2],
        'max_depth': [3, 5, 7]
    }
    base_model = GradientBoostingClassifier(random_state=42)

print(f"   Tuning {best_model_name}...")
grid_search = GridSearchCV(
    base_model,
    param_grid,
    cv=3,
    scoring='f1',
    n_jobs=-1,
    verbose=0
)
grid_search.fit(X_train, y_train)

tuned_model = grid_search.best_estimator_
print(f"   ✓ Best Parameters: {grid_search.best_params_}")

# -------------------------------
# STEP 5: Evaluate Tuned Model
# -------------------------------
y_pred_tuned = tuned_model.predict(X_test)
y_pred_proba_tuned = tuned_model.predict_proba(X_test)[:, 1]

tuned_accuracy = accuracy_score(y_test, y_pred_tuned)
tuned_precision = precision_score(y_test, y_pred_tuned, zero_division=0)
tuned_recall = recall_score(y_test, y_pred_tuned, zero_division=0)
tuned_f1 = f1_score(y_test, y_pred_tuned, zero_division=0)
tuned_roc_auc = roc_auc_score(y_test, y_pred_proba_tuned)

print(f"\n   ✓ Tuned Model Performance:")
print(f"      Accuracy: {tuned_accuracy:.4f}")
print(f"      Precision: {tuned_precision:.4f}")
print(f"      Recall: {tuned_recall:.4f}")
print(f"      F1-Score: {tuned_f1:.4f}")
print(f"      ROC-AUC: {tuned_roc_auc:.4f}")

# -------------------------------
# STEP 6: Feature Importance
# -------------------------------
print("\n[5] Feature Importance Analysis...")
if hasattr(tuned_model, 'feature_importances_'):
    importances = tuned_model.feature_importances_
    feature_importance_df = pd.DataFrame({
        'Feature': feature_names,
        'Importance': importances
    }).sort_values(by='Importance', ascending=False)

    print("\n   Top 10 Important Features:")
    for _, row in feature_importance_df.head(10).iterrows():
        print(f"      {row['Feature']}: {row['Importance']:.4f}")

# -------------------------------
# STEP 7: Confusion Matrix
# -------------------------------
print("\n[6] Confusion Matrix:")
cm = confusion_matrix(y_test, y_pred_tuned)
print(f"   True Negatives:  {cm[0][0]}")
print(f"   False Positives: {cm[0][1]}")
print(f"   False Negatives: {cm[1][0]}")
print(f"   True Positives:  {cm[1][1]}")

# -------------------------------
# STEP 8: Save Model & Metadata
# -------------------------------
print("\n[7] Saving Model and Artifacts...")

with open('expiry_prediction_model.pkl', 'wb') as f:
    pickle.dump(tuned_model, f)
print("   ✓ Model saved as 'expiry_prediction_model.pkl'")

model_metadata = {
    'model_name': best_model_name,
    'model_type': type(tuned_model).__name__,
    'best_params': grid_search.best_params_,
    'accuracy': tuned_accuracy,
    'precision': tuned_precision,
    'recall': tuned_recall,
    'f1_score': tuned_f1,
    'roc_auc': tuned_roc_auc,
    'training_samples': X_train.shape[0],
    'test_samples': X_test.shape[0],
    'features': list(feature_names),
    'feature_count': len(feature_names),
    'training_date': pd.Timestamp.now().isoformat()
}

with open('model_metadata.pkl', 'wb') as f:
    pickle.dump(model_metadata, f)
print("   ✓ Model metadata saved")

try:
    model_collection = db['model_info']
    model_collection.delete_many({})
    model_collection.insert_one(model_metadata)
    print("   ✓ Model info stored in MongoDB")
except Exception as e:
    print(f"   ⚠ Could not store in MongoDB: {e}")

# -------------------------------
# STEP 9: Model Summary
# -------------------------------
print("\n[8] Model Comparison Summary:")
print("=" * 80)
print(f"{'Model':<20} {'Accuracy':<12} {'Precision':<12} {'Recall':<12} {'F1-Score':<12}")
print("=" * 80)
for name, res in results.items():
    print(f"{name:<20} {res['accuracy']:<12.4f} {res['precision']:<12.4f} "
          f"{res['recall']:<12.4f} {res['f1']:<12.4f}")
print("=" * 80)
print(f"{'FINAL (Tuned)':<20} {tuned_accuracy:<12.4f} {tuned_precision:<12.4f} "
      f"{tuned_recall:<12.4f} {tuned_f1:<12.4f}")
print("=" * 80)

print("\nMODEL TRAINING COMPLETED SUCCESSFULLY 🎯")
print(f"✓ Best Model: {best_model_name} (Tuned)")
print(f"✓ Final Accuracy: {tuned_accuracy:.4f} ({tuned_accuracy*100:.2f}%)")
print(f"✓ Final F1-Score: {tuned_f1:.4f}")
print(f"✓ Model Performance: {'EXCELLENT' if tuned_accuracy >= 0.90 else 'GOOD' if tuned_accuracy >= 0.85 else 'ACCEPTABLE'}")
print("=" * 80)
