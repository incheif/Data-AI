# DataAI — Product & Engineering Specification

**Document:** `PROJECT_SPEC.md`  
**Status:** Proposed implementation specification  
**Purpose:** Restructure and evolve the existing DataAI project into a modular, extensible, production-oriented AI analytics workspace without unnecessary rewrites.

---

# 1. Product Objective

DataAI should evolve from a feature-oriented Streamlit analytics application into a **minimalistic AI analytics workspace**.

The core product promise:

> **Upload your data, tell DataAI what you want to understand, and let it help you analyze, visualize, model, and communicate the result.**

The product must remain useful to both:

- non-technical users who want guided, natural-language analytics;
- technical users who want more control over data, visualizations, models, and execution.

The goal is **not** to add as many AI features as possible.

The goal is to make the existing capabilities work together as one coherent product while creating clean boundaries for future growth.

---

# 2. Current Project — Preserve Existing Functionality

The current application already supports:

- CSV and Excel upload;
- automatic data profiling/statistics;
- data preview;
- missing-value information;
- manual Plotly visualization;
- natural-language data questions;
- Gemini-powered agent/tool calling;
- generated pandas analysis;
- automatic graph generation;
- multiple graphs from a query;
- regression/classification ML workflows;
- model evaluation;
- model download;
- manual prediction;
- batch prediction.

The current application uses separate modules for:

- EDA/data processing;
- LLM functionality;
- visualization;
- ML.

**Do not rewrite the application from scratch.**

Refactor incrementally.

Existing functionality must continue to work unless there is a clear technical reason to change it.

---

# 3. Product Principles

## 3.1 Minimalism

The user should not need to understand:

- agents;
- tools;
- prompts;
- pandas;
- LLMs;
- model routing;
- execution pipelines.

These are implementation details.

Expose complexity only when it is useful.

---

## 3.2 Guided, but not restrictive

The application should guide a non-technical user without preventing an experienced user from taking control.

Provide:

- guided workflows;
- natural-language interaction;
- advanced/manual controls where appropriate.

---

## 3.3 AI-assisted, not AI-dependent

Use deterministic software wherever deterministic software is better.

The LLM should decide what analysis may be appropriate, but calculations should preferably be performed by controlled analytics functions rather than relying on free-form LLM reasoning.

---

## 3.4 Reliability over novelty

Do not add an AI feature merely because it sounds impressive.

Prioritize:

1. correctness;
2. reliability;
3. reproducibility;
4. usability;
5. security;
6. extensibility;
7. performance.

---

## 3.5 Modular growth

Future capabilities should be addable without rewriting the existing application.

Potential future capabilities include:

- anomaly detection;
- forecasting;
- statistical analysis;
- SQL analytics;
- additional LLM providers;
- RAG;
- report generation;
- additional visualization engines;
- additional ML models.

The architecture should make these additions possible without requiring them now.

---

# 4. Target User Experience

The primary workflow should become:

```text
Upload Data
     ↓
Data Understanding
     ↓
Choose What You Want To Do
     ↓
Explore / Build Dashboard / Ask AI / Model
     ↓
AI + Analytics Engine
     ↓
Validate Result
     ↓
Present Result
     ↓
Allow User To Refine
```

After uploading a dataset, the user should not immediately be confronted with a large collection of technical controls.

Instead, DataAI should provide a concise dataset overview and clear actions.

Example:

```text
Your dataset is ready.

48,250 rows · 18 columns · 2.1% missing values

I found:
• sales information
• product information
• customer information
• regional information
• time-series information

What would you like to do?

[ Build Dashboard ]
[ Explore My Data ]
[ Ask AI Analyst ]
[ Build a Model ]
```

---

# 5. Application Navigation

Avoid exposing every capability as a separate top-level tab.

Target conceptual navigation:

```text
Data
Workspace
AI Analyst
Models
```

### Data

Dataset management and data health.

### Workspace

Primary analysis environment, including dashboards, charts, tables, and exploration.

### AI Analyst

Natural-language investigation of the dataset.

### Models

Prediction, regression, classification, forecasting, and model evaluation.

