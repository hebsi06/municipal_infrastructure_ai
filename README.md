
# Municipal Infrastructure AI — 100% Implementation

Title:
AI Driven Decision Intelligence For Sustainable Municipal Infrastructure Prioritization

## Main stack
- Python
- Flask
- HTML / CSS / JavaScript
- Pandas / NumPy
- Scikit-learn
- Joblib

## Algorithms implemented
1. StandardScaler
2. Random Forest Regressor — Priority Prediction
3. Random Forest Regressor — Future Demand Prediction
4. Random Forest Regressor — Future Condition Prediction
5. Random Forest Classifier — Risk Assessment
6. Random Forest Feature Importance — Explainable AI
7. Weighted Sum Model — Multi-Objective Optimization
8. Rule-Based Decision Logic — Decision Recommendation

# AI-Driven Decision Intelligence for Municipal Infrastructure

🚀 **Live Website:** https://municipal-infrastructure-ai-i5mc.onrender.com/

An AI-powered decision-support system for prioritizing municipal infrastructure projects using risk assessment, future prediction and cost-constrained optimization.

## Run in VS Code

PowerShell:

py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py

Open:
http://127.0.0.1:5000

The first run trains the Random Forest models and saves:
models/municipal_ai_models.joblib

It also creates:
data/synthetic_municipal_training_data.csv

The existing 50% UI layout and styling are intentionally retained. New functionality is integrated mainly into the existing result areas.
