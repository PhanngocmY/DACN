# Tài Liệu Thiết Kế Hệ Thống & Hợp Đồng Giao Tiếp Dùng Chung
**Mã tài liệu:** `docs/thiet_ke.md`  
**Đề tài:** Phân quyền chi tiết cho LMS và CTĐT: Keycloak, OPA và Cedar

---

## 1. Giao Diện API Quyết Định

### 1.1 Endpoint nội bộ phục vụ bộ chạy ca & benchmark (`IF-01`)
* **URI:** `POST /authorize`
* **Mục đích:** Dùng cho bộ chạy ca (`runner/run_cases.py`) và đo độ trễ (`runner/benchmark.py`) so khớp công bằng 3 engine qua một đường dẫn duy nhất (`decision_core.decide`).
* **Request Body (`DecisionRequest`):**
```json
{
  "subject": "sv_01",
  "action": "view",
  "resource": {
    "type": "course",
    "id": "LMS-ATTT01"
  },
  "engine": "opa"
}
```

### 1.2 Endpoint chuẩn hóa cho LMS Moodle & tích hợp ngoài (`POST /api/authorize`)
* **URI:** `POST /api/authorize`
* **Header bắt buộc:** `Authorization: Bearer <JWT>` (Access Token do Keycloak realm `k6-lab` cấp)
* **Request Body (`AuthenticatedDecisionRequest` — không nhận `subject` từ body; `subject` trích từ `preferred_username` trong JWT đã kiểm chữ ký; trường `engine` là tùy chọn):**
```json
{
  "action": "view",
  "resource": {
    "type": "course",
    "id": "LMS-ATTT01"
  }
}
```
* **Response Body (`DecisionResponse`, HTTP `200`):**
```json
{
  "decision": "allow",
  "reason": "Hợp lệ / Cho phép truy cập",
  "engine": "opa",
  "latency_ms": 1.25,
  "end_to_end_ms": 3.42
}
```
*(Khi engine trả `deny`, `POST /api/authorize` vẫn trả HTTP `200` với `"decision": "deny"` để client PEP tự thực thi chặn `403`; khi engine gặp sự cố, API trả HTTP `503` với `"reason_code": "ENGINE_UNAVAILABLE"`.)*

---

## 2. Bảng Dịch Yêu Cầu HTTP & Mã Phản Hồi Ứng Dụng CTĐT

### 2.1 Dịch HTTP method + path thành `(action, resource)`
| Yêu cầu HTTP | `action` | `resource.type` | `resource.id` | Ghi chú |
|---|---|---|---|---|
| `GET /api/syllabi/{id}` | `view` | `syllabus` | `{id}` | Xem chi tiết đề cương |
| `PUT /api/syllabi/{id}` | `edit` | `syllabus` | `{id}` | Cập nhật đề cương |
| `GET /api/courses/{id}` | `view` | `course` | `{id}` | Xem chi tiết môn học |
| `PUT /api/courses/{id}` | `edit` | `course` | `{id}` | Cập nhật nội dung môn học |
| `GET /api/syllabi` | `view`, `edit` | `syllabus` | từng `id` | Lọc danh sách, ghi log `purpose="list_filter"` |
| `GET /api/courses` | `view`, `edit` | `course` | từng `id` | Lọc danh sách, ghi log `purpose="list_filter"` |

### 2.2 Quy tắc chọn Engine ở chế độ Lab (`resolve_engine`)
* Mặc định khởi tạo từ biến môi trường `AUTH_ENGINE` (`opa`), có thể đổi ở runtime qua `POST /api/lab/engine` (chỉ `giang_vien` hoặc `X-Lab-Admin-Key`).
* Khi `LAB_MODE=true`, client có thể gửi header `X-Auth-Engine` (chỉ chấp nhận `opa`, `cedar`, `keycloak`; giá trị khác bị từ chối với `400`). Riêng `POST /api/authorize` ưu tiên `body.engine` nếu được truyền.

