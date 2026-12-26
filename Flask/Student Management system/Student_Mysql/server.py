# FastAPI + SQLAlchemy + MySQL.  Run: uvicorn server:app --reload
import os
from datetime import date
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text, Column, Integer, String, Float, Boolean, Date
from sqlalchemy.engine import make_url
from sqlalchemy.orm import declarative_base, sessionmaker, Session

# Change username/password here if needed
DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://root:root@localhost:3306/student_app_db")
url = make_url(DATABASE_URL)
if url.drivername.startswith("mysql"):   # create the database on first run
    with create_engine(url.set(database="")).connect() as c:
        c.execute(text(f"CREATE DATABASE IF NOT EXISTS {url.database}"))
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

app = FastAPI(title="Student Management")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def row(obj):
    return {c.name: getattr(obj, c.name) for c in obj.__table__.columns}

def listing(items):
    return {"count": len(items), "data": [row(i) for i in items]}

def find(db, model, item_id):
    item = db.get(model, item_id)
    if not item:
        raise HTTPException(404, f"{model.__name__} {item_id} not found")
    return item

def save(db, item, message):
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"message": message, "data": row(item)}

class Student(Base):
    __tablename__ = "students"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    department = Column(String(100), nullable=False)
    marks = Column(Float, nullable=False)

class Attendance(Base):
    __tablename__ = "attendance"
    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, nullable=False)
    date = Column(Date, nullable=False)
    status = Column(String(10), nullable=False)

class StudentIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    department: str = Field(min_length=1, max_length=100)
    marks: float = Field(ge=0, le=100)

class AttendanceIn(BaseModel):
    status: str = Field("Present", pattern="^(Present|Absent)$")

Base.metadata.create_all(engine)

# ---------- CRUD ----------
@app.post("/students", status_code=201)
def create(body: StudentIn, db: Session = Depends(get_db)):
    return save(db, Student(**body.model_dump()), "Student added")

@app.get("/students")
def get_all(db: Session = Depends(get_db)):
    return listing(db.query(Student).all())

@app.get("/students/{item_id}")
def get_one(item_id: int, db: Session = Depends(get_db)):
    return row(find(db, Student, item_id))

@app.put("/students/{item_id}")
def update(item_id: int, body: StudentIn, db: Session = Depends(get_db)):
    item = find(db, Student, item_id)
    for key, value in body.model_dump().items():
        setattr(item, key, value)
    return save(db, item, "Student updated")

@app.delete("/students/{item_id}")
def delete(item_id: int, db: Session = Depends(get_db)):
    item = find(db, Student, item_id)
    db.query(Attendance).filter_by(student_id=item_id).delete()
    db.delete(item)
    db.commit()
    return {"message": "Student deleted"}

@app.get("/search-student/{term}")
def search(term: str, db: Session = Depends(get_db)):
    return listing(db.query(Student).filter(Student.name.ilike(f"%{term}%")).all())

@app.get("/students/department/{name}")
def by_department(name: str, db: Session = Depends(get_db)):
    return listing(db.query(Student).filter(Student.department == name).all())

@app.post("/attendance/{item_id}")
def mark(item_id: int, body: AttendanceIn, db: Session = Depends(get_db)):
    find(db, Student, item_id)
    rec = db.query(Attendance).filter_by(student_id=item_id, date=date.today()).first()
    rec = rec or Attendance(student_id=item_id, date=date.today())
    rec.status = body.status
    return save(db, rec, f"Marked {body.status}")

@app.get("/attendance")
def attendance(db: Session = Depends(get_db)):
    return listing(db.query(Attendance).all())

@app.get("/top-students")
def toppers(min_marks: float = 75, db: Session = Depends(get_db)):
    return listing(db.query(Student).filter(Student.marks >= min_marks).all())

if __name__ == "__main__":   # so that "python server.py" also works
    import uvicorn
    uvicorn.run("server:app", port=8000, reload=True)