The exact Streamlit navigation may differ during the current implementation phase.

Do not migrate to React/Next.js solely to implement this navigation.

---

# 6. Dataset Understanding Layer

Create a reusable dataset profile immediately after ingestion.

The profile should contain information such as:

```text
Dataset
Rows
Columns
Column types
Numeric columns
Categorical columns
Date columns
Missing values
Duplicate rows
Basic statistics
Potential data-quality issues
```

Where reliable, the system may also identify:

```text
Potential measures
Potential dimensions
Potential identifiers
Potential time dimensions
Potential relationships
Potential analytical opportunities
```

The dataset profile should be reusable by:

- AI Analyst;
- Dashboard Builder;
- Visualization Engine;
- ML Engine;
- future analytics components.

**Do not make each component rediscover the dataset independently.**

---

# 7. Analytics Engine

Introduce a clear analytics abstraction.

The LLM should not be responsible for performing calculations itself.

The LLM may determine that an operation is required, but the application should execute the operation using controlled functions.

Conceptual interface:

```python
AnalyticsEngine
    ├── filter()
    ├── aggregate()
    ├── group_by()
    ├── compare()
    ├── correlation()
    ├── statistics()
    ├── trend()
    └── anomaly_detection()
```

The initial implementation does not need every function.

Start with the operations required by current functionality.

Benefits:

- deterministic calculations;
- improved reliability;
- easier testing;
- easier debugging;
- reduced dependence on generated code;
- easier future expansion.

---

# 8. AI Orchestration

Introduce an AI orchestration layer between the user and the underlying engines.

Conceptually:

```text
User Request
     ↓
Intent / Planner
     ↓
Select capability
     ↓
Analytics / Visualization / Dashboard / ML
     ↓
Validate
     ↓
Synthesize response
```

The planner should identify the type of task.

Possible intents:

```text
DATA_QUESTION
VISUALIZATION
DASHBOARD
EXPLORATION
ML
FORECAST
DATA_QUALITY
GENERAL
```

Do not build an unnecessarily complex multi-agent architecture initially.

A planner/router with well-defined tools is sufficient for the first iteration.

---

# 9. AI Analyst

The AI Analyst should become the primary natural-language interface.

Examples:

> "Which region has the highest revenue?"

> "Why did sales decline in Q2?"

> "Show me the relationship between advertising spend and revenue."

> "Find unusual values in this dataset."

> "Compare this year's performance with last year's."

The Analyst should:

1. understand the request;
2. identify required data;
3. select appropriate analytics operations;
4. execute them;
5. validate the result;
6. generate a concise explanation;
7. optionally generate appropriate visualizations.

The final response should prioritize useful conclusions over lengthy explanations.

---

# 10. Dashboard Builder — Primary Product Feature

The dashboard builder should become one of the core capabilities of DataAI.

A user should be able to say:

> "Create a dashboard showing revenue, profit margin, monthly sales trends, regional performance, and top products."

The system should determine:

- relevant columns;
- appropriate aggregations;
- useful KPIs;
- suitable chart types;
- dashboard structure;
- titles/descriptions;
- basic layout.

Possible generated components:

```text
KPI Cards
Line Charts
Bar Charts
Scatter Plots
Tables
Filters
Trend Indicators
```

The AI should not generate arbitrary visualizations without validating that the selected columns and chart type are appropriate.

---

# 11. Dashboard Modes

Support three conceptual modes.

## 11.1 AI Guided

User provides a high-level objective.

Example:

> "Build a sales performance dashboard."

AI decides the initial dashboard structure.

---

## 11.2 Guided Builder

Ask a small number of useful questions.

Examples:

- What is the dashboard about?
- Who is it for?
- What do you want to understand?
- Which metrics matter?

Do not force the user through a long configuration wizard.

---

## 11.3 Natural Language

Allow direct requests:

> "Create a dashboard focused on profitability."

> "Add monthly revenue."

> "Remove the customer chart."

> "Replace the pie chart with a bar chart."

> "Move profit margin to the top."

---

# 12. Conversational Dashboard Editing

Generated dashboards must not be static.

The user should be able to modify them after generation.

