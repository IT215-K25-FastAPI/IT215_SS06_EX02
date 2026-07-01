from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field, field_validator
from typing import Optional

app = FastAPI(title="Student Management API")

students = [
    {
        "id": 1,
        "code": "SV001",
        "name": "Nguyen Van A",
        "email": "a@gmail.com",
        "age": 20,
    },
    {"id": 2, "code": "SV002", "name": "Tran Thi B", "email": "b@gmail.com", "age": 22},
    {"id": 3, "code": "SV003", "name": "Le Van C", "email": "c@gmail.com", "age": 18},
]

next_id = 4


class StudentBase(BaseModel):
    code: str = Field(..., min_length=1, description="Mã học viên, không được trùng")
    name: str = Field(..., min_length=1, description="Họ tên, không được rỗng")
    email: str = Field(..., min_length=1, description="Email, không được rỗng")
    age: int = Field(..., description="Tuổi, phải > 0")

    @field_validator("name")
    @classmethod
    def name_khong_rong(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("name không được rỗng")
        return v

    @field_validator("email")
    @classmethod
    def email_khong_rong(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("email không được rỗng")
        if "@" not in v:
            raise ValueError("email không hợp lệ")
        return v

    @field_validator("age")
    @classmethod
    def age_phai_duong(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("age phải lớn hơn 0")
        return v


class StudentCreate(StudentBase):
    pass


class StudentUpdate(StudentBase):
    pass


class StudentOut(StudentBase):
    id: int


def find_student_or_404(student_id: int) -> dict:
    for student in students:
        if student["id"] == student_id:
            return student
    raise HTTPException(status_code=404, detail="Student not found")


def is_code_trung(code: str, exclude_id: Optional[int] = None) -> bool:
    for student in students:
        if student["code"].lower() == code.lower() and student["id"] != exclude_id:
            return True
    return False


@app.post("/students", response_model=StudentOut, status_code=status.HTTP_201_CREATED)
def create_student(student: StudentCreate):
    global next_id

    if is_code_trung(student.code):
        raise HTTPException(status_code=400, detail=f"code '{student.code}' đã tồn tại")

    new_student = {"id": next_id, **student.model_dump()}
    students.append(new_student)
    next_id += 1
    return new_student


@app.get("/students", response_model=list[StudentOut])
def get_students(
    keyword: Optional[str] = Query(None, description="Tìm theo name, code hoặc email"),
    min_age: Optional[int] = Query(None, ge=0, description="Tuổi từ mức này trở lên"),
    max_age: Optional[int] = Query(
        None, ge=0, description="Tuổi nhỏ hơn hoặc bằng mức này"
    ),
):
    result = students

    if keyword:
        kw = keyword.lower()
        result = [
            s
            for s in result
            if kw in s["name"].lower()
            or kw in s["code"].lower()
            or kw in s["email"].lower()
        ]

    if min_age is not None:
        result = [s for s in result if s["age"] >= min_age]

    if max_age is not None:
        result = [s for s in result if s["age"] <= max_age]

    return result


@app.get("/students/{student_id}", response_model=StudentOut)
def get_student(student_id: int):
    return find_student_or_404(student_id)


@app.put("/students/{student_id}", response_model=StudentOut)
def update_student(student_id: int, student: StudentUpdate):
    existing = find_student_or_404(student_id)

    if is_code_trung(student.code, exclude_id=student_id):
        raise HTTPException(status_code=400, detail=f"code '{student.code}' đã tồn tại")

    existing.update(student.model_dump())
    return existing


@app.delete("/students/{student_id}", status_code=status.HTTP_200_OK)
def delete_student(student_id: int):
    student = find_student_or_404(student_id)
    students.remove(student)
    return {"message": f"Đã xóa học viên id={student_id}"}
