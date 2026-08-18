from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import mean_squared_error, accuracy_score, r2_score
import pandas as pd

class MLEngine:
    def train_model(self, df, target_col, feature_cols, task_type='regression', model_type='random_forest'):
        """
        Trains a simple ML model.
        task_type: 'regression' or 'classification'
        model_type: 'random_forest' or 'linear'
        """
        try:
            X = df[feature_cols].dropna()
            y = df.loc[X.index, target_col]
            
            # Simple encoding for categorical features if any
            X = pd.get_dummies(X, drop_first=True)
            
            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
            
            model = None
            if task_type == 'regression':
                if model_type == 'random_forest':
                    model = RandomForestRegressor(n_estimators=100)
                else:
                    model = LinearRegression()
            else:
                if model_type == 'random_forest':
                    model = RandomForestClassifier(n_estimators=100)
                else:
                    model = LogisticRegression(max_iter=1000)
            
            model.fit(X_train, y_train)
            preds = model.predict(X_test)
            
            metrics = {}
            if task_type == 'regression':
                metrics['RMSE'] = mean_squared_error(y_test, preds, squared=False)
                metrics['R2'] = r2_score(y_test, preds)
            else:
                metrics['Accuracy'] = accuracy_score(y_test, preds)
                
            return {
                'model': model,
                'metrics': metrics,
                'X_test': X_test,
                'y_test': y_test,
                'preds': preds,
                'feature_cols': X_train.columns.tolist()
            }
        except Exception as e:
            return {'error': str(e)}