Examples:

```text
"Remove the regional chart."

"Add average order value."

"Show only 2025."

"Put revenue and profit at the top."

"Replace this chart with a line chart."

"Break this down by product category."
```

The dashboard should maintain a structured representation of its components rather than treating the dashboard as an image or a one-time generated result.

Conceptually:

```python
Dashboard
    ├── metadata
    ├── filters
    ├── components[]
    │     ├── type
    │     ├── title
    │     ├── data_source
    │     ├── dimensions
    │     ├── measures
    │     └── configuration
    └── layout
```

This makes future editing and persistence possible.

---

# 13. Existing Visualization Studio

Do not remove the existing manual visualization functionality.

It should become an advanced/manual capability.

Current functionality includes manual chart type, X-axis, Y-axis, grouping, and Plotly rendering.

Preserve this functionality while positioning it as:

> **Advanced Visualization**

The default experience should be AI-assisted.

The manual experience should remain available for users who want precise control.

---

# 14. Dashboard Recommendations

After generating a dashboard, DataAI may provide recommendations such as:

```text
Potential improvement:

• Profit margin is currently missing.
• Revenue and order count are strongly related.
• There is a significant monthly decline in Q2.
• A regional comparison may provide additional context.
```

Recommendations must be based on actual dataset analysis.

Do not invent insights.

Recommendations should be actionable and concise.

---

# 15. Controlled Code Execution

The current system generates pandas code dynamically.

This capability should eventually be placed behind a controlled execution layer.

Target flow:

```text
Generated operation/code
        ↓
Validation
        ↓
Allowed operations
        ↓
Controlled execution
        ↓
Result validation
```

Where arbitrary Python execution remains necessary, introduce stronger isolation/sandboxing before describing the system as production-ready.

Do not allow generated code unrestricted access to:

- filesystem;
- operating-system commands;
- subprocesses;
- network;
- environment secrets.

The implementation should follow least-privilege principles.

---

# 16. Result Validation

Introduce validation between execution and final response.

At minimum validate:

- referenced columns exist;
- operations completed successfully;
- generated figures contain valid data;
- numerical results are consistent with the executed operation;
- requested filters were applied;
- generated dashboard components reference valid data.

The LLM should not be allowed to confidently present a failed or unverifiable operation as a successful result.

---

# 18. ML Integration

Preserve the current ML functionality.

The existing system supports:

- regression;
- classification;
- Random Forest;
- linear/logistic models;
- evaluation;
- model download;
- manual prediction;
- batch prediction.

The long-term goal is to expose ML through the same user experience.

Example:

> "Can you predict next month's sales?"

The system should eventually identify:

```text
Intent → Forecasting
Target → Revenue
Time → Date column
Approach → Appropriate model
```

However, do not attempt fully autonomous ML selection in the first restructuring phase.

Keep the existing ML workflow working.

---


# 18. Analytical Code and Visualization Verification

**This is a core production requirement, not an optional enhancement.**

DataAI must never treat AI-generated pandas code or visualization specifications as trusted merely because they execute successfully.

The analytical execution pipeline must distinguish between:

- AI-generated intent/specification
- generated implementation/code
- executed result
- visualization specification
- final user-facing result

Target flow:

```text
User Request
     ↓
AI Planner
     ↓
Structured Analytical Specification
     ↓
Schema Validation
     ↓
Controlled Analytics Engine
     ↓
Result Validation
     ↓
Visualization Specification
     ↓
Visualization Validation
     ↓
Dashboard / Chart
```

Generated pandas code may remain supported for complex operations, but it should not be the only or preferred trust boundary for ordinary analytics.

## 17.1 Structured Analytical Specification

Whenever practical, the AI should first produce a structured representation of the requested operation.

Example:

```json
{
  "operation": "group_by",
  "dimension": "region",
  "metric": "revenue",
  "aggregation": "sum",
  "filter": {
    "year": 2025
  },
  "visualization": {
    "type": "bar"
  }
}
```

The application should validate this specification before execution.

The specification should reference actual dataset schema rather than allowing the LLM to invent arbitrary columns.

## 17.2 Schema Validation

