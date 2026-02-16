#!/usr/bin/env python3
"""
Resume Matcher API Entry Point

This is the main entry point for the Resume Matcher API application.
It imports and runs the FastAPI application from the organized source structure.
"""

import sys
import os

# Add the current directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import and run the API
if __name__ == "__main__":
    import uvicorn
    from src.api.api import app

    # Run the application
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=True,
        reload_dirs=["src/", "config/"]
    )