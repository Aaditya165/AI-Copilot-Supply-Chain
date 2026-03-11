# Supply Chain AI Copilot

Supply chain teams typically deal with large CSV exports and need to answer operational questions like "Which warehouse is causing the most delays?" or "What's the average processing time for Product X?"; questions that normally require a data analyst writing Pandas queries.
This tool eliminates that bottleneck by letting any non-technical user upload their logistics data and ask those questions in plain English, getting back answers with tables and charts instantly.


# Tech Stack
Frontend: Streamlit                           
Backend: Flask (REST API)                    
AI Agent: LangChain + Groq 
Charts: Plotly Express                      
Data Processing: Pandas                      


# Project Folder Structure
frontend/
        -> streamlit_app.py      (Streamlit UI: upload, dashboard, chat interface)
backend/
        -> app.py                (Flask API: route definitions and request handling)
        -> data_processing.py    (CSV loading, metric computation, summary generation)
        -> chart_service.py      (Plotly chart generators)
        -> ai_service.py         (LangChain DataFrame agent (Groq LLM))
data/
        -> data.csv
-> requirements.txt


# Setup & Running
1. Install dependencies
    download/clone the repo and run :
    `pip install -r requirements.txt`

2. Set environment variables
    Create a `.env` file in the root:
    GROQ_API_KEY=your_groq_api_key_here

3. Start the Flask backend
    Flask run
    The API will be available at `http://localhost:5000`.

4. Start the Streamlit frontend (in a separate terminal)
    `cd frontend`
    `streamlit run streamlit_app.py`


# CSV Format

The system auto-detects columns by name. For full functionality, your CSV should ideally contain these column names (descriptions given):

`Order_Date`: Date the order was placed 
`Dispatch_Date` / `Ship_Date`:  Date the order was dispatched 
`Delivery_Date`:  Date the order was delivered 
`Delay_Days`: Pre-computed delay value (optional as the preprocessor calculates it if not present) 
`Warehouse` / `Warehouse_ID`:  Warehouse identifier 
`Product` / `Product_Category`:  Product identifier 
`Order_ID`:  Unique order identifier 

*POINT TO NOTE*: The system will still work with partial data - columns that cannot be found are simply skipped and their corresponding metrics will show as unavailable.


# System Workflow

1. Data Upload & Processing
User uploads CSV (Streamlit UI)
        |
        V
POST /upload (Flask API)
        |
        V
load_dataset() - reads CSV, strips whitespace from column names
        |
        V
compute_metrics() - parses dates, computes:
    - processing_time_days  (Dispatch - Order date)
    - shipping_delay_days   (Delay_Days column if it is present or calculate Delivery - Dispatch,)
    - is_delayed            (shipping_delay_days > 3)
    - normalizes Warehouse and Product column names
        |
        V
Processed DataFrame stored in memory (Flask global state)
        |
        V
Streamlit sidebar shows: "Uploaded and processed"

2. Dashboard Rendering
Streamlit page loads
        |
        V
GET /dashboard (Flask API)
        |
        V
generate_summary() - computes:
    - total_orders, avg delay, delayed order %
    - per-category metrics (avg delay + order count)
      for any low-cardinality categorical column
        |
        V
Streamlit renders:
    - Top-level metrics (3 columns- Total orders, Avg Delays, and Delayed Orders%)
    - Warehouse metrics table
    - Product metrics table
        |
        V
GET /charts/<chart_name> (called 3 times for each chart)
        |
        V
chart_service generates Plotly figure -> serialized to JSON -> sent to Streamlit
        |
        V
Streamlit deserializes JSON -> renders interactive Plotly chart

3. AI Copilot 
User types a question (Streamlit chat UI)
        |
        V
POST /ask  Ex: { "question": "Which warehouse has the most delays?" }
        |
        V
ask_dataframe(df, question) - ai_service.py
        |
        V
LangChain builds a prompt:
    - Injects column names for context
    - Appends the user question
    - Adds rules: use full df, use .to_markdown(), return up to 50 rows
        |
        V
Groq LLM (llama-3.3-70b-versatile) reasons about the question
        |
        V
LangChain Pandas DataFrame Agent generates Python/Pandas code
        |
        V
Agent executes the code against the in-memory DataFrame
    (up to 15 iterations for complex multi-step reasoning)
        |
        V
Agent returns final answer (plain text or Markdown table)
        |
        V
Flask returns { "answer": "..." }
        |
        V
Streamlit renders answer as Markdown (st.markdown)


# How the AI agent actually works 
The AI part uses an agent loop:

1. The LLM receives the question + column names as context
2. It reasons about what Pandas operations are needed
3. It writes Python/Pandas code as a tool call
4. LangChain executes that code against the real DataFrame
5. The LLM observes the output, and if it's not sufficient, it writes more code and repeats
6. This loop runs up to 15 iterations before the agent gives a final answer

This means the agent can handle multi-step questions like "Find all delayed orders from Warehouse WH-West, group them by product, and tell me which product has the worst average delay for Warehouse WH-West" because it can break that into multiple code executions.


