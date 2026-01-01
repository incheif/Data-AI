import plotly.express as px
import pandas as pd

class Visualizer:
    def create_plot(self, df, plot_type, x_col, y_col=None, color_col=None):
        """
        Creates a Plotly figure based on user selection.
        """
        try:
            # Performance Optimization: Downsample if data is too large (>5000 rows)
            if len(df) > 5000:
                df = df.sample(n=5000, random_state=42)
                
            if plot_type == 'scatter':
                fig = px.scatter(df, x=x_col, y=y_col, color=color_col, template="plotly_white")
            elif plot_type == 'line':
                fig = px.line(df, x=x_col, y=y_col, color=color_col, template="plotly_white")
            elif plot_type == 'bar':
                fig = px.bar(df, x=x_col, y=y_col, color=color_col, template="plotly_white")
            elif plot_type == 'histogram':
                fig = px.histogram(df, x=x_col, color=color_col, template="plotly_white")
            elif plot_type == 'box':
                fig = px.box(df, x=x_col, y=y_col, color=color_col, template="plotly_white")
            elif plot_type == 'heatmap':
                 # Assuming correlation matrix for simplicity if checking numeric
                 numeric_df = df.select_dtypes(include=['float64', 'int64'])
                 fig = px.imshow(numeric_df.corr(), text_auto=True, template="plotly_white")
            else:
                return None
            
            fig.update_layout(
                margin=dict(l=20, r=20, t=40, b=20),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Inter, sans-serif")
            )
            return fig
        except Exception as e:
            return str(e)

    def plot_regression_results(self, y_test, preds):
        """Plots Actual vs Predicted for Regression."""
        plot_df = pd.DataFrame({'Actual': y_test, 'Predicted': preds})
        fig = px.scatter(plot_df, x='Actual', y='Predicted', 
                         labels={'Actual': 'Actual Values', 'Predicted': 'Predicted Values'},
                         title='Actual vs Predicted (Regression)',
                         template="plotly_white",
                         trendline="ols")
        
        # Add 'Perfect Prediction' line
        max_val = max(y_test.max(), preds.max())
        min_val = min(y_test.min(), preds.min())
        fig.add_shape(
            type="line", line=dict(dash='dash', color='red'),
            x0=min_val, y0=min_val, x1=max_val, y1=max_val
        )
        
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter, sans-serif"))
        return fig

    def plot_classification_results(self, y_test, preds):
        """Plots Confusion Matrix for Classification."""
        from sklearn.metrics import confusion_matrix
        import numpy as np
        
        cm = confusion_matrix(y_test, preds)
        labels = sorted(list(set(y_test)))
        
        fig = px.imshow(cm, text_auto=True,
                        x=labels, y=labels,
                        labels=dict(x="Predicted Label", y="True Label", color="Count"),
                        title='Confusion Matrix (Classification)',
                        template="plotly_white")
        
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter, sans-serif"))
        return fig
