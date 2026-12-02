from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.db import get_db
from app.core.security import create_access_token, get_password_hash, verify_password
from app.engines.guidance.risk_quiz import RISK_QUIZ_QUESTIONS, evaluate_risk_quiz
from app.models.entities import Portfolio, User
from app.schemas.auth import TokenResponse, UserLogin, UserRead, UserRegister

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing is not None:
        raise HTTPException(status_code=400, detail="Email already registered")

    settings = get_settings()
    user = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=get_password_hash(payload.password),
    )
    db.add(user)
    db.flush()

    portfolio = Portfolio(
        user_id=user.id,
        name="Primary Paper Portfolio",
        base_currency="INR",
        virtual_cash_inr=settings.DEFAULT_VIRTUAL_CASH_INR,
    )
    db.add(portfolio)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    token = create_access_token(subject=user.id, extra_claims={"email": user.email})
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserRead)
def me(user: User = Depends(get_current_user)):
    return user


@router.get("/risk-quiz")
def get_risk_quiz():
    return {"questions": RISK_QUIZ_QUESTIONS}


@router.post("/risk-quiz")
def submit_risk_quiz(
    answers: dict[str, int],
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = evaluate_risk_quiz(answers)
    user.risk_score = result["risk_score"]
    user.risk_profile = result["risk_profile"]
    db.commit()
    return result
