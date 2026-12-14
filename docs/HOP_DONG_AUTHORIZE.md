# Hợp đồng chung `POST /api/authorize`

Tài liệu này mô tả giao diện chuẩn giữa **PEP** (Moodle `auth_k6`, React FE, hoặc dịch vụ tích hợp khác) và **Decision API** của DACN ([`api/main.py`](../api/main.py)).

## 1. Endpoint chính: `POST /api/authorize`

- **Xác thực:** Bắt buộc header `Authorization: Bearer <access_token>` (Keycloak JWT).
- **Cách lấy `subject`:** API trích xuất `subject` từ claim `preferred_username` trong JWT đã xác thực chữ ký ([`api/auth.py`](../api/auth.py)), **không nhận `subject` từ body**.
- **Chọn engine thực thi (chỉ chạy đúng 1 engine / request):** Theo thứ tự ưu tiên:
  1. Trường `engine` tùy chọn trong JSON body (`"opa"` | `"cedar"` | `"keycloak"`).
  2. Header `X-Auth-Engine` (chỉ có hiệu lực khi `LAB_MODE=true`).
  3. Engine đang chọn ở runtime qua `POST /api/lab/engine` (hoặc mặc định `AUTH_ENGINE` trong `.env`, mặc định `opa`).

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
- `engine` *(tùy chọn)*: `"opa"` | `"cedar"` | `"keycloak"`.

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
*(Lưu ý: `POST /api/authorize` trả HTTP `200` kèm `"decision": "deny"` và `"reason"` chuẩn NFR-04; client PEP như Moodle `auth_k6` phải tự chặn truy cập với HTTP `403`. Các endpoint nghiệp vụ CTĐT như `/api/syllabi/{id}`, `/api/courses/{id}` dùng PEP nội bộ `enforce_resource_access` nên trả trực tiếp HTTP `403 Forbidden` khi `deny`.)*

- **HTTP `400 Bad Request`**: Giá trị `engine` hoặc header `X-Auth-Engine` không hợp lệ.
- **HTTP `401 Unauthorized`**: Thiếu token, token sai định dạng/chữ ký/issuer hoặc hết hạn.
- **HTTP `503 Service Unavailable`** (Engine lỗi: timeout, mất kết nối, HTTP `>= 500`, không gọi được `cedar-service`/`opa`/`keycloak`):
```json
{
  "decision": "error",
  "allow": false,
  "reason_code": "ENGINE_UNAVAILABLE",
  "engine": "cedar",
  "detail": "ConnectError"
}
```
Client PEP **bắt buộc fail-closed** (chặn truy cập) khi nhận `"decision": "deny"`, HTTP `401`, `403`, `503` hoặc lỗi kết nối.

## 2. Cơ chế đối chiếu 3 engine (`FR-06`)

- API **không** mở endpoint `/api/compare`.
- Để kiểm chứng chéo 3 engine (`opa`, `cedar`, `keycloak`):
  - Dùng [`runner/run_cases.py`](../runner/run_cases.py) gọi lần lượt `POST /authorize` cho từng engine theo `data/cases.yaml`.
  - Dùng [`runner/run_e2e.py`](../runner/run_e2e.py) gọi endpoint ứng dụng với header `X-Auth-Engine`.
  - Hoặc bật biến môi trường `SHADOW_ENGINES` (mặc định rỗng): `DecisionCore` sẽ chạy thêm các engine còn lại ở chế độ `purpose="shadow"` chỉ để ghi `decision_log`, không làm thay đổi quyết định trả về cho client.