Before executing an analytical operation, validate:

- referenced columns exist;
- column types are compatible;
- requested aggregation is valid;
- filters are valid;
- requested visualization fields exist;
- required data is available;
- the operation is supported.

If validation fails, the system should repair/replan where possible or provide a clear user-facing explanation.

## 17.3 Generated Pandas Code Validation

When pandas code generation is used, the code must pass validation before execution.

At minimum:

- syntax validation;
- AST/static inspection;
- allowed-import validation;
- allowed-operation validation;
- column/reference validation where practical;
- detection of filesystem access;
- detection of subprocess/OS access;
- detection of network access;
- detection of environment-variable/secret access;
- prevention of destructive operations.

The execution layer must not permit unrestricted access to:

- filesystem;
- operating system;
- subprocesses;
- network;
- environment secrets.

## 17.4 Controlled Execution

Generated analytical code must execute in a restricted environment.

The execution layer should:

- expose only required dataframe/data objects;
- expose only approved libraries/functions;
- enforce execution time/resource limits where practical;
- prevent unauthorized filesystem/network access;
- capture stdout/stderr and execution errors;
- return structured execution results.

Conceptually:

```text
Generated Code
      ↓
Static Validation
      ↓
Restricted Execution Environment
      ↓
Execution Result
      ↓
Validation
```

Do not claim arbitrary generated Python execution is production-safe until appropriate isolation/sandboxing is implemented.

## 17.5 Result Validation

Successful execution is **not equivalent to a correct result**.

After execution, validate the analytical result.

For example, for:

> "Show monthly revenue for 2025."

validate:

```text
✓ date column exists
✓ revenue column exists
✓ year filter = 2025
✓ aggregation = monthly
✓ result is non-empty
✓ expected temporal periods are represented where data exists
✓ revenue values are numeric
✓ no unexpected NaN/Inf values
```

Other checks may include:

- output schema;
- row-count sanity;
- data-type consistency;
- empty-result detection;
- duplicate-result detection;
- aggregation consistency;
- filter consistency;
- numerical validity.

Where practical, independently verify simple invariants rather than trusting only the generated result.

## 17.6 Visualization Validation

Before rendering a chart, validate the visualization specification.

Check:

```text
✓ chart type is supported
✓ x field exists
✓ y field exists
✓ fields have compatible types
✓ result is not empty
✓ numeric values are valid
✓ categorical cardinality is reasonable
✓ chart type matches analytical intent
```

Examples:

```text
Date + Revenue → Line chart
Category + Revenue → Bar chart
Numeric + Numeric → Scatter chart
Small part-to-whole dataset → Pie chart
```

Avoid inappropriate chart selections automatically.

## 17.7 Dashboard Validation

A generated dashboard must be validated as a collection of structured components.

Each component should contain enough metadata to validate its data dependency.

Conceptually:

```python
DashboardComponent
    ├── type
    ├── title
    ├── dimensions
    ├── measures
    ├── filters
    ├── aggregation
    ├── visualization_config
    └── source_result
```

Before displaying the dashboard:

```text
Dashboard specification
        ↓
Validate every component
        ↓
Validate data dependencies
        ↓
Validate chart specifications
        ↓
Render
```

If one component fails, isolate the failure where practical rather than failing the entire dashboard.

## 17.8 Trust Boundary

The architecture should clearly distinguish:

```text
UNTRUSTED
─────────
User prompt
AI output
Generated code
Generated visualization specification

        ↓ validation

TRUSTED
───────
Validated analytical specification
Controlled execution
Validated result
Validated visualization
```

This distinction should be reflected in the code architecture.

## 17.9 User-Facing Transparency

Users should not see raw generated pandas code by default.

Instead, show useful execution status:

```text
✓ Understanding your request
✓ Identified relevant columns
✓ Running analysis
✓ Validating results
✓ Building visualization
✓ Dashboard ready
```

Advanced users may optionally inspect an execution summary such as:

```text
Operation: Group by region
Metric: Revenue
Aggregation: Sum
Rows analyzed: 48,250
Execution time: 420 ms
Validation: Passed
```

