from flask import Flask, render_template, request
import joblib, numpy as np, os
from network_security.ip_risk import check_ip_risk
from network_security.attack_simulator import simulate_attack

app = Flask(__name__)
MODEL_PATH = "model/fraud_model.pkl"
model = joblib.load(MODEL_PATH) if os.path.exists(MODEL_PATH) else None

@app.route('/')
def home():
    return render_template("index.html")

@app.route('/predict', methods=['POST'])
def predict():
    if model is None:
        return render_template("result.html", prediction="Model not available", confidence="0")
    data = [[float(request.form['amount']),
             float(request.form['payer_balance']),
             float(request.form['payee_balance']),
             0 if request.form['txn_type']=='pay' else 1]]
    pred = model.predict(data)[0]
    prob = model.predict_proba(data)[0].max()*100
    return render_template("result.html",
        prediction="Fraudulent 🚨" if pred else "Legitimate ✅",
        confidence=f"{prob:.2f}")

@app.route('/dashboard')
def dashboard():
    return render_template("dashboard.html",
        attack=simulate_attack(),
        ip_risk=check_ip_risk("192.168.1.10"))

app.run(debug=True)
