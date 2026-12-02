import os
import time

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:1234@localhost:5432/app",
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()


class Note(Base):
    __tablename__ = "notes"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    content = Column(String, nullable=False, default="")


class NoteIn(BaseModel):
    title: str
    content: str = ""


class NoteOut(BaseModel):
    id: int
    title: str
    content: str
    model_config = ConfigDict(from_attributes=True)


app = FastAPI(title="NoteApi")


@app.on_event("startup")
def startup():
    """Пытаемся создать таблицы, пока БД не станет доступной."""
    for _ in range(15):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except Exception:
            time.sleep(2)


@app.get("/")
def root():
    return {"service": "NoteApi", "version": "v2", "status": "ok", "updated": True}

@app.get("/notes", response_model=list[NoteOut])
def list_notes():
    with SessionLocal() as db:
        return db.query(Note).all()


@app.get("/notes/{note_id}", response_model=NoteOut)
def get_note(note_id: int):
    with SessionLocal() as db:
        note = db.get(Note, note_id)
        if not note:
            raise HTTPException(status_code=404)
        return note


@app.post("/notes", response_model=NoteOut, status_code=201)
def create_note(payload: NoteIn):
    with SessionLocal() as db:
        note = Note(title=payload.title, content=payload.content)
        db.add(note)
        db.commit()
        db.refresh(note)
        return note


@app.put("/notes/{note_id}", response_model=NoteOut)
def update_note(note_id: int, payload: NoteIn):
    with SessionLocal() as db:
        note = db.get(Note, note_id)
        if not note:
            raise HTTPException(status_code=404)
        note.title = payload.title
        note.content = payload.content
        db.commit()
        db.refresh(note)
        return note


@app.delete("/notes/{note_id}", status_code=204)
def delete_note(note_id: int):
    with SessionLocal() as db:
        note = db.get(Note, note_id)
        if not note:
            raise HTTPException(status_code=404)
        db.delete(note)
        db.commit()
