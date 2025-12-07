from fastapi import APIRouter, HTTPException, Request, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from datetime import timedelta
from pydantic import BaseModel
from typing import Dict, List, Optional
from sqlalchemy.orm import Session

from backend.src.services.rag_service import RAGService
from backend.src.models.user_profile import UserProfile
from backend.src.agents.quiz_agent import QuizAgent
from backend.src.agents.lab_agent import LabAgent
from backend.src.agents.explain_agent import ExplainAgent
from backend.src.services.user_service import user_service, UserService
import json
from backend.src.core.security import create_access_token, verify_token, get_password_hash, verify_password, ACCESS_TOKEN_EXPIRE_MINUTES
from backend.src.models import schemas, user
from backend.src.db.database import SessionLocal

router = APIRouter()
rag_service = RAGService()
quiz_agent = QuizAgent()
lab_agent = LabAgent()
explain_agent = ExplainAgent()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_user_service() -> UserService:
    return user_service


class QueryRequest(BaseModel):
    question: str

class QuizRequest(BaseModel):
    topic: str
    num_questions: int = 3

class QuizResponse(BaseModel):
    quiz_data: Optional[List[Dict]]

class LabRequest(BaseModel):
    topic: str

class LabResponse(BaseModel):
    lab_data: Optional[Dict]

    class Config:
        json_schema_extra = {
            "example": {
                "lab_data": {
                    "title": "Simulating a Robotic Arm",
                    "objective": "Understand basic kinematics.",
                    "materials": ["RoboDK simulator"],
                    "instructions": ["1. Open simulator.", "2. Load arm model.", "3. Move joints."],
                    "reasoning": "To grasp joint-link relationship.",
                    "expected_outcome": "Intuitive understanding of motion."
                }
            }
        }

class ExplainRequest(BaseModel):
    topic_or_code: str

class ExplainResponse(BaseModel):
    explanation: Optional[str]


@router.post("/token", response_model=schemas.Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    db_user = db.query(user.User).filter(user.User.username == form_data.username).first()
    if not db_user or not verify_password(form_data.password, db_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": db_user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/register", response_model=schemas.User)
def create_user(user_in: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(user.User).filter(user.User.username == user_in.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    hashed_password = get_password_hash(user_in.password)
    db_user = user.User(username=user_in.username, hashed_password=hashed_password, is_active=True)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


@router.get("/users/me/", response_model=schemas.User)
async def read_users_me(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    username = verify_token(token, credentials_exception)
    user_in_db = db.query(user.User).filter(user.User.username == username).first()
    if user_in_db is None:
        raise credentials_exception
    return user_in_db


@router.post("/query")
async def query_rag(request: Request, request_body: QueryRequest):
    """
    Endpoint to process a user query using the RAG service.
    """
    language = request.state.language
    
    user_id = request.headers.get("X-User-ID")
    user_profile = None
    if user_id:
        user_profile = user_service.get_user_profile(user_id)
        if not user_profile:
            pass

    response = rag_service.query(request_body.question, user_profile=user_profile, language=language)
    return {"answer": response}



@router.post("/quiz", response_model=QuizResponse)
async def generate_quiz_endpoint(quiz_request: QuizRequest):
    """
    Endpoint to generate a quiz based on a given topic.
    """
    quiz_data = quiz_agent.generate_quiz(quiz_request.topic, quiz_request.num_questions)
    if quiz_data is None:
        raise HTTPException(status_code=500, detail="Failed to generate quiz. Context might be insufficient or LLM error.")
    return {"quiz_data": quiz_data}

@router.post("/lab", response_model=LabResponse)
async def generate_lab_endpoint(lab_request: LabRequest):
    """
    Endpoint to generate lab instructions based on a given topic.
    """
    lab_data = lab_agent.generate_lab(lab_request.topic)
    if lab_data is None:
        raise HTTPException(status_code=500, detail="Failed to generate lab. Context might be insufficient or LLM error.")
    return {"lab_data": lab_data}

@router.post("/explain", response_model=ExplainResponse)
async def generate_explanation_endpoint(explain_request: ExplainRequest):
    """
    Endpoint to generate an explanation for a given topic or code snippet.
    """
    explanation = explain_agent.generate_explanation(explain_request.topic_or_code)
    if explanation is None:
        raise HTTPException(status_code=500, detail="Failed to generate explanation. Context might be insufficient or LLM error.")
    return {"explanation": explanation}