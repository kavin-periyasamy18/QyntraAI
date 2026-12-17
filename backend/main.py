
import logging
import httpx

from fastapi import FastAPI, status, HTTPException, Request
from fastapi.responses import JSONResponse
from typing import Literal
from pydantic import BaseModel, Field, field_validator

from backend.services.ollama_service import generate_ai_response


# --------------------------------------------------
# 1. Logging Configuration
# --------------------------------------------------

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)


# --------------------------------------------------
# 2. Initialize FastAPI Application
# --------------------------------------------------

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


# --------------------------------------------------
# 3. Global Exception Handler
# --------------------------------------------------

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):

    logger.exception(
        "Unhandled exception occurred: %s",
        request.url.path
    )

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal Server Error",
            "message": "Something went wrong. Please try again later."
        }
    )


# --------------------------------------------------
# 4. Test Case Request Model
# --------------------------------------------------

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

    @field_validator("title", "description", mode="before")
    @classmethod
    def remove_extra_spaces(cls, value):

        if isinstance(value, str):
            return value.strip()

        return value


# --------------------------------------------------
# 5. Test Case Response Model
# --------------------------------------------------

class TestCaseResponse(BaseModel):

    id: int
    title: str
    description: str
    priority: str


# --------------------------------------------------
# 6. AI Test Case Generator Request Model
# --------------------------------------------------

class TestCaseGenerationRequest(BaseModel):

    requirement: str = Field(
        min_length=10,
        max_length=5000,
        description="Application requirement or feature description"
    )

    test_types: list[
        Literal["positive", "negative", "boundary"]
    ] = Field(
        default=["positive", "negative", "boundary"],
        min_length=1,
        description="Types of test cases to generate"
    )

    @field_validator("requirement")
    @classmethod
    def validate_requirement(cls, value):

        value = value.strip()

        if len(value) < 10:
            raise ValueError(
                "Requirement must contain at least 10 non-space characters"
            )

        return value


# --------------------------------------------------
# 7. Temporary In-Memory Storage
# --------------------------------------------------

test_cases = [
    {
        "id": 1,
        "title": "Verify login functionality",
        "description": "Check login with valid credentials",
        "priority": "high"
    }
]


# --------------------------------------------------
# 8. Root Endpoint
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "application": "Qyntra AI",
        "tagline": "Think Smart. Test Smarter.",
        "message": "Welcome to Qyntra AI",
        "status": "Running successfully"
    }


# --------------------------------------------------
# 9. Health Check Endpoint
# --------------------------------------------------

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "application": "Qyntra AI"
    }


# --------------------------------------------------
# 10. Retrieve All Test Cases
# --------------------------------------------------

@app.get(
    "/api/test-cases",
    response_model=list[TestCaseResponse]
)
def get_test_cases():

    return test_cases


# --------------------------------------------------
# 11. Retrieve Test Case By ID
# --------------------------------------------------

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


# --------------------------------------------------
# 12. Create Single Test Case
# --------------------------------------------------

@app.post(
    "/api/test-cases",
    response_model=TestCaseResponse,
    status_code=status.HTTP_201_CREATED
)
def create_test_case(test_case: TestCaseCreate):

    # Duplicate title validation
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
        "id": max(
            (item["id"] for item in test_cases),
            default=0
        ) + 1,
        **test_case.model_dump()
    }

    test_cases.append(new_test_case)

    logger.info("Test case created: %s", new_test_case["id"])

    return new_test_case


# --------------------------------------------------
# 13. Create Multiple Test Cases
# --------------------------------------------------

@app.post(
    "/api/test-cases/bulk",
    response_model=list[TestCaseResponse],
    status_code=status.HTTP_201_CREATED
)
def create_multiple_test_cases(
    test_cases_input: list[TestCaseCreate]
):

    existing_titles = {
        item["title"].lower()
        for item in test_cases
    }

    request_titles = set()

    # Validate everything before inserting
    for test_case in test_cases_input:

        title = test_case.title.lower()

        if title in existing_titles or title in request_titles:

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Duplicate test case title: '{test_case.title}'"
            )

        if test_case.priority == "high" and len(test_case.description) < 10:

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="High priority test cases must have at least 10 characters in description"
            )

        request_titles.add(title)

    # Create test cases only after validation succeeds
    new_test_cases = []

    next_id = max(
        (item["id"] for item in test_cases),
        default=0
    ) + 1

    for index, test_case in enumerate(test_cases_input):

        new_test_case = {
            "id": next_id + index,
            **test_case.model_dump()
        }

        new_test_cases.append(new_test_case)

    test_cases.extend(new_test_cases)

    logger.info(
        "%s test cases created through bulk API",
        len(new_test_cases)
    )

    return new_test_cases


# --------------------------------------------------
# 14. AI Test Case Generator
# --------------------------------------------------

@app.post("/api/agents/test-case-generator")
async def generate_test_cases(
    request: TestCaseGenerationRequest
):

    logger.info("AI Test Case Generator request received")

    prompt = f"""
        You are a Senior QA Automation Engineer.

        Analyze the following requirement and generate
        high-quality software test cases.

        REQUIREMENT:
        {request.requirement}

        REQUESTED TEST TYPES:
        {", ".join(request.test_types)}

        INSTRUCTIONS:

        1. Generate only the requested test types:
        positive, negative, and boundary.

        2. Do not invent application functionality.

        3. Do not assume unsupported business rules.

        4. Avoid duplicate test scenarios.

        5. Generate clear, sequential, executable test steps.

        6. Ensure expected results are specific and measurable.

        7. Use realistic test data only when necessary.

        8. Cover all relevant conditions mentioned in the requirement.

        9. Include all required input fields in the test steps.

        10. Do not assume database logging, email notifications,
            account locking, or other unspecified system behavior.

        11. Each test case must have a unique Test Case ID.

        12. Assign priority based on business impact.

        13. Generate boundary test cases only when
            boundary conditions are specified.

        14. Do not invent minimum or maximum values
            when they are not provided.

        15. Return test cases in a consistent structure.

        FOR EVERY TEST CASE INCLUDE:

        Test Case ID:
        Test Case Title:
        Test Scenario:
        Test Type:
        Preconditions:
        Test Steps:
        Expected Result:
        Priority:

        Return only the generated test cases.
    """

    try:

        ai_response = await generate_ai_response(prompt)

        if not ai_response or not ai_response.strip():

            logger.error("Ollama returned an empty response")

            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="AI model returned an empty response"
            )

        logger.info("Test cases generated successfully")

        return {
            "agent": "Test Case Generator",
            "model": "qwen3:1.7b",
            "requirement": request.requirement,
            "test_types": request.test_types,
            "generated_test_cases": ai_response.strip()
        }

    except HTTPException:
        raise

    except httpx.TimeoutException:

        logger.exception("Ollama request timed out")

        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Ollama response timed out. Please try again."
        )

    except httpx.ConnectError:

        logger.exception("Unable to connect to Ollama")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to connect to Ollama. Check whether the Ollama service is running and reachable."
        )

    except httpx.HTTPStatusError as exc:

        logger.exception("Ollama returned an HTTP error")

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Ollama API returned status {exc.response.status_code}"
        )

    except httpx.HTTPError:

        logger.exception("Ollama HTTP request failed")

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Ollama API request failed"
        )

    except Exception:

        logger.exception("Unexpected AI generation error")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected error during test case generation"
        )