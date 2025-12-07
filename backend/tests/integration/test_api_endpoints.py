import pytest
from httpx import AsyncClient
from backend.main import app # Import the FastAPI app instance
from backend.src.api.endpoints import rag_service # Import the RAGService instance for mocking

@pytest.fixture(scope="module")
async def async_client():
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client

# --- Test /query endpoint ---
@pytest.mark.asyncio
async def test_query_endpoint_success(async_client):
    # This test assumes Ollama is running and has 'llama2' model pulled
    # and ChromaDB is populated by process_markdown.py
    # This is a true integration test, so external services need to be ready
    
    # We can create a user first to test personalization, or query without one
    # Create a user to test X-User-ID
    user_profile_data = {
        "username": "test_user",
        "preferred_language": "en",
        "reading_level": "intermediate",
        "interests": ["kinematics"]
    }
    create_user_response = await async_client.post("/users/", json=user_profile_data)
    assert create_user_response.status_code == 200
    user_id = create_user_response.json().get("id")
    assert user_id is not None

    response = await async_client.post(
        "/query", 
        json={"question": "What is forward kinematics?"},
        headers={"X-User-ID": user_id, "X-Language": "en"}
    )
    assert response.status_code == 200
    assert "answer" in response.json()
    assert isinstance(response.json()["answer"], str)
    # Basic check for expected content, assuming LLM works
    assert len(response.json()["answer"]) > 50

@pytest.mark.asyncio
async def test_query_endpoint_no_ollama(async_client):
    # Temporarily disable LLM in RAGService for this test
    original_llm = rag_service.llm
    rag_service.llm = None
    try:
        response = await async_client.post("/query", json={"question": "Test question"})
        assert response.status_code == 200
        assert "LLM is not initialized" in response.json()["answer"]
    finally:
        rag_service.llm = original_llm # Restore LLM

# --- Test /users endpoints ---
@pytest.mark.asyncio
async def test_create_read_update_user_profile(async_client):
    # Create user
    user_data = {
        "username": "testuser",
        "preferred_language": "en",
        "reading_level": "beginner",
        "interests": ["locomotion"]
    }
    response = await async_client.post("/users/", json=user_data)
    assert response.status_code == 200
    created_user = response.json()
    assert created_user["username"] == "testuser"
    user_id = created_user["id"]
    assert user_id is not None

    # Read user
    response = await async_client.get(f"/users/{user_id}")
    assert response.status_code == 200
    read_user = response.json()
    assert read_user["id"] == user_id
    assert read_user["reading_level"] == "beginner"

    # Update user
    updated_user_data = {
        **read_user,
        "reading_level": "advanced",
        "interests": ["kinematics", "dynamics"]
    }
    response = await async_client.put(f"/users/{user_id}", json=updated_user_data)
    assert response.status_code == 200
    updated_user = response.json()
    assert updated_user["reading_level"] == "advanced"
    assert "kinematics" in updated_user["interests"]

    # Read non-existent user
    response = await async_client.get("/users/nonexistent")
    assert response.status_code == 404

# --- Test /quiz endpoint ---
@pytest.mark.asyncio
async def test_quiz_endpoint_success(async_client):
    # This assumes QuizAgent's LLM is functioning
    response = await async_client.post("/quiz", json={"topic": "Robot Kinematics", "num_questions": 1})
    assert response.status_code == 200
    quiz_data = response.json()["quiz_data"]
    assert isinstance(quiz_data, list)
    assert len(quiz_data) == 1
    assert "question" in quiz_data[0]
    assert "options" in quiz_data[0]
    assert "correct_answer" in quiz_data[0]

# --- Test /lab endpoint ---
@pytest.mark.asyncio
async def test_lab_endpoint_success(async_client):
    # This assumes LabAgent's LLM is functioning
    response = await async_client.post("/lab", json={"topic": "Simulating a Robotic Arm"})
    assert response.status_code == 200
    lab_data = response.json()["lab_data"]
    assert isinstance(lab_data, dict)
    assert "title" in lab_data
    assert "instructions" in lab_data

# --- Test /explain endpoint ---
@pytest.mark.asyncio
async def test_explain_endpoint_success(async_client):
    # This assumes ExplainAgent's LLM is functioning
    response = await async_client.post("/explain", json={"topic_or_code": "What is a PID controller?"})
    assert response.status_code == 200
    explanation = response.json()["explanation"]
    assert isinstance(explanation, str)
    assert len(explanation) > 50
