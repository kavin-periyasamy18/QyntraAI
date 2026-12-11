
from fastapi import FastAPI, status
from pydantic import BaseModel, Field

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

# Request model
class TestCaseCreate(BaseModel):
    title: str = Field(min_length=3, max_length=100)
    description: str = Field(min_length=5)
    priority: str = Field(default="medium")


# Response model
class TestCaseResponse(BaseModel):
    id: int
    title: str
    description: str
    priority: str


# Temporary in-memory storage
test_cases = [
    {
        "id": 1,
        "title": "Verify login functionality",
        "description": "Check login with valid credentials",
        "priority": "high"
    }
]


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


# GET endpoint - Retrieve all test cases
@app.get(
    "/api/test-cases",
    response_model=list[TestCaseResponse]
)
def get_test_cases():
    return test_cases


# POST endpoint - Create a new test case
@app.post(
    "/api/test-cases/bulk",
    response_model=List[TestCaseResponse],
    status_code=status.HTTP_201_CREATED
)
def create_multiple_test_cases(
    test_cases_input: List[TestCaseCreate]
):
    new_test_cases = []

    for test_case in test_cases_input:
        new_test_case = {
            "id": len(test_cases) + 1,
            **test_case.model_dump()
        }

        test_cases.append(new_test_case)
        new_test_cases.append(new_test_case)

    return new_test_cases