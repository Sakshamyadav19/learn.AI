
import sys
import os
try:
    print("Checking imports...")
    from fastapi import FastAPI
    import uvicorn
    import openai
    import requests
    print("Imports OK.")
    
    # Check if we can import our modules
    sys.path.append(os.getcwd())
    from backend.orchestrator import ContentOrchestrator
    
    print("Module imports OK.")
    print("Setup verification passed.")
except Exception as e:
    print(f"Verification failed: {e}")
    sys.exit(1)
