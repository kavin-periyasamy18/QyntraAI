
from fastapi import FastAPI, status, HTTPException, Request
from fastapi.responses import JSONResponse
from typing import Literal
from pydantic import BaseModel, Field, field_validator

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

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal Server Error",
            "message": "Something went wrong. Please try again later."
        }
    )

# Request model
class TestCaseCreate(BaseModel):

    title: str = Field(
        min_length=3,
        max_length=100,
        description="Test case title"
    )

    description: str = Field(
        min_length=5,
        description="Test case description"
    )

    priority: Literal["low", "medium", "high"] = Field(
        default="medium",
        description="Test case priority"
    )

    # Remove leading and trailing spaces
    @field_validator("title", "description", mode="before")
    @classmethod
    def remove_extra_spaces(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value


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
    response_model = list[TestCaseResponse]
)
def get_test_cases():
    return test_cases

# GET endpoint - Retrieve a test case by ID
@app.get(
    "/api/test-cases/{test_case_id}",
    response_model=TestCaseResponse
)
def get_test_case_by_id(test_case_id: int):

    for test_case in test_cases:
        if test_case["id"] == test_case_id:
            return test_case

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Test case with ID {test_case_id} not found"
    )

# POST endpoint - Create a new test case
@app.post(
    "/api/test-cases",
    response_model=TestCaseResponse,
    status_code=status.HTTP_201_CREATED
)
def create_test_case(test_case: TestCaseCreate):

    # Check duplicate title
    for existing_test_case in test_cases:
        if existing_test_case["title"].lower() == test_case.title.lower():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Test case with title '{test_case.title}' already exists"
            )

    # Business validation
    if test_case.priority == "high" and len(test_case.description) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="High priority test cases must have at least 10 characters in description"
        )

    new_test_case = {
        "id": len(test_cases) + 1,
        **test_case.model_dump()
    }

    test_cases.append(new_test_case)

    return new_test_case

# POST endpoint - Create a multiple test cases
@app.post(
    "/api/test-cases/bulk",
    response_model=list[TestCaseResponse],
    status_code=status.HTTP_201_CREATED
)
def create_multiple_test_cases(
    test_cases_input: list[TestCaseCreate]
):

    new_test_cases = []

    for test_case in test_cases_input:

        # Check duplicate against existing test cases
        for existing_test_case in test_cases:
            if existing_test_case["title"].lower() == test_case.title.lower():
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Test case with title '{test_case.title}' already exists"
                )

        # Check duplicate within the current bulk request
        for new_test_case in new_test_cases:
            if new_test_case["title"].lower() == test_case.title.lower():
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Duplicate title '{test_case.title}' in bulk request"
                )

        # Business validation
        if test_case.priority == "high" and len(test_case.description) < 10:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="High priority test cases must have at least 10 characters in description"
            )

        new_test_case = {
            "id": len(test_cases) + len(new_test_cases) + 1,
            **test_case.model_dump()
        }

        new_test_cases.append(new_test_case)

    # Add all test cases after validation succeeds
    test_cases.extend(new_test_cases)

    return new_test_cases