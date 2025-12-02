"""
LangGraph Agent Workflow with Human-in-the-Loop approval.
"""

from typing import TypedDict, Annotated, Sequence, Literal
from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
import operator
import json


class AgentState(TypedDict):
    """State for the agent workflow."""
    messages: Annotated[Sequence[BaseMessage], operator.add]
    user_query: str
    execution_plan: dict
    plan_approved: bool
    execution_results: list
    current_step: int
    uploaded_file_path: str
    file_metadata: dict


class DataAnalystAgent:
    """LangGraph-based agent for data analysis with human-in-the-loop."""
    
    def __init__(self, api_key: str, model_name: str = "llama-3.3-70b-versatile"):
        """Initialize the agent with Groq API."""
        self.llm = ChatGroq(
            model=model_name,
            groq_api_key=api_key,
            temperature=0.1
        )
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow."""
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("plan", self._planning_node)
        workflow.add_node("execute", self._execution_node)
        workflow.add_node("summarize", self._summarize_node)
        
        # Set entry point
        workflow.set_entry_point("plan")
        
        # Add edges - plan goes directly to END, execution happens externally
        workflow.add_edge("plan", END)
        workflow.add_edge("execute", "summarize")
        workflow.add_edge("summarize", END)
        
        return workflow.compile()
    
    def _planning_node(self, state: AgentState) -> AgentState:
        """Generate execution plan based on user query."""
        user_query = state["user_query"]
        file_metadata = state.get("file_metadata", {})
        
        # Create planning prompt
        planning_prompt = f"""You are a data analyst AI. A user has asked: "{user_query}"

Available file information:
{json.dumps(file_metadata, indent=2) if file_metadata else "No file uploaded yet"}

Available MCP Tools (use EXACTLY these names and parameters):

1. discover_schema
   - file_path (required): string
   - sample_size (optional): integer
   - detect_relationships (optional): boolean

2. find_relationships
   - file_path (required): string
   - correlation_threshold (optional): number
   - max_relationships (optional): integer

3. analyze_data
   - file_path (required): string
   - analysis_type (optional): "descriptive", "statistical", or "comprehensive"
   - columns (optional): list of column names
   - groupby_column (optional): string

4. visualize_data ⚠️ IMPORTANT
   - file_path (required): string
   - visualization_type (required): MUST be one of: "histogram", "scatter", "line", "bar", "box", "heatmap", "correlation", "distribution", "pairplot"
   - columns (optional): list of column names
   - title (optional): string
   - output_path (optional): string

5. generate_report
   - file_path (required): string
   - report_type (optional): string
   - output_format (optional): "html", "pdf", "markdown", "json"
   - include_visualizations (optional): boolean
   - include_raw_data (optional): boolean
   - output_path (optional): string

6. clean_data
   - file_path (required): string
   - operations (required): list of "missing_values", "duplicates", "outliers", "normalize_strings", "coerce_types"
   - parameters (optional): object

CRITICAL RULES:
- For visualize_data, visualization_type is REQUIRED and must be one of the exact values listed above
- Do NOT use "dashboard" or any other visualization type not in the list
- Always include file_path parameter
- Use the exact parameter names shown above

Create a detailed execution plan with the following structure:
{{
    "goal": "Brief description of what we're trying to achieve",
    "steps": [
        {{
            "step_number": 1,
            "tool": "tool_name",
            "description": "What this step does",
            "parameters": {{"param1": "value1"}},
            "reasoning": "Why this step is needed"
        }}
    ],
    "expected_outcome": "What results we expect"
}}

Return ONLY the JSON, no additional text."""
        
        messages = [
            SystemMessage(content="You are a data analysis planning expert."),
            HumanMessage(content=planning_prompt)
        ]
        
        response = self.llm.invoke(messages)
        
        try:
            # Parse the execution plan
            plan_text = response.content
            # Extract JSON from markdown code blocks if present
            if "```json" in plan_text:
                plan_text = plan_text.split("```json")[1].split("```")[0].strip()
            elif "```" in plan_text:
                plan_text = plan_text.split("```")[1].split("```")[0].strip()
            
            execution_plan = json.loads(plan_text)
        except json.JSONDecodeError:
            execution_plan = {
                "goal": "Parse user query and create analysis plan",
                "steps": [{
                    "step_number": 1,
                    "tool": "analyze_data",
                    "description": "Analyze the uploaded data",
                    "parameters": {},
                    "reasoning": "User requested data analysis"
                }],
                "expected_outcome": "Analysis results"
            }
        
        return {
            **state,
            "execution_plan": execution_plan,
            "plan_approved": False,
            "messages": [AIMessage(content=f"I've created an execution plan: {json.dumps(execution_plan, indent=2)}")]
        }
    
    def _execution_node(self, state: AgentState) -> AgentState:
        """Execute the approved plan (actual execution happens via MCP client)."""
        # This node marks that execution should begin
        # Actual tool calls are made by the Streamlit app using MCP client
        return {
            **state,
            "current_step": 0,
            "execution_results": []
        }
    
    def _summarize_node(self, state: AgentState) -> AgentState:
        """Summarize the execution results."""
        results = state.get("execution_results", [])
        
        summary_prompt = f"""Summarize the following data analysis results in a clear, concise way:

Results:
{json.dumps(results, indent=2)}

Provide:
1. Key findings
2. Important insights
3. Recommendations (if applicable)
"""
        
        messages = [
            SystemMessage(content="You are a data analysis expert."),
            HumanMessage(content=summary_prompt)
        ]
        
        response = self.llm.invoke(messages)
        
        return {
            **state,
            "messages": [AIMessage(content=response.content)]
        }
    
    def create_plan(self, user_query: str, file_path: str = "", file_metadata: dict = None) -> dict:
        """Create an execution plan for the user query."""
        initial_state = {
            "messages": [],
            "user_query": user_query,
            "execution_plan": {},
            "plan_approved": False,
            "execution_results": [],
            "current_step": 0,
            "uploaded_file_path": file_path,
            "file_metadata": file_metadata or {}
        }
        
        # Run only the planning node
        result = self.graph.invoke(initial_state)
        return result.get("execution_plan", {})
    
    def summarize_results(self, results: list) -> str:
        """Summarize execution results."""
        state = {
            "messages": [],
            "user_query": "",
            "execution_plan": {},
            "plan_approved": True,
            "execution_results": results,
            "current_step": 0,
            "uploaded_file_path": "",
            "file_metadata": {}
        }
        
        summary_result = self._summarize_node(state)
        if summary_result.get("messages"):
            return summary_result["messages"][-1].content
        return "Analysis complete."

