import streamlit as st
import pandas as pd
from modules.eda import DataProcessor
from modules.llm import LLMInterface
from modules.visualization import Visualizer
from modules.ml import MLEngine
import pickle
import io

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Page Config
st.set_page_config(
    page_title="DataAI - Intelligent Analytics",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for Premium Look
st.markdown("""
<style>
    /* Global Styles */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');

    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    
    /* Gradient Background */
    .stApp {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
        color: white;
    }

    /* Glassmorphism Cards */
    div.block-container {
        padding-top: 2rem;
    }

    .stCard {
        background: rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(10px);
        border-radius: 12px;
        padding: 20px;
        border: 1px solid rgba(255, 255, 255, 0.1);
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        margin-bottom: 20px;
    }
    
    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        background-color: #0f172a;
        border-right: 1px solid rgba(255, 255, 255, 0.05);
    }
    
    /* Custom Buttons */
    .stButton>button {
        background: linear-gradient(90deg, #3b82f6 0%, #2563eb 100%);
        color: white;
        border: none;
        padding: 0.5rem 1rem;
        border-radius: 8px;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.4);
    }

    /* Headers */
    h1, h2, h3 {
        background: linear-gradient(90deg, #fff, #94a3b8);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 700;
    }
</style>
""", unsafe_allow_html=True)

# Application State
if 'data' not in st.session_state:
    st.session_state.data = None
if 'summary' not in st.session_state:
    st.session_state.summary = None

# Sidebar
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/4712/4712035.png", width=60)
    st.title("DataAI Agent")
    st.markdown("---")
    
    # Get API key from env or user input
    env_api_key = os.getenv("GEMINI_API_KEY") or ""
    api_key = st.text_input("Gemini API Key", value=env_api_key, type="password", placeholder="Enter your Google AI Key")
    
    # Model Selection
    model_name = st.selectbox(
        "Select Model", 
        ["gemini-2.0-flash", "gemini-1.5-flash", "gemini-1.5-pro"],
        index=0,
        help="Switch models if you encounter quota limits."
    )
    
    st.markdown("### Upload Data")

    uploaded_file = st.file_uploader("Choose a CSV or Excel file", type=['csv', 'xlsx', 'xls'])
    
    if uploaded_file is not None:
        processor = DataProcessor()
        try:
            df = processor.load_data(uploaded_file)
            st.session_state.data = df
            st.session_state.summary = processor.get_summary(df)
            st.success("Data Loaded Successfully!")
        except Exception as e:
            st.error(f"Error: {e}")

    st.markdown("---")
    st.info("💡 **Tip**: Use the AI tabs to generate insights without writing code.")

# Main Application
st.title("📊 Intelligent Data Analysis")
st.markdown("Welcome to your personal AI data scientist. Upload your data and let's explore.")

if st.session_state.data is not None:
    df = st.session_state.data
    summary = st.session_state.summary
    
    tabs = st.tabs(["🔍 Data Overview", "📈 Visual Studio", "🤖 AI Insights", "🧠 ML Forge"])
    
    # --- Tab 1: Data Overview ---
    with tabs[0]:
        col1, col2, col3 = st.columns(3)
        col1.metric("Rows", summary['rows'])
        col2.metric("Columns", summary['columns'])
        col3.metric("Missing Values", summary['missing_values'])
        
        st.markdown("### Dataset Preview")
        st.dataframe(df.head(10), use_container_width=True)
        
        st.markdown("### Column Statistics")
        st.dataframe(df.describe(), use_container_width=True)

    # --- Tab 2: Visual Studio ---
    with tabs[1]:
        st.markdown("### Create Visualization")
        
        viz_col1, viz_col2 = st.columns([1, 3])
        
        with viz_col1:
            plot_type = st.selectbox("Chart Type", ["scatter", "line", "bar", "histogram", "box", "heatmap"])
            
            columns = df.columns.tolist()
            x_col = st.selectbox("X-Axis", columns)
            y_col = st.selectbox("Y-Axis", columns, index=1 if len(columns) > 1 else 0)
            color_col = st.selectbox("Color Grouping (Optional)", [None] + columns)
            
        with viz_col2:
            if st.button("Generate Plot", key="gen_plot"):
                viz = Visualizer()
                fig = viz.create_plot(df, plot_type, x_col, y_col, color_col)
                if isinstance(fig, str):
                    st.error(fig)
                else:
                    st.plotly_chart(fig, use_container_width=True)

    # --- Tab 3: AI Insights ---
    with tabs[2]:
        st.markdown("### Talk to your Data")
        
        llm = LLMInterface(api_key, model_name=model_name)
        
        if not api_key:
            st.warning("Please enter your Gemini API Key in the sidebar to use AI features.")
        else:
            # Suggestions
            if st.button("Generate Automated Suggestions"):
                with st.spinner("AI is analyzing your data..."):
                    suggestions = llm.suggest_plots(summary)
                    if suggestions:
                        for s in suggestions:
                            with st.expander(f"💡 {s.get('title', 'Suggestion')}"):
                                st.write(f"**Reason:** {s.get('reason')}")
                                st.code(f"Suggested columns: {s.get('columns')}")
                    else:
                        st.info("No specific suggestions generated.")

            st.divider()
            
            user_query = st.text_area("Ask a question about your data:", placeholder="e.g., Which category has the highest average sales? Show me a graph.")
            if st.button("Get Answer"):
                if user_query:
                    with st.spinner("Agent is analyzing and querying data..."):
                        result = llm.query_with_agent(df, user_query)
                        
                        # Handle both old string format and new dict format for backward compatibility
                        if isinstance(result, dict):
                            st.markdown("### 🤖 Agent Response")
                            st.markdown(result.get('answer', 'No response'))
                            
                            # Display graphs if any
                            if result.get('figures') and result.get('graph_specs'):
                                st.divider()
                                st.markdown("### 📊 Generated Visualizations")
                                
                                figures = result['figures']
                                graph_specs = result['graph_specs']
                                
                                # Display each graph
                                for i, (fig, spec) in enumerate(zip(figures, graph_specs)):
                                    with st.expander(f"📈 {spec.get('title', f'Graph {i+1}')}", expanded=True):
                                        st.markdown(f"**Description:** {spec.get('description', 'N/A')}")
                                        
                                        # Show graph details
                                        col1, col2, col3 = st.columns(3)
                                        col1.metric("Plot Type", spec.get('plot_type', 'N/A').title())
                                        col2.metric("X-Axis", spec.get('x_axis', 'N/A'))
                                        col3.metric("Y-Axis", spec.get('y_axis', 'N/A') if spec.get('y_axis') else 'N/A')
                                        
                                        # Display the actual graph
                                        st.plotly_chart(fig, use_container_width=True)
                        else:
                            # Backward compatibility for old string format
                            st.markdown("### 🤖 Agent Response")
                            st.markdown(result)


    # ML Engine state persistence
    if 'trained_model' not in st.session_state:
        st.session_state.trained_model = None
    if 'ml_results' not in st.session_state:
        st.session_state.ml_results = None
    
    # --- Tab 4: ML Forge ---
    with tabs[3]:
        st.markdown("### 🛠️ Train & Evaluate Models")
        
        ml_col1, ml_col2 = st.columns([1, 1])
        
        with ml_col1:
            task_type = st.selectbox("Task Type", ["regression", "classification"])
            target_col = st.selectbox("Target Variable", df.columns.tolist())
            feature_cols = st.multiselect("Features", [c for c in df.columns if c != target_col])
            
        with ml_col2:
            model_type = st.selectbox("Algorithm", ["random_forest", "linear/logistic"])
            if st.button("Train Model", use_container_width=True):
                if not feature_cols:
                    st.error("Please select features.")
                else:
                    with st.spinner("Training model..."):
                        engine = MLEngine()
                        results = engine.train_model(df, target_col, feature_cols, task_type, model_type)
                        
                        if 'error' not in results:
                            st.session_state.trained_model = results['model']
                            st.session_state.ml_results = results
                            st.session_state.task_type = task_type
                            st.success("Model Trained Successfully!")
                        else:
                            st.error(f"Training Failed: {results['error']}")
    
        if st.session_state.ml_results:
            results = st.session_state.ml_results
            
            st.divider()
            
            eval_col1, eval_col2 = st.columns([1, 2])
            
            with eval_col1:
                st.markdown("#### 📊 Metrics")
                st.json(results['metrics'])
                
                # Download model
                model_pkl = pickle.dumps(results['model'])
                st.download_button(
                    label="📥 Download Model (.pkl)",
                    data=model_pkl,
                    file_name=f"model_{task_type}.pkl",
                    mime="application/octet-stream",
                    use_container_width=True
                )
                
            with eval_col2:
                st.markdown("#### 📈 Performance Graph")
                viz = Visualizer()
                if st.session_state.task_type == 'regression':
                    fig = viz.plot_regression_results(results['y_test'], results['preds'])
                else:
                    fig = viz.plot_classification_results(results['y_test'], results['preds'])
                st.plotly_chart(fig, use_container_width=True)
    
            st.divider()
            st.markdown("#### 🧪 Test & Predict")
            
            test_mode = st.radio("Choose Testing Mode", ["Manual Entry", "Batch Upload (CSV/Excel)"], horizontal=True)
            
            if test_mode == "Manual Entry":
                with st.expander("📝 Manual Prediction", expanded=True):
                    test_input = {}
                    # Use a grid for inputs
                    num_feats = len(feature_cols)
                    grid_size = 3
                    for i in range(0, num_feats, grid_size):
                        cols = st.columns(grid_size)
                        for j in range(grid_size):
                            if i + j < num_feats:
                                feat = feature_cols[i + j]
                                with cols[j]:
                                    # Suggest default value based on data type
                                    default_val = "0"
                                    if df[feat].dtype in ['float64', 'int64']:
                                        default_val = str(df[feat].mean().round(2))
                                    test_input[feat] = st.text_input(f"{feat}", value=default_val)

                    if st.button("🚀 Run Manual Prediction", use_container_width=True):
                        try:
                            input_df = pd.DataFrame([test_input])
                            for col in input_df.columns:
                                input_df[col] = pd.to_numeric(input_df[col], errors='ignore')
                            
                            # Note: We use original features used for training
                            training_features = results['feature_cols'] # These might be dummified
                            raw_features = feature_cols # Original features selected by user
                            
                            X_dummy = pd.get_dummies(pd.concat([df[raw_features], input_df]), drop_first=True).iloc[-1:]
                            X_dummy = X_dummy.reindex(columns=training_features, fill_value=0)
                            
                            prediction = results['model'].predict(X_dummy)
                            
                            st.balloons()
                            st.success(f"### Predicted {target_col}: **{prediction[0]}**")
                        except Exception as e:
                            st.error(f"Prediction Error: {e}")

            else:
                with st.expander("📂 Batch Prediction", expanded=True):
                    test_file = st.file_uploader("Upload Test Data (Must have similar columns)", type=['csv', 'xlsx'])
                    if test_file:
                        try:
                            test_df = DataProcessor().load_data(test_file)
                            st.write("Preview of Uploaded Data:")
                            st.dataframe(test_df.head(), use_container_width=True)
                            
                            if st.button("⚡ Run Batch Prediction"):
                                # Note: We use original features used for training
                                training_features = results['feature_cols'] # These might be dummified
                                raw_features = feature_cols # Original features selected by user

                                # Align columns with training data
                                X_test_batch = pd.get_dummies(test_df[raw_features], drop_first=True)
                                X_test_batch = X_test_batch.reindex(columns=training_features, fill_value=0)
                                
                                predictions = results['model'].predict(X_test_batch)
                                test_df[f'Predicted_{target_col}'] = predictions
                                
                                st.success("Batch Prediction Complete!")
                                st.dataframe(test_df[[*raw_features, f'Predicted_{target_col}']], use_container_width=True)
                                
                                # Download results
                                csv = test_df.to_csv(index=False).encode('utf-8')
                                st.download_button(
                                    "📥 Download Prediction Results",
                                    csv,
                                    "predictions.csv",
                                    "text/csv",
                                    use_container_width=True
                                )
                        except Exception as e:
                            st.error(f"Batch Error: {e}")

else:
    # Empty State Hero
    st.markdown("""
    <div style="text-align: center; padding: 50px;">
        <h2>🚀 Ready to Analyze?</h2>
        <p style="color: #94a3b8;">Upload your CSV or Excel file on the sidebar to get started.</p>
    </div>
    """, unsafe_allow_html=True)
