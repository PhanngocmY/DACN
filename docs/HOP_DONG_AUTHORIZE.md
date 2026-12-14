# Hợp đồng chung `POST /api/authorize`

Tài liệu này mô tả giao diện chuẩn giữa **PEP** (React FE, Moodle `auth_k6`, hoặc dịch vụ khác) và **Decision API** của DACN (`api/main.py`).

## 1. Endpoint chính: `POST /api/authorize`

- **Xác thực:** Bắt buộc header `Authorization: Bearer <access_token>` (Keycloak JWT).
- **Cách lấy `subject`:** API trích xuất `subject` từ JWT đã xác thực (`api/auth.py`), **không tin `subject` trong body** ở chế độ thường.
- **Engine thực thi:** Mặc định lấy từ biến môi trường `AUTH_ENGINE` (`opa` | `cedar` | `keycloak`). Khi `LAB_MODE=true`, client có thể ghi đè qua header `X-Auth-Engine`. Chỉ chạy **một** engine cho mỗi request.

### Request Body
```json
{
  "action": "view",
  "resource": {
    "type": "course",
    "id": "LMS-ATTT01"
  }
}
```
- `action`: `"view"` hoặc `"edit"`.
- `resource.type`: `"course"` hoặc `"syllabus"`.
- `resource.id`: Mã tài nguyên. Với Moodle, **quy ước `course.shortname` == `resource.id`** (ví dụ `LMS-ATTT01`).

### Response

- **HTTP `200 OK`** (`allow` hoặc `deny` từ engine):
```json
{
  "decision": "allow",
  "reason": "Hợp lệ / Cho phép truy cập",
  "engine": "cedar",
  "latency_ms": 1.25,
  "end_to_end_ms": 4.12
}
```
*(Lưu ý: Khi PEP nội bộ như `enforce_resource_access` từ chối, router nghiệp vụ trả HTTP `403 Forbidden`; còn `POST /api/authorize` trả `200` kèm `"decision": "deny"`, client PEP tự chặn bằng `403`.)*

- **HTTP `401 Unauthorized`**: Thiếu token, token sai định dạng hoặc hết hạn/không hợp lệ.
- **HTTP `403 Forbidden`**: Không đủ quyền truy cập tài nguyên.
- **HTTP `503 Service Unavailable`** (Engine lỗi: timeout, mất kết nối, HTTP 5xx, không làm mới được token):
```json
{
  "decision": "error",
  "allow": false,
  "reason_code": "ENGINE_UNAVAILABLE",
  "engine": "cedar",
  "detail": "ConnectError"
}
```
Client PEP **bắt buộc fail-closed** (chặn truy cập) khi nhận `403`, `503` hoặc lỗi kết nối.

## 2. Endpoint tách riêng cho kiểm chứng: `POST /api/compare` (tùy chọn)

- Dùng để đối chiếu 3 engine (`keycloak`, `opa`, `cedar`) chạy **tuần tự** cho kiểm chứng `FR-06`, **tách khỏi luồng chính** của Moodle/FE.
- Moodle PEP (`auth_k6`) **không** gọi endpoint này.
