# Dataflow UI - Agentic Data Analyst

A Streamlit-based frontend for agentic data analysis using LangGraph, LangChain, and Gemini API.

## Features

- 📁 **File Upload**: Support for CSV, Excel, JSON, and Parquet files
- 📊 **Data Preview**: View data, column info, and statistics
- 🤖 **AI Agent**: LangGraph-based agent with Groq API (Llama models)
- ✅ **Human-in-the-Loop**: Review and approve execution plans before running
- 🔧 **MCP Integration**: Connect to hosted MCP server for data analysis tools
- 💬 **Chat Interface**: Natural language interaction with your data

## Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure environment variables:**
   Copy `.env.example` to `.env` and fill in your values:
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env`:
   ```
   GROQ_API_KEY=your_groq_api_key
   MCP_SERVER_URL=https://your-mcp-server.onrender.com
   ```

3. **Run the application:**
   ```bash
   streamlit run streamlit_app.py
   ```

## Usage

1. **Configure**: Enter your Groq API key and MCP server URL in the sidebar
2. **Upload Data**: Upload a CSV, Excel, JSON, or Parquet file
3. **Preview**: Review file metadata, data preview, and statistics
4. **Ask Questions**: Type natural language queries about your data
5. **Review Plan**: The AI agent will create an execution plan for approval
6. **Approve**: Review and approve the plan to execute
7. **View Results**: See analysis results, visualizations, and insights

## Example Queries

- "Analyze the sales data and find correlations between columns"
- "Clean this dataset by removing duplicates and handling missing values"
- "Create a visualization showing the distribution of prices"
- "Generate a comprehensive report of this data"
- "Discover the schema and relationships in this dataset"

## Architecture

```
User Query → LangGraph Agent → Execution Plan → Human Approval → MCP Tools → Results
```

## Available MCP Tools

- `discover_schema` - Discover and infer schema from data
- `find_relationships` - Find correlations and associations
- `analyze_data` - Perform comprehensive analysis
- `visualize_data` - Create visualizations
- `generate_report` - Generate data reports
- `clean_data` - Clean and preprocess data

## Project Structure

```
Dataflow_UI/
├── streamlit_app.py      # Main Streamlit application
├── agent_workflow.py     # LangGraph agent workflow
├── mcp_client.py         # MCP server client
├── config.py             # Configuration management
├── requirements.txt      # Python dependencies
├── .env.example          # Environment variables template
└── uploads/              # Uploaded files directory
```
