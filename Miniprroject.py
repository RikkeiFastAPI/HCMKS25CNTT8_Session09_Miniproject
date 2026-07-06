from datetime import datetime, timezone
from typing import Any, List
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field

app = FastAPI()

tasks_db = [
    {
        "id": 1, 
        "title": "Thiet ke database Shop AI", 
        "description": "Xay dung bang va toi uu index", 
        "assignee": "QuyDev", 
        "priority": 1, 
        "status": "todo",
        "created_at": "2026-07-01T09:00:00Z"
    },
    {
        "id": 2, 
        "title": "Code bo API Authen", 
        "description": "Trien khai filter verify JWT token", 
        "assignee": "FixerQ", 
        "priority": 2, 
        "status": "done",
        "created_at": "2026-07-01T10:00:00Z"
    }
]

class TaskCreateSchema(BaseModel):
    title: str = Field(min_length=3, max_length=100)
    description: str = Field(min_length=1)
    assignee: str = Field(min_length=1)
    priority: int = Field(ge=1, le=5)

class TaskStatusUpdateSchema(BaseModel):
    status: str = Field(min_length=1)

class UnifiedResponseModel(BaseModel):
    statusCode: int
    message: str
    data: Any = None
    error: str | None = None
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    path: str

class AppCustomException(Exception):
    def __init__(self, status_code: int, message: str, error_code: str):
        self.status_code = status_code
        self.message = message
        self.error_code = error_code

@app.exception_handler(AppCustomException)
def app_custom_exception_handler(request: Request, exc: AppCustomException):
    return UnifiedResponseModel(
        statusCode=exc.status_code,
        message=exc.message,
        error=exc.error_code,
        path=request.url.path
    )

@app.exception_handler(RequestValidationError)
def validation_exception_handler(request: Request, exc: RequestValidationError):
    return UnifiedResponseModel(
        statusCode=status.HTTP_422_UNPROCESSABLE_ENTITY,
        message="Lỗi: Dữ liệu đầu vào không hợp lệ hoặc sai định dạng quy định!",
        error="ERR-VAL-422: Validation error at Request Body fields constraint layout.",
        path=request.url.path
    )

@app.exception_handler(Exception)
def global_exception_handler(request: Request, exc: Exception):
    return UnifiedResponseModel(
        statusCode=status.HTTP_500_INTERNAL_SERVER_ERROR,
        message="Lỗi hệ thống nghiêm trọng, vui lòng liên hệ quản trị viên!",
        error="ERR-SYS-500: Internal server error occurred.",
        path=request.url.path
    )

def calculate_team_metrics() -> tuple[int, int, float]:
    total_tasks = len(tasks_db)
    if total_tasks == 0:
        return 0, 0, 0.0
    completed_tasks = sum(1 for t in tasks_db if t["status"] == "done")
    completion_rate = round((completed_tasks / total_tasks) * 100, 2)
    return total_tasks, completed_tasks, completion_rate

@app.get("/tasks", response_model=UnifiedResponseModel)
def get_all_tasks(request: Request, status: str | None = None):
    if status:
        filtered_tasks = [t for t in tasks_db if t["status"] == status]
        return UnifiedResponseModel(
            statusCode=200,
            message="Lấy danh sách công việc thành công!",
            data=filtered_tasks,
            path=request.url.path
        )
    return UnifiedResponseModel(
        statusCode=200,
        message="Lấy danh sách công việc thành công!",
        data=tasks_db,
        path=request.url.path
    )

@app.post("/tasks", response_model=UnifiedResponseModel, status_code=status.HTTP_201_CREATED)
def create_task(request: Request, task_in: TaskCreateSchema):
    cleaned_title = task_in.title.strip()
    for task in tasks_db:
        if task["title"].strip().lower() == cleaned_title.lower():
            raise AppCustomException(
                status_code=status.HTTP_400_BAD_REQUEST,
                message="Lỗi: Tiêu đề công việc này đã tồn tại trong nhóm!",
                error_code="ERR-TASK-01: Task conflict: Title field duplicates an existing record."
            )
    
    max_id = max([t["id"] for t in tasks_db]) if tasks_db else 0
    new_task = {
        "id": max_id + 1,
        "title": cleaned_title,
        "description": task_in.description,
        "assignee": task_in.assignee.strip(),
        "priority": task_in.priority,
        "status": "todo",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    }
    tasks_db.append(new_task)
    return UnifiedResponseModel(
        statusCode=201,
        message="Khởi tạo công việc mới thành công!",
        data=new_task,
        path=request.url.path
    )

@app.put("/tasks/{task_id}", response_model=UnifiedResponseModel)
def update_task_status(request: Request, task_id: int, status_in: TaskStatusUpdateSchema):
    target_task = None
    for task in tasks_db:
        if task["id"] == task_id:
            target_task = task
            break
            
    if not target_task:
        raise AppCustomException(
            status_code=status.HTTP_404_NOT_FOUND,
            message="Lỗi: Không tìm thấy mã công việc yêu cầu!",
            error_code="ERR-TASK-03: Task not found with the provided ID."
        )
        
    if target_task["status"] == "done":
        raise AppCustomException(
            status_code=status.HTTP_400_BAD_REQUEST,
            message="Lỗi: Công việc đã hoàn thành, không được phép cập nhật lùi trạng thái!",
            error_code="ERR-TASK-04: Cannot update status because the task is already marked as done."
        )
        
    target_task["status"] = status_in.status.strip()
    return UnifiedResponseModel(
        statusCode=200,
        message="Cập nhật tiến độ công việc thành công!",
        data=target_task,
        path=request.url.path
    )

@app.get("/tasks/analytics/dashboard", response_model=UnifiedResponseModel)
def get_dashboard_analytics(request: Request):
    total, completed, rate = calculate_team_metrics()
    analytics_data = {
        "total_tasks": total,
        "completed_tasks": completed,
        "completion_rate_percentage": rate
    }
    return UnifiedResponseModel(
        statusCode=200,
        message="Lấy số liệu thống kê hiệu suất nhóm thành công!",
        data=analytics_data,
        path=request.url.path
    )