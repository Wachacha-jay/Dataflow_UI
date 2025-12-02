"""
Quick start script to help users set up and run the application.
"""

import os
import sys
from pathlib import Path


def check_dependencies():
    """Check if required packages are installed."""
    print("Checking dependencies...")
    try:
        import streamlit
        import langchain
        import langgraph
        import httpx
        import pandas
        print("✅ All dependencies installed!")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e.name}")
        print("\nPlease run: pip install -r requirements.txt")
        return False


def check_env_file():
    """Check if .env file exists."""
    print("\nChecking environment configuration...")
    env_path = Path(".env")
    
    if not env_path.exists():
        print("⚠️  .env file not found")
        print("\nCreating .env from template...")
        
        # Copy .env.example to .env
        example_path = Path(".env.example")
        if example_path.exists():
            env_path.write_text(example_path.read_text())
            print("✅ Created .env file")
            print("\n⚠️  IMPORTANT: Edit .env and add your:")
            print("   - GOOGLE_API_KEY (Gemini API key)")
            print("   - MCP_SERVER_URL (Your hosted MCP server)")
            return False
        else:
            print("❌ .env.example not found")
            return False
    else:
        # Check if values are set
        env_content = env_path.read_text()
        if "your_gemini_api_key_here" in env_content or "your-app.onrender.com" in env_content:
            print("⚠️  .env file exists but contains placeholder values")
            print("\n⚠️  IMPORTANT: Edit .env and add your:")
            print("   - GOOGLE_API_KEY (Gemini API key)")
            print("   - MCP_SERVER_URL (Your hosted MCP server)")
            return False
        else:
            print("✅ .env file configured")
            return True


def create_uploads_dir():
    """Create uploads directory if it doesn't exist."""
    print("\nSetting up uploads directory...")
    uploads_dir = Path("uploads")
    uploads_dir.mkdir(exist_ok=True)
    print("✅ Uploads directory ready")


def main():
    """Main setup and run function."""
    print("=" * 60)
    print("🚀 Agentic Data Analyst - Quick Start")
    print("=" * 60)
    print()
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Check environment
    env_ready = check_env_file()
    
    # Create uploads directory
    create_uploads_dir()
    
    print("\n" + "=" * 60)
    
    if env_ready:
        print("✅ Setup complete! Starting Streamlit app...")
        print("=" * 60)
        print()
        
        # Run streamlit
        os.system("streamlit run streamlit_app.py")
    else:
        print("⚠️  Setup incomplete!")
        print("=" * 60)
        print()
        print("Next steps:")
        print("1. Edit .env file with your API key and MCP server URL")
        print("2. Run this script again: python quick_start.py")
        print()
        print("Or manually run: streamlit run streamlit_app.py")
        print("(You can also configure in the UI sidebar)")


if __name__ == "__main__":
    main()
