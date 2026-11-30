"""
Vercel Serverless Function entry point for CowFarm API.
This wraps the FastAPI app for Vercel's serverless environment.
"""
import os
import sys
from pathlib import Path

# Add backend to Python path
backend_dir = Path(__file__).resolve().parent.parent / "COWAFRM_2.0" / "backend"
sys.path.insert(0, str(backend_dir))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

from mangum import Mangum
from main import app

# Create ASGI handler for Vercel
handler = Mangum(app, lifespan="off")