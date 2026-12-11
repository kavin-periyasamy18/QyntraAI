
from fastapi import FastAPI

# Initialize FastAPI application
app = FastAPI(
    title="Qyntra AI",
    description="""
    Think Smart. Test Smarter.

    An AI-powered Quality Engineering and Test Automation Platform.
    Designed to simplify test design, automation, API testing,
    and Generative AI evaluation.
    """,
    version="1.0.0"
)

# Root endpoint
@app.get("/")
def home():
    return {
        "application": "Qyntra AI",
        "tagline": "Think Smart. Test Smarter.",
        "message": "Welcome to Qyntra AI",
        "status": "Running successfully"
    }

# Health check endpoint
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Qyntra AI"
    }
