"""
Streamlit UI for Agentic Data Analyst with file upload, preview, and human-in-the-loop approval.
"""

import streamlit as st
import pandas as pd
import json
import asyncio
from pathlib import Path
import plotly.express as px
from datetime import datetime

from config import config
from mcp_client import MCPClient
from agent_workflow import DataAnalystAgent


# Page configuration
st.set_page_config(
    page_title=config.PAGE_TITLE,
    page_icon=config.PAGE_ICON,
    layout=config.LAYOUT
)


def init_session_state():
    """Initialize Streamlit session state."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "execution_plan" not in st.session_state:
        st.session_state.execution_plan = None
    if "plan_approved" not in st.session_state:
        st.session_state.plan_approved = None
    if "uploaded_file_path" not in st.session_state:
        st.session_state.uploaded_file_path = None
    if "file_metadata" not in st.session_state:
        st.session_state.file_metadata = None
    if "agent" not in st.session_state:
        st.session_state.agent = None
    if "mcp_client" not in st.session_state:
        st.session_state.mcp_client = None
    if "execution_results" not in st.session_state:
        st.session_state.execution_results = []


def get_file_metadata(df: pd.DataFrame, filename: str) -> dict:
    """Extract metadata from uploaded file."""
    return {
        "filename": filename,
        "rows": len(df),
        "columns": len(df.columns),
        "column_names": df.columns.tolist(),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "memory_usage_mb": df.memory_usage(deep=True).sum() / 1024 / 1024,
        "missing_values": df.isnull().sum().to_dict(),
        "upload_time": datetime.now().isoformat()
    }


def display_file_preview(df: pd.DataFrame, metadata: dict):
    """Display file preview and metadata."""
    st.subheader("📄 File Preview")
    
    # Metadata in columns
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Rows", f"{metadata['rows']:,}")
    with col2:
        st.metric("Columns", metadata['columns'])
    with col3:
        st.metric("Size", f"{metadata['memory_usage_mb']:.2f} MB")
    with col4:
        missing_total = sum(metadata['missing_values'].values())
        st.metric("Missing Values", f"{missing_total:,}")
    
    # Data preview tabs
    tab1, tab2, tab3 = st.tabs(["📊 Data Preview", "📋 Column Info", "🔍 Statistics"])
    
    with tab1:
        st.dataframe(df.head(100), use_container_width=True)
    
    with tab2:
        col_info = pd.DataFrame({
            "Column": df.columns,
            "Type": [str(dtype) for dtype in df.dtypes],
            "Missing": [metadata['missing_values'][col] for col in df.columns],
            "Missing %": [f"{(metadata['missing_values'][col] / metadata['rows'] * 100):.1f}%" for col in df.columns]
        })
        st.dataframe(col_info, use_container_width=True)
    
    with tab3:
        st.dataframe(df.describe(), use_container_width=True)


def display_execution_plan(plan: dict):
    """Display execution plan with approve/reject buttons."""
    st.subheader("🎯 Execution Plan")
    
    st.info(f"**Goal:** {plan.get('goal', 'No goal specified')}")
    
    st.markdown("### Steps:")
    for step in plan.get('steps', []):
        with st.expander(f"Step {step['step_number']}: {step['tool']}", expanded=True):
            st.markdown(f"**Description:** {step['description']}")
            st.markdown(f"**Reasoning:** {step['reasoning']}")
            st.json(step.get('parameters', {}))
    
    st.markdown(f"**Expected Outcome:** {plan.get('expected_outcome', 'Not specified')}")
    
    # Approval buttons
    col1, col2 = st.columns(2)
    with col1:
        if st.button("✅ Approve Plan", type="primary", use_container_width=True):
            st.session_state.plan_approved = True
            st.rerun()
    with col2:
        if st.button("❌ Reject Plan", type="secondary", use_container_width=True):
            st.session_state.plan_approved = False
            st.session_state.execution_plan = None
            st.session_state.messages.append({
                "role": "system",
                "content": "Plan rejected. Please provide feedback or ask a new question."
            })
            st.rerun()


async def execute_plan_async(mcp_client: MCPClient, plan: dict, file_path: str):
    """Execute the approved plan using MCP tools."""
    results = []
    
    for step in plan.get('steps', []):
        tool_name = step['tool']
        parameters = step.get('parameters', {})
        
        # ALWAYS use the uploaded file path from session state
        # Override whatever the agent put in parameters
        if file_path:
            parameters['file_path'] = file_path
        
        st.info(f"Executing Step {step['step_number']}: {step['description']}")
        
        try:
            result = await mcp_client.call_tool(tool_name, parameters)
            
            success = result.get('success', False)
            results.append({
                "step": step['step_number'],
                "tool": tool_name,
                "success": success,
                "result": result.get('data') if success else result
            })
            
            if success:
                st.success(f"✅ Step {step['step_number']} completed")
            else:
                st.error(f"❌ Step {step['step_number']} failed: {result.get('error', 'Unknown error')}")
        except Exception as e:
            st.error(f"❌ Error in step {step['step_number']}: {str(e)}")
            results.append({
                "step": step['step_number'],
                "tool": tool_name,
                "success": False,
                "error": str(e)
            })
    
    return results


def execute_plan_sync(mcp_client: MCPClient, plan: dict, file_path: str):
    """Synchronous wrapper for execute_plan_async."""
    import nest_asyncio
    nest_asyncio.apply()
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(execute_plan_async(mcp_client, plan, file_path))
    finally:
        loop.close()


def main():
    """Main Streamlit application."""
    init_session_state()
    
    # Header
    st.title("📊 Agentic Data Analyst")
    st.markdown("Upload your data, ask questions, and let the AI agent analyze it for you!")
    
    # Sidebar configuration
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # API Key input
        api_key = st.text_input(
            "Groq API Key",
            value=config.GROQ_API_KEY or "",
            type="password",
            help="Enter your Groq API key from https://console.groq.com"
        )
        
        # MCP Server URL
        mcp_url = st.text_input(
            "MCP Server URL",
            value=config.MCP_SERVER_URL or "",
            help="URL of your hosted MCP server"
        )
        
        # Model selection
        model = st.selectbox(
            "Groq Model",
            [
                "llama-3.3-70b-versatile",
                "llama-3.1-70b-versatile",
                "llama-3.1-8b-instant",
                "mixtral-8x7b-32768"
            ],
            index=0,
            help="Choose the Groq model for analysis"
        )
        
        st.divider()
        
        # Initialize agent and MCP client
        if api_key and mcp_url:
            if st.session_state.agent is None:
                st.session_state.agent = DataAnalystAgent(api_key, model)
                st.success("✅ Agent initialized")
            
            if st.session_state.mcp_client is None:
                st.session_state.mcp_client = MCPClient(mcp_url)
                
                # Check MCP server health
                if asyncio.run(st.session_state.mcp_client.health_check()):
                    st.success("✅ MCP Server connected")
                else:
                    st.error("❌ MCP Server unreachable")
        else:
            st.warning("⚠️ Please configure API key and MCP server URL")
        
        st.divider()
        
        # Clear conversation
        if st.button("🗑️ Clear Conversation", use_container_width=True):
            st.session_state.messages = []
            st.session_state.execution_plan = None
            st.session_state.plan_approved = None
            st.session_state.execution_results = []
            st.rerun()
    
    # File upload section
    st.header("📁 Upload Data")
    uploaded_file = st.file_uploader(
        "Choose a data file",
        type=["csv", "xlsx", "xls", "json", "parquet"],
        help=f"Maximum file size: {config.MAX_FILE_SIZE_MB}MB"
    )
    
    if uploaded_file is not None:
        try:
            # Save uploaded file to UI uploads directory
            upload_dir = Path("uploads")
            upload_dir.mkdir(exist_ok=True)
            local_file_path = upload_dir / uploaded_file.name
            
            with open(local_file_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
            
            # Also copy to MCP server's data directory (if running locally)
            # This assumes MCP server is at ../Dataflow/data/
            mcp_data_dir = Path("../Dataflow/data").resolve()
            if mcp_data_dir.exists():
                mcp_file_path = mcp_data_dir / uploaded_file.name
                with open(mcp_file_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                # Use JUST the filename - server will look in its data directory
                server_file_path = uploaded_file.name
            else:
                # Fallback to local path
                server_file_path = str(local_file_path.absolute())
            
            # Read file based on extension
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(local_file_path)
            elif uploaded_file.name.endswith(('.xlsx', '.xls')):
                df = pd.read_excel(local_file_path)
            elif uploaded_file.name.endswith('.json'):
                df = pd.read_json(local_file_path)
            elif uploaded_file.name.endswith('.parquet'):
                df = pd.read_parquet(local_file_path)
            
            # Store the server file path in session state
            st.session_state.uploaded_file_path = server_file_path
            st.session_state.file_metadata = get_file_metadata(df, uploaded_file.name)
            
            # Display preview
            display_file_preview(df, st.session_state.file_metadata)
            
        except Exception as e:
            st.error(f"Error loading file: {str(e)}")
    
    # Chat interface
    st.header("💬 Chat with Your Data")
    
    # Display chat messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    # Show execution plan if exists and not approved
    if st.session_state.execution_plan and st.session_state.plan_approved is None:
        display_execution_plan(st.session_state.execution_plan)
    
    # Execute plan if approved
    if st.session_state.execution_plan and st.session_state.plan_approved is True:
        with st.spinner("Executing plan..."):
            results = execute_plan_sync(
                st.session_state.mcp_client,
                st.session_state.execution_plan,
                st.session_state.uploaded_file_path
            )
            
            st.session_state.execution_results = results
            
            # Generate summary using the agent
            summary = st.session_state.agent.summarize_results(results)
            
            st.session_state.messages.append({
                "role": "assistant",
                "content": f"Execution completed! {len([r for r in results if r.get('success')])} out of {len(results)} steps succeeded.\n\n**Summary:**\n{summary}"
            })
            
            # Display results
            st.subheader("📊 Execution Results")
            for result in results:
                with st.expander(f"Step {result['step']}: {result['tool']}", expanded=True):
                    if result.get('success'):
                        st.json(result['result'])
                    else:
                        st.error(result.get('error', 'Unknown error'))
            
            # Reset for next query
            st.session_state.execution_plan = None
            st.session_state.plan_approved = None
    
    # Chat input
    if prompt := st.chat_input("Ask a question about your data..."):
        if not api_key or not mcp_url:
            st.error("Please configure API key and MCP server URL in the sidebar")
            return
        
        if not st.session_state.uploaded_file_path:
            st.warning("Please upload a data file first")
            return
        
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Generate execution plan
        with st.chat_message("assistant"):
            with st.spinner("Creating execution plan..."):
                execution_plan = st.session_state.agent.create_plan(
                    user_query=prompt,
                    file_path=st.session_state.uploaded_file_path,
                    file_metadata=st.session_state.file_metadata
                )
                
                st.session_state.execution_plan = execution_plan
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": "I've created an execution plan. Please review and approve it below."
                })
        
        st.rerun()


if __name__ == "__main__":
    main()
