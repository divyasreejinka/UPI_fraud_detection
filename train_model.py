import pandas as pd
from sklearn.ensemble import RandomForestClassifier
import joblib, os

data = {
 'amount':[100,90000,200,85000],
 'payer_balance':[5000,1000,7000,500],
 'payee_balance':[3000,200,4000,100],
 'txn_type':[0,1,0,1],
 'fraud':[0,1,0,1]
}
df=pd.DataFrame(data)
X=df.drop('fraud',axis=1)
y=df['fraud']
model=RandomForestClassifier()
model.fit(X,y)
os.makedirs("model",exist_ok=True)
joblib.dump(model,"model/fraud_model.pkl")
