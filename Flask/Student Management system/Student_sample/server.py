# In-memory version (Flask). Run: python server.py   Data is lost on restart.
from datetime import date
from itertools import count
from flask import Flask, request, jsonify, abort
from flask_cors import CORS

app = Flask(__name__)
CORS(app)
students, attendance = {}, {}
next_id, next_record = count(1), count(1)

@app.errorhandler(400)
@app.errorhandler(404)
@app.errorhandler(422)
def on_error(e):
    return jsonify(detail=e.description), e.code

def listing(items):
    return jsonify(count=len(items), data=items)

def find(sid):
    if sid not in students:
        abort(404, f"Student {sid} not found")
    return students[sid]

def read_student():
    d = request.get_json(silent=True) or {}
    try:
        s = {"name": str(d["name"]).strip(), "department": str(d["department"]).strip(), "marks": float(d["marks"])}
    except (KeyError, TypeError, ValueError):
        abort(422, "Name, department and marks are required")
    if not s["name"] or not s["department"] or not 0 <= s["marks"] <= 100:
        abort(422, "Marks must be 0 to 100 and no field can be empty")
    return s

@app.post("/students")
def create():
    s = read_student()
    s = {"id": next(next_id), **s}
    students[s["id"]] = s
    return jsonify(message="Student added", data=s), 201

@app.get("/students")
def get_all():
    return listing(list(students.values()))

@app.get("/students/<int:sid>")
def get_one(sid):
    return jsonify(find(sid))

@app.put("/students/<int:sid>")
def update(sid):
    find(sid)
    students[sid] = {"id": sid, **read_student()}
    return jsonify(message="Student updated", data=students[sid])

@app.delete("/students/<int:sid>")
def delete(sid):
    find(sid)
    del students[sid]
    for key in [k for k in attendance if k[0] == sid]:
        del attendance[key]
    return jsonify(message="Student deleted")

@app.get("/students/department/<name>")
def by_department(name):
    return listing([s for s in students.values() if s["department"].lower() == name.lower()])

@app.post("/attendance/<int:sid>")
def mark(sid):
    find(sid)
    status = (request.get_json(silent=True) or {}).get("status", "Present")
    if status not in ("Present", "Absent"):
        abort(422, "Status must be Present or Absent")
    key = (sid, date.today().isoformat())
    record_id = attendance[key]["id"] if key in attendance else next(next_record)
    attendance[key] = {"id": record_id, "student_id": sid, "date": key[1], "status": status}
    return jsonify(message=f"Marked {status}")

@app.get("/attendance")
def records():
    return listing(list(attendance.values()))

@app.get("/top-students")
def toppers():
    low = request.args.get("min_marks", 75, type=float)
    return listing([s for s in students.values() if s["marks"] >= low])

@app.get("/search-student/<term>")
def search(term):
    return listing([s for s in students.values() if term.lower() in s["name"].lower()])

if __name__ == "__main__":
    app.run(port=8000, debug=True)