### 2.3 Mã phản hồi HTTP chuẩn
| Tình huống | Mã HTTP | Phản hồi |
|---|---|---|
| Tham số `engine` / `X-Auth-Engine` không hợp lệ | `400` | `{"detail": "..."}` |
| Không có token, token sai chữ ký, sai `iss`, hoặc hết hạn | `401` | `{"detail": "..."}` |
| Đã xác thực nhưng tài nguyên không tồn tại trong DB (endpoint CTĐT) | `404` | `{"detail": "Tài nguyên ... không tồn tại."}` |
| PEP nội bộ nhận `deny` (endpoint `/api/syllabi/{id}`, `/api/courses/{id}`) | `403` | `{"decision": "deny", "reason": "<NFR-04>", "detail": "...", "engine": "...", ...}` |
| Engine timeout, lỗi mạng hoặc HTTP `>= 500` | `503` | `{"decision": "error", "allow": false, "reason_code": "ENGINE_UNAVAILABLE", ...}` |
| Engine trả `allow` và thực thi thành công | `200` | Dữ liệu nghiệp vụ |

---

## 3. Quy Ước Ánh Xạ Dữ Kiện Giữa 3 Engine (Nguồn duy nhất là PostgreSQL)

| Thành phần | OPA (Hướng A: `input.facts`) | Cedar (`cedar-service` Rust + Dynamic Entities) | Keycloak (AuthZ UMA Ticket) |
|---|---|---|---|
| **Chủ thể** | `input.subject` + `input.facts.user` (`role`, `khoa`, `khoa_phu`) | `User::"<subject>"` với attrs `role`, `khoa` | Bearer JWT của chính người dùng |
| **Hành động** | `input.action` (`view` / `edit`) | `Action::"<action>"` | Scope (`view` / `edit`) |
| **Tài nguyên** | `input.resource` + `input.facts.resource` (`khoa`, `instructors`, `enrolled`) | `Syllabus::"<id>"` / `Course::"<id>"` sinh động từ DB gửi tới `POST /v1/authorize` (fallback `cedarpy` nếu `CEDAR_BACKEND=embedded`) | Resource name (`DC-CNTT-001`, `LMS-ATTT01`...) |
| **Đồng bộ dữ liệu** | Tự động theo từng request qua `facts` | Tự động theo từng request qua `entities` JSON | Qua `scripts/sync_keycloak.py` (Admin API) |

---

## 4. Quy Ước Lý Do Quyết Định & Bảo Mật Dữ Liệu (`NFR-04`)

Thông báo từ chối phải **chung chung, khách quan**, tuyệt đối **không** liệt kê danh sách sinh viên/giảng viên khác hay dữ liệu cá nhân (PII):
* **Allow:** `"Hợp lệ / Cho phép truy cập"`
* **Deny (`api/reason_helper.py`):**
  * Chủ thể không tồn tại: `"Chủ thể không tồn tại trong hệ thống"`
  * Sinh viên thao tác đề cương: `"Chỉ giảng viên mới có quyền thao tác trên đề cương"`
  * Giảng viên khác Khoa (hoặc Khoa phụ khi CT06 = `deny`): `"Khác Khoa quản lý"` (hoặc `"Chỉ khoa chính mới có quyền chỉnh sửa đề cương"`)
  * Sinh viên xem môn chưa ghi danh: `"Chưa ghi danh vào khóa học"`
  * Sinh viên đã hủy ghi danh: `"Đã hủy ghi danh khóa học"`
  * Sửa/xem khóa học không phụ trách: `"Không thuộc danh sách giảng viên phụ trách khóa học"`

> **Lưu ý hạn chế (ghi nhận trong báo cáo):** Do `cedar-service` và Keycloak UMA `response_mode=decision` chỉ trả quyết định `allow`/`deny` (không trả thông điệp lý do tiếng Việt theo chuẩn NFR-04), BE sử dụng `ReasonHelper` đọc dữ kiện từ PostgreSQL để sinh lý do nhất quán.

