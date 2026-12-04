from typing import Literal, Optional
from pydantic import BaseModel, Field


class ResourceModel(BaseModel):
    type: str = Field(..., description="Loại resource: 'syllabus' hoặc 'course'")
    id: str = Field(..., description="ID resource: ví dụ 'DC-CNTT-001', 'LMS-ATTT01'")


class DecisionRequest(BaseModel):
    subject: str = Field(..., description="Username chủ thể (dùng cho runner/benchmark)")
    action: str = Field(..., description="Hành động: 'view' hoặc 'edit'")
    resource: ResourceModel
    engine: Literal["opa", "cedar", "keycloak"] = Field(..., description="Engine xử lý phân quyền")


class AuthenticatedDecisionRequest(BaseModel):
    action: str = Field(..., description="Hành động: 'view' hoặc 'edit'")
    resource: ResourceModel
    engine: Optional[Literal["opa", "cedar", "keycloak"]] = Field(
        default=None, description="Engine xử lý phân quyền (mặc định dùng AUTH_ENGINE)"
    )


class DecisionResponse(BaseModel):
    decision: Literal["allow", "deny"]
    reason: str
    engine: str
    latency_ms: float
    end_to_end_ms: Optional[float] = None


class ContentUpdateRequest(BaseModel):
    ten: Optional[str] = Field(default=None, max_length=255)
    noi_dung: str = Field(..., description="Nội dung mới")


class EnrollmentUpdateRequest(BaseModel):
    course_id: str
    username: str
    status: Literal["active", "cancelled"]
