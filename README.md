# DataAI - Intelligent Data Analysis Platform 🤖

An AI-powered data analysis platform that enables users to explore, visualize, and gain insights from their data using natural language queries. Built with Streamlit, Google Gemini AI, and modern data science tools.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## 🌟 Features

### 📊 Data Overview
- Upload CSV and Excel files
- Automatic data profiling and statistics
- Interactive data preview
- Missing value detection

### 📈 Visual Studio
- Create interactive visualizations (scatter, line, bar, histogram, box, heatmap)
- Dynamic plot configuration
- Powered by Plotly for rich, interactive charts

### 🤖 AI Insights (Agentic System)
- **Natural Language Queries**: Ask questions about your data in plain English
- **Autonomous Agent**: AI agent with tool-calling capabilities
- **Automatic Code Generation**: Generates and executes pandas code on-the-fly
- **Intelligent Analysis**: Provides contextual insights and explanations
- **🆕 Automatic Graph Generation**: AI detects when you want visualizations and creates them automatically
  - Supports multiple graphs in a single query
  - Smart detection of graph types (scatter, line, bar, histogram, box, pie, heatmap)
  - Displays graph specifications (x-axis, y-axis, plot type)
  - Interactive Plotly charts with zoom, pan, and hover

### 🧠 ML Forge
- Train machine learning models without code
- Support for regression and classification tasks
- Algorithms: Random Forest, Linear/Logistic Regression
- Model evaluation with performance metrics
- Download trained models (.pkl format)
- Real-time predictions (manual entry or batch upload)
- Performance visualization

## 🏗️ Architecture

### Agentic AI System

The core of DataAI is its **agentic LLM system** that autonomously analyzes data:

```
User Query → Agent (Gemini LLM) → Tool Selection → Data Query Execution → Result Synthesis
```

#### How the Agent Works:

1. **Tool-Equipped Agent**: The LLM is equipped with a `run_data_query` tool
2. **Autonomous Decision Making**: Agent decides when to query data based on user questions
3. **Function Calling**: Uses Gemini's function calling API with automatic execution
4. **Multi-Step Reasoning**: Can make multiple tool calls to answer complex queries
5. **Natural Language Output**: Synthesizes results into human-readable insights

#### Example Flow:

```
User: "Which category has the highest average sales?"
  ↓
Agent analyzes query
  ↓
Agent calls run_data_query("calculate average sales by category")
  ↓
LLM generates: result = df.groupby('category')['sales'].mean()
  ↓
Code executes on dataframe
  ↓
Agent receives: {Electronics: 1500, Clothing: 800}
  ↓
Agent responds: "Electronics has the highest average sales at $1,500"
```

### Module Structure

```
DataAI/
├── app.py                 # Main Streamlit application
├── modules/
│   ├── eda.py            # Data processing and EDA
│   ├── llm.py            # LLM interface and agentic system
│   ├── visualization.py   # Plotly visualizations
│   └── ml.py             # Machine learning engine
├── requirements.txt       # Python dependencies
├── .env                  # API key configuration (gitignored)
└── README.md             # This file
```

## 🚀 Getting Started

### Prerequisites

- Python 3.8 or higher
- Google Gemini API key ([Get one here](https://makersuite.google.com/app/apikey))

### Installation

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd DataAI
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure API Key**
   
   Create a `.env` file in the project root:
   ```env
   GEMINI_API_KEY=your_api_key_here
   ```
   
   Or enter it directly in the Streamlit sidebar when running the app.

### Running the Application

```bash
streamlit run app.py
```

The app will open in your default browser at `http://localhost:8501`

## 📖 Usage Guide

### 1. Upload Data
- Click "Browse files" in the sidebar
- Select a CSV or Excel file
- Data will be automatically loaded and profiled

### 2. Explore Data
- **Data Overview**: View statistics, preview, and column information
- **Visual Studio**: Create custom visualizations

### 3. Ask Questions (AI Insights)
- Navigate to the "AI Insights" tab
- Type natural language questions like:
  - "What's the average price by category?"
  - "Show me the top 5 customers by revenue"
  - "Which product has the most sales?"
  - **🆕 With Graphs:**
    - "Show me a bar chart of sales by region"
    - "Plot the relationship between price and quantity"
    - "Compare revenue trends and show customer distribution" (multiple graphs)
    - "What's the correlation between age and income?" (auto-generates scatter plot)
- The AI agent will autonomously query your data, provide answers, and generate visualizations when requested

### 4. Train ML Models
- Go to "ML Forge" tab
- Select task type (regression/classification)
- Choose target variable and features
- Select algorithm and train
- View metrics, download model, or make predictions

## 🛠️ Technical Details

### LLM Interface (`modules/llm.py`)

**Key Methods:**

- `generate_pandas_code()`: Converts natural language to pandas code
- `analyze_data_context()`: Provides insights and explanations
- `run_pandas_query()`: Executes pandas queries (internal tool)
- `query_with_agent()`: **Main agentic method** with function calling (now returns dict with answer + figures)
- `suggest_plots()`: Recommends visualizations based on data
- **🆕 `generate_graph_code()`**: Detects visualization intent and generates Plotly code with specifications

**Retry Logic:**
- Implements exponential backoff for API rate limits
- Handles quota exceeded errors gracefully
- 3 retries with 2s → 4s → 8s delays

### Supported Models

- `gemini-2.0-flash-lite` (default, fastest)
- `gemini-2.0-flash`
- `gemini-1.5-flash`
- `gemini-1.5-pro`

Switch models in the sidebar if you encounter quota limits.

## 📦 Dependencies

- **streamlit**: Web application framework
- **pandas**: Data manipulation
- **plotly**: Interactive visualizations
- **scikit-learn**: Machine learning
- **google-generativeai**: Gemini LLM API
- **python-dotenv**: Environment variable management
- **openpyxl**: Excel file support
- **statsmodels**: Statistical modeling

See `requirements.txt` for complete list.

## 📊 Graph Generation Feature

The AI Insights tab now includes **automatic graph generation** capabilities. Simply ask for visualizations in natural language, and the AI will:

1. **Detect** if you want a graph
2. **Determine** the appropriate plot type(s)
3. **Generate** Plotly code with proper specifications
4. **Display** interactive charts with metadata

### Example Queries:
- "Show me a bar chart of sales by region"
- "Plot price vs quantity" → Auto-generates scatter plot
- "Compare revenue trends and customer distribution" → Creates multiple graphs

### Supported Graph Types:
- Scatter, Line, Bar, Histogram, Box, Pie, Heatmap

### Documentation:
- **Quick Reference**: See `GRAPH_QUICK_REFERENCE.md`
- **User Guide**: See `GRAPH_QUICKSTART.md`
- **Technical Details**: See `GRAPH_ENHANCEMENT_DOCS.md`
- **Summary**: See `ENHANCEMENT_SUMMARY.md`

## 🔒 Security

- API keys are stored in `.env` (gitignored)
- Never commit `.env` to version control
- Use environment variables for sensitive data

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📝 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- Built with [Google Gemini AI](https://ai.google.dev/)
- UI powered by [Streamlit](https://streamlit.io/)
- Visualizations by [Plotly](https://plotly.com/)

## 📧 Support

For issues or questions, please open an issue on GitHub.

---

**Made with ❤️ using AI-powered development**