Do not expose private chain-of-thought. Expose what the system did, not hidden model reasoning.

## 17.10 Failure and Recovery

If generated code or an analytical specification fails validation:

```text
AI Proposal
    ↓
Validation Failed
    ↓
Retry / Repair
    ↓
Revalidate
    ↓
Execute
```

Limit automatic retries.

If recovery fails, provide a clear user-facing error rather than fabricating a result.

Example:

> "I couldn't reliably calculate that because the dataset does not contain a usable date column."

Never silently substitute a different column or interpretation without making the change clear.

## 17.11 Testing Requirements

Add dedicated tests for the trust boundary.

### Code safety

- malicious imports;
- filesystem access;
- subprocess access;
- network access;
- environment access;
- invalid syntax;
- unsupported operations.

### Analytical validation

- nonexistent columns;
- incompatible data types;
- invalid aggregations;
- empty filters;
- invalid date ranges;
- unexpected output schema.

### Result validation

- empty results;
- NaN/Inf values;
- wrong aggregation;
- unexpected row counts;
- incorrect filters.

### Visualization validation

- nonexistent x/y fields;
- incompatible chart types;
- invalid numeric data;
- excessive category cardinality;
- empty datasets.

### Dashboard validation

- invalid components;
- missing data dependencies;
- invalid filters;
- invalid chart configurations;
- partial component failure.

# 19. Observability

Introduce lightweight observability.

For each AI task, track internally:

```text
Request
Intent
Selected tools
Execution status
Execution duration
Errors
Model used
Token usage (when available)
Estimated cost (when available)
```

For users, show a simplified progress indicator:

```text
✓ Understanding dataset
✓ Selecting analysis
✓ Running analysis
✓ Validating results
✓ Preparing response
```

Do not expose private chain-of-thought.

Expose **actions and execution status**, not hidden reasoning.

---

# 20. LLM Provider Abstraction

Do not tightly couple the entire application to Gemini.

Create an abstraction such as:

```python
LLMProvider
    └── generate()
```

Then providers can eventually include:

```text
Gemini
OpenAI
Anthropic
Local Models
```

Gemini remains the current provider.

Do not add additional providers merely for the sake of adding them.

The abstraction exists to prevent architectural lock-in.

---

# 21. State Management

Application state should be separated from UI code.

Current session state includes:

- dataset;
- summary;
- trained model;
- ML results.

Move state management toward a dedicated application/session layer.

Potential state:

```text
DatasetSession
    ├── dataset
    ├── profile
    ├── analysis_history
    ├── dashboard
    ├── model
    └── execution_history
```

This will make future persistence and a React frontend easier.

---

# 22. UI/UX Principles

The UI should be:

- minimal;
- clean;
- understandable;
- responsive;
- action-oriented;
- consistent.

Avoid exposing technical configuration unless needed.

Instead of:

> Select plot type → select X → select Y → Generate

prefer:

> "What would you like to see?"

with optional advanced controls.

Existing manual controls remain available under an advanced section.

---

# 23. Error Handling

Never expose raw exceptions as the primary user experience.

Instead:

```text
Something went wrong while analyzing your data.

Possible cause:
The selected column contains unsupported values.

[Try Again]
[View Details]
```

Technical details can be available through an expandable developer/debug section.

Errors should be logged internally.

---

# 24. Performance

Avoid unnecessary LLM calls.

Prefer:

- cached dataset profiles;
- deterministic computations;
- reusable analysis results;
- targeted LLM calls;
- efficient dataframe operations.

Do not send entire datasets to the LLM unnecessarily.

Use dataset metadata, relevant samples, schema information, and computed results where appropriate.

For large datasets, perform computation locally/through the analytics engine and provide the LLM with the resulting information.

---

# 25. Security

Minimum requirements:

- never expose API keys;
- never log secrets;
- validate uploaded files;
- restrict dangerous code execution;
- avoid unrestricted network access from generated code;
- avoid exposing filesystem access;
- sanitize user-controlled inputs where appropriate.

The current environment-variable/API-key approach should remain functional.

---

# 26. Testing

Add tests around the core logic rather than focusing only on UI.

