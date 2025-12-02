"""
MCP Client for communicating with the hosted MCP server.
"""

import httpx
from typing import Any, Dict, List, Optional
import json


class MCPClient:
    """Client for interacting with the MCP server."""
    
    def __init__(self, base_url: str):
        """Initialize MCP client with server URL."""
        self.base_url = base_url.rstrip("/")
        self.client = httpx.AsyncClient(timeout=60.0)
    
    async def health_check(self) -> bool:
        """Check if MCP server is healthy."""
        try:
            response = await self.client.get(f"{self.base_url}/health")
            return response.status_code == 200
        except Exception:
            return False
    
    async def get_server_info(self) -> Dict[str, Any]:
        """Get server information including available tools."""
        try:
            response = await self.client.get(f"{self.base_url}/info")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise Exception(f"Failed to get server info: {str(e)}")
    
    async def list_tools(self) -> List[str]:
        """Get list of available tool names."""
        info = await self.get_server_info()
        return info.get("tools", [])
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Call an MCP tool with given arguments.
        
        Note: This is a simplified implementation. For a production MCP server,
        you would typically use the MCP protocol to call tools. Since your server
        is FastAPI-based, we'll need to add REST endpoints for tool execution.
        
        Args:
            tool_name: Name of the tool to call
            arguments: Dictionary of arguments for the tool
            
        Returns:
            Dictionary containing the tool execution result
        """
        try:
            # Try calling via a tools endpoint
            response = await self.client.post(
                f"{self.base_url}/mcp/tools/call",
                json={
                    "name": tool_name,
                    "arguments": arguments
                }
            )
            
            if response.status_code == 404:
                # Fallback: Try direct tool endpoint
                response = await self.client.post(
                    f"{self.base_url}/tools/{tool_name}",
                    json=arguments
                )
            
            response.raise_for_status()
            return {
                "success": True,
                "data": response.json()
            }
            
        except httpx.HTTPStatusError as e:
            error_msg = f"HTTP {e.response.status_code}"
            try:
                error_detail = e.response.json()
                error_msg += f": {error_detail}"
            except:
                error_msg += f": {e.response.text}"
            
            return {
                "success": False,
                "error": error_msg
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