---

## 5. Nhật Ký Kiểm Toán (`DR-04`, `FR-07`) & Ba Mốc Đo Độ Trễ

### 5.1 Cấu trúc bản ghi `decision_log` (PostgreSQL + `logs/audit.jsonl`)
Đủ 8 trường chuẩn SRS (`ts`, `subject`, `action`, `resource_type`/`resource_id`, `decision`, `reason`, `engine`, `latency_ms`) kèm các trường mở rộng phục vụ đánh giá (`decision` nhận `'allow'`, `'deny'`, `'error'` theo `db/schema.sql` và migration `001_decision_log_allow_error.sql`):
* `latency_ms` **(Mốc A):** Thời gian từ lúc gửi yêu cầu tới engine đến khi engine trả `allow`/`deny` (Keycloak không tính bước cấp token). **Đây là mốc dùng để so sánh p95 chính giữa 3 engine.**
* `end_to_end_ms` **(Mốc B):** Thời gian bên trong `decision_core.decide(...)` (chuẩn bị facts/entities + gọi engine).
* `request_total_ms` **(Mốc C):** Tổng thời gian xử lý toàn bộ HTTP request ở BE. Chỉ dùng tham khảo.
* `source`: `"app"` (từ ứng dụng CTĐT / Moodle `auth_k6`) hoặc `"runner"` (từ `/authorize`).
* `purpose`: `"app"` (mặc định), `"runner"`, `"list_filter"` hoặc `"shadow"`. Các bản ghi `"list_filter"` và `"shadow"` chỉ lưu PostgreSQL, **không** ghi vào `logs/audit.jsonl` (cấu hình qua `AUDIT_JSONL_PATH`) để không làm nhiễu bằng chứng `FR-07`.

---

## 6. Tích Hợp Moodle LMS Lab (`moodle/` + `auth_k6`)

Stack Moodle 4.5.8 đã được tích hợp trực tiếp trong repository tại `moodle/` và khởi chạy cùng mạng `dacn_default` qua `bash scripts/moodle.sh up` (`moodle/docker-compose.yml` + `moodle/docker-compose.dacn.yml`):
1. **Dùng chung Keycloak Lab (`k6-lab`):**
   - Sử dụng OIDC client `k6-moodle` (`Authorization Code + PKCE S256`, `response_mode=form_post`) trong `policies/keycloak/realm-k6-lab.json`.
   - Plugin `moodle/auth_k6/` (`auth.php`, `login.php`, `callback.php`) tự chuyển hướng `/login/index.php` sang Keycloak và lưu `access_token` vào `$SESSION->k6access`. Healthcheck nội bộ dùng `/login/index.php?loginredirect=0` để kiểm tra form đăng nhập Moodle gốc (`HTTP 200`).
2. **Định danh & Thuộc tính đồng nhất:**
   - Mã môn học `course.shortname` trong Moodle (`LMS-ATTT01`, `LMS-GT01`) trùng khớp với `resource.id` trong `data/data.json` và PostgreSQL (`moodle/tests/test_lab.py` kiểm chứng đối khớp tự động).
3. **PEP tại Moodle (`moodle/auth_k6/classes/course_access.php`):**
   - Hook `\core\hook\after_config` (`db/hooks.php`) và `auth_k6_after_require_login` (`lib.php`) chặn `/course/view.php`, `/course/edit.php`, `/course/modedit.php`, gửi `POST http://api:8000/api/authorize` kèm `Authorization: Bearer <JWT>`.
   - Áp dụng **fail-closed**: `401` khi thiếu/hết hạn token, `403` khi `decision != "allow"`, `503` khi API/engine lỗi hoặc không kết nối được.
4. **Cổng mặc định:**
   - Gateway Moodle tích hợp lắng nghe cổng **`8082`** (`http://localhost:8082`), tách biệt với Keycloak (`8080`), API (`8000`), FE (`5173`), OPA (`8181`) và `cedar-service` (`8182`).
