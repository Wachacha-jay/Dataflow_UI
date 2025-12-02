"""
Configuration management for the Agentic Data Analyst frontend.
"""

import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Application configuration."""
    
    # Groq API
    GROQ_API_KEY: Optional[str] = os.getenv("GROQ_API_KEY")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    
    # MCP Server
    MCP_SERVER_URL: Optional[str] = os.getenv("MCP_SERVER_URL")
    
    # File Upload Settings
    MAX_FILE_SIZE_MB: int = 100
    ALLOWED_EXTENSIONS: list[str] = [".csv", ".xlsx", ".xls", ".json", ".parquet"]
    
    # Streamlit Settings
    PAGE_TITLE: str = "Agentic Data Analyst"
    PAGE_ICON: str = "📊"
    LAYOUT: str = "wide"
    
    @classmethod
    def validate(cls) -> tuple[bool, list[str]]:
        """Validate configuration and return status with error messages."""
        errors = []
        
        if not cls.GROQ_API_KEY:
            errors.append("GROQ_API_KEY is not set")
        
        if not cls.MCP_SERVER_URL:
            errors.append("MCP_SERVER_URL is not set")
        
        return len(errors) == 0, errors


config = Config()
