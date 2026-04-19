from datetime import datetime
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import Column, DateTime, Integer, String, Text, create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

DATABASE_URL = "sqlite:///./help.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class HelpPost(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(20), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    contact = Column(String(200), nullable=False)
    phone = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


Base.metadata.create_all(bind=engine)


class HelpPostCreate(BaseModel):
    category: str = Field(..., description="food or blood")
    title: str = Field(..., min_length=5, max_length=200)
    description: str = Field(..., min_length=10, max_length=2000)
    contact: str = Field(..., min_length=3, max_length=200)
    phone: str = Field(..., min_length=3, max_length=100)


class HelpPostRead(BaseModel):
    id: int
    category: str
    title: str
    description: str
    contact: str
    phone: str
    created_at: datetime

    class Config:
        orm_mode = True


app = FastAPI(title="Social Help API", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/", response_model=dict)
def root():
    return {"message": "Social Help API is running"}


@app.get("/posts/", response_model=List[HelpPostRead])
def list_posts(category: Optional[str] = None, search: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(HelpPost)
    if category:
        query = query.filter(HelpPost.category == category.lower())
    if search:
        wildcard = f"%{search.lower()}%"
        query = query.filter(
            HelpPost.title.ilike(wildcard)
            | HelpPost.description.ilike(wildcard)
            | HelpPost.contact.ilike(wildcard)
        )
    return query.order_by(HelpPost.created_at.desc()).all()


@app.get("/posts/{post_id}", response_model=HelpPostRead)
def read_post(post_id: int, db: Session = Depends(get_db)):
    post = db.query(HelpPost).filter(HelpPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return post


@app.post("/posts/", response_model=HelpPostRead, status_code=201)
def create_post(payload: HelpPostCreate, db: Session = Depends(get_db)):
    category = payload.category.strip().lower()
    if category not in {"food", "blood"}:
        raise HTTPException(status_code=400, detail="Category must be 'food' or 'blood'")

    post = HelpPost(
        category=category,
        title=payload.title.strip(),
        description=payload.description.strip(),
        contact=payload.contact.strip(),
        phone=payload.phone.strip(),
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return post