Priorities:

### Data

- CSV loading;
- Excel loading;
- malformed files;
- missing values;
- data type detection.

### Analytics

- aggregation;
- filtering;
- grouping;
- statistical operations.

### Visualization

- valid chart specifications;
- invalid column handling;
- empty results.

### AI

- intent routing;
- tool selection;
- structured output validation;
- failure handling.

### Dashboard

- component creation;
- component modification;
- invalid dashboard specifications.

### ML

- training;
- evaluation;
- prediction;
- invalid input handling.

---

# 27. Target Architecture

The target architecture should conceptually resemble:

```text
                         ┌───────────────┐
                         │     USER      │
                         └───────┬───────┘
                                 │
                         ┌───────▼───────┐
                         │      UI       │
                         └───────┬───────┘
                                 │
                         ┌───────▼───────┐
                         │ APPLICATION   │
                         │   WORKFLOW    │
                         └───────┬───────┘
                                 │
                         ┌───────▼───────┐
                         │ AI PLANNER /  │
                         │    ROUTER     │
                         └───────┬───────┘
                                 │
             ┌───────────────────┼───────────────────┐
             │                   │                   │
     ┌───────▼──────┐   ┌────────▼───────┐   ┌──────▼───────┐
     │  ANALYTICS   │   │   DASHBOARD    │   │      ML      │
     │    ENGINE    │   │    ENGINE      │   │    ENGINE    │
     └───────┬──────┘   └────────┬───────┘   └──────┬───────┘
             │                   │                   │
             └───────────────────┼───────────────────┘
                                 │
                         ┌───────▼───────┐
                         │  VALIDATION   │
                         └───────┬───────┘
                                 │
                         ┌───────▼───────┐
                         │    RESULT     │
                         └───────────────┘
```

Infrastructure concerns such as LLM providers, execution, logging, and persistence should remain separate from business logic.

---

# 28. Suggested Project Structure

Use the following as a target direction, not a requirement to blindly reproduce every folder:

```text
data-ai/
│
├── app/
│   ├── ui/
│   │   ├── pages/
│   │   └── components/
│   │
│   └── state/
│
├── core/
│   ├── data/
│   ├── analytics/
│   ├── visualization/
│   ├── dashboard/
│   ├── ml/
│   └── ai/
│
├── infrastructure/
│   ├── llm/
│   ├── execution/
│   └── observability/
│
├── tests/
│
├── config/
│
├── app.py
├── requirements.txt
└── README.md
```

The coding agent should choose the exact structure based on the existing code after inspecting all project files.

Avoid unnecessary abstraction.

---

# 29. Implementation Phases

## Phase 0 — Baseline

Before modifying functionality:

- inspect the complete repository;
- understand current modules;
- run the application;
- identify existing behavior;
- identify technical debt;
- establish a baseline.

Do not rewrite anything yet.

---

## Phase 1 — Modular Restructure

Separate:

- UI;
- state;
- AI orchestration;
- data processing;
- analytics;
- visualization;
- ML;
- infrastructure.

Maintain current functionality.

**Acceptance criterion:** existing features continue to work after restructuring.

---

## Phase 2 — Dataset Understanding

Create a reusable dataset profile.

Add:

- schema;
- data types;
- data quality;
- statistics;
- analytical metadata.

Use it across the application.

---

## Phase 3 — AI Planner / Router

Introduce basic intent classification/routing.

Route requests to:

- Analytics;
- Visualization;
- Dashboard;
- ML.

Avoid unnecessary multi-agent complexity.

---

## Phase 4 — Analytics Engine

Move important calculations into deterministic functions.

Reduce unnecessary reliance on generated pandas code.

Keep generated code where useful, but place it behind validation.

---

## Phase 5 — AI Dashboard Builder

Implement:

- natural-language dashboard generation;
- KPI selection;
- chart selection;
- layout;
- dashboard specification.

The dashboard must be represented structurally.

---

## Phase 6 — Conversational Dashboard Editing

Allow users to:

- add;
- remove;
- modify;
- reorder;
- filter;
- replace

dashboard components through natural language.

Maintain a structured dashboard state.

---

## Phase 7 — Guardrails and Validation

Implement:

- generated operation validation;
- column validation;
- result validation;
- safer execution;
- error handling.

---

## Phase 8 — Observability

Add:

- execution trace;
- timing;
- model;
- tool usage;
- errors;
- token/cost information where available.

---

## Phase 9 — ML Integration

Connect the existing ML capabilities to the AI workflow.

Do not remove the advanced/manual ML interface.

---

## Phase 10 — Production Hardening

Improve:

- testing;
- configuration;
- logging;
- performance;
- security;
- error handling;
- documentation.

---

## Phase 11 — Frontend Migration

Only after the product workflow is stable should the UI be considered for migration from Streamlit to:

```text
Next.js / React
        +
FastAPI
```

Do not start this migration during the initial restructuring unless a concrete requirement makes it necessary.

---

# 30. Explicitly Defer

Do **not** prioritize these during the current iteration:

- professional PDF report generation;
- React/Next.js migration;
- Kubernetes;
- microservice decomposition;
- complex event-driven infrastructure;
- large multi-agent architectures;
- multiple LLM providers;
- vector databases without a real use case;
- unnecessary AI features.

These can be revisited after the core product is reliable.

---

# 31. Non-Goals

DataAI is not intended to become:

- a generic chatbot;
- a code-generation playground;
- a replacement for every BI platform;
- a collection of unrelated AI demos.

Every feature should strengthen the core workflow:

```text
Data
 ↓
Understand
 ↓
Analyze
 ↓
Visualize
 ↓
Model
 ↓
Decide
```

---

# 32. Engineering Rules for the Coding Agent

The coding agent must follow these rules:

1. **Inspect before modifying.**
2. **Do not rewrite the project from scratch.**
3. **Preserve working functionality.**
4. **Prefer incremental refactoring.**
5. **Keep business logic outside UI code.**
6. **Keep LLM-provider-specific code isolated.**
7. **Do not hard-code business logic into prompts where normal Python logic is appropriate.**
8. **Do not allow unrestricted generated code execution.**
9. **Do not introduce dependencies without justification.**
10. **Do not introduce architecture purely for future speculation.**
11. **Prefer simple interfaces and clear module boundaries.**
12. **Write tests for new core functionality.**
13. **Update documentation when behavior changes.**
14. **Do not remove an existing feature unless explicitly justified.**
15. **Before completing a phase, verify that the application still runs.**
16. **Keep the UI simple for non-technical users.**
17. **Expose advanced controls progressively rather than by default.**
18. **Use deterministic computation for calculations whenever practical.**
19. **Never fabricate analytical results.**
20. **Treat security and validation as first-class requirements.**

---

# 33. Definition of Done

A feature is not considered complete merely because the code runs.

A feature is complete when:

- the intended workflow works;
- invalid inputs are handled;
- errors are understandable;
- the feature is modular;
- existing functionality is not broken;
- core logic is testable;
- the user experience is understandable;
- documentation is updated where necessary.

---

# 34. Final Product Direction

The finished DataAI should feel like:

> **An AI-powered analytics workspace, not an AI chatbot with charts.**

A non-technical user should be able to upload data and accomplish meaningful analytical work without understanding Python, pandas, Plotly, machine learning, or LLMs.

A technical user should still be able to access advanced controls.

The system should gradually evolve toward:

```text
                    DATAAI
                       │
                ┌──────▼──────┐
                │   DATA      │
                │ UNDERSTAND  │
                └──────┬──────┘
                       │
                 USER OBJECTIVE
                       │
                ┌──────▼──────┐
                │ AI PLANNER  │
                └──────┬──────┘
                       │
       ┌───────────────┼────────────────┐
       │               │                │
       ▼               ▼                ▼
   ANALYZE         DASHBOARD          MODEL
       │               │                │
       └───────────────┼────────────────┘
                       ▼
                  VALIDATE
                       │
                       ▼
                    RESULT
                       │
                       ▼
                USER REFINEMENT
```

The guiding principle for all future work is:

> **Make the product simpler for the user while making the underlying system more capable, reliable, modular, and extensible.**
