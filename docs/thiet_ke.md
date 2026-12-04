# Tài Liệu Thiết Kế Hệ Thống & Hợp Đồng Giao Tiếp Dùng Chung
**Mã tài liệu:** `docs/thiet_ke.md`  
**Đề tài:** Phân quyền chi tiết cho LMS và CTĐT: Keycloak, OPA và Cedar

---

## 1. Giao Diện API Quyết Định

### 1.1 Endpoint nội bộ phục vụ bộ chạy ca & benchmark (`IF-01`)
* **URI:** `POST /authorize`
* **Mục đích:** Dùng cho bộ chạy ca (`run_cases.py`) và đo độ trễ (`benchmark.py`) so khớp công bằng 3 engine qua một đường dẫn duy nhất (`decision_core.decide`).
* **Request Body:**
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

### 1.2 Endpoint chuẩn hóa cho LMS (Moodle) & tích hợp ngoài (`POST /api/authorize`)
* **URI:** `POST /api/authorize`
* **Header bắt buộc:** `Authorization: Bearer <JWT>` (Access Token do Keycloak realm `k6-lab` cấp)
* **Request Body (không nhận `subject` từ body — `subject` trích từ `preferred_username` trong JWT đã kiểm chữ ký):**
```json
{
  "action": "view",
  "resource": {
    "type": "course",
    "id": "LMS-ATTT01"
  },
  "engine": "opa"
}
```
* **Response Body chung (cho cả `/authorize` và `/api/authorize`):**
```json
{
  "decision": "allow",
  "reason": "Hợp lệ / Cho phép truy cập",
  "engine": "opa",
  "latency_ms": 1.25,
  "end_to_end_ms": 3.42
}
```

---

## 2. Bảng Dịch Yêu Cầu HTTP & Mã Phản Hồi Ứng Dụng CTĐT

### 2.1 Dịch HTTP method + path thành `(action, resource)`
| Yêu cầu HTTP | `action` | `resource.type` | `resource.id` | Ghi chú |
|---|---|---|---|---|
| `GET /api/syllabi/{id}` | `view` | `syllabus` | `{id}` | Xem chi tiết đề cương |
| `PUT /api/syllabi/{id}` | `edit` | `syllabus` | `{id}` | Cập nhật đề cương |
| `GET /api/courses/{id}` | `view` | `course` | `{id}` | Xem chi tiết môn học |
| `PUT /api/courses/{id}` | `edit` | `course` | `{id}` | Cập nhật nội dung môn học |
| `GET /api/syllabi` | `view` (từng mục) | `syllabus` | từng `id` | Lọc danh sách, ghi log `purpose="list_filter"` |
| `GET /api/courses` | `view` (từng mục) | `course` | từng `id` | Lọc danh sách, ghi log `purpose="list_filter"` |

### 2.2 Quy tắc chọn Engine ở chế độ Lab
* Mặc định hệ thống dùng biến môi trường `AUTH_ENGINE` (`opa`).
* Khi `LAB_MODE=true`, FE hoặc client lab có thể gửi header `X-Auth-Engine` (chỉ chấp nhận `opa`, `cedar`, `keycloak`; giá trị khác bị từ chối với `400`).

### 2.3 Mã phản hồi HTTP chuẩn
| Tình huống | Mã HTTP | Phản hồi |
|---|---|---|
| Không có token, token sai chữ ký, sai `iss`, hoặc hết hạn | `401` | `{"detail": "..."}` |
| Đã xác thực nhưng tài nguyên không tồn tại trong DB | `404` | `{"detail": "Tài nguyên không tồn tại"}` |
| Engine trả `deny` | `403` | `{"reason": "<lý do NFR-04>", "engine": "...", "decision": "deny"}` |
| Engine trả `allow` và thực thi thành công | `200` | Dữ liệu nghiệp vụ |

---

## 3. Quy Ước Ánh Xạ Dữ Kiện Giữa 3 Engine (Nguồn duy nhất là PostgreSQL)

| Thành phần | OPA (Hướng A: `input.facts`) | Cedar (Dynamic Entities từ DB) | Keycloak (AuthZ UMA Ticket) |
|---|---|---|---|
| **Chủ thể** | `input.subject` + `input.facts.user` (`role`, `khoa`, `khoa_phu`) | `User::"<subject>"` với attrs `role`, `khoa` | Bearer JWT của chính người dùng |
| **Hành động** | `input.action` (`view` / `edit`) | `Action::"<action>"` | Scope (`view` / `edit`) |
| **Tài nguyên** | `input.resource` + `input.facts.resource` (`khoa`, `instructors`, `enrolled`) | `Syllabus::"<id>"` / `Course::"<id>"` sinh động từ DB | Resource name (`DC-CNTT-001`, `LMS-ATTT01`...) |
| **Đồng bộ dữ liệu** | Tự động theo từng request qua `facts` | Tự động theo từng request qua `entities` | Qua `scripts/sync_keycloak.py` (Admin API) |

---

## 4. Quy Ước Lý Do Quyết Định & Bảo Mật Dữ Liệu (`NFR-04`)

Thông báo từ chối phải **chung chung, khách quan**, tuyệt đối **không** liệt kê danh sách sinh viên/giảng viên khác hay dữ liệu cá nhân (PII):
* **Allow:** `"Hợp lệ / Cho phép truy cập"`
* **Deny:**
  * Chủ thể không tồn tại: `"Chủ thể không tồn tại trong hệ thống"`
  * Sinh viên truy cập đề cương: `"Chỉ giảng viên mới có quyền thao tác trên đề cương"`
  * Giảng viên khác Khoa (hoặc Khoa phụ khi CT06 = `deny`): `"Khác Khoa quản lý"` (hoặc `"Chỉ khoa chính mới có quyền chỉnh sửa đề cương"`)
  * Sinh viên xem môn chưa ghi danh: `"Chưa ghi danh vào khóa học"`
  * Sinh viên đã hủy ghi danh: `"Đã hủy ghi danh khóa học"`
  * Sửa môn không phụ trách: `"Không thuộc danh sách giảng viên phụ trách khóa học"`

> **Lưu ý hạn chế (ghi nhận trong báo cáo):** Do Cedar và Keycloak UMA `response_mode=decision` chỉ trả về `allow`/`deny` mà không trả lý do chi tiết, BE sử dụng `ReasonHelper` đọc dữ kiện từ PostgreSQL để sinh lý do nhất quán theo chuẩn NFR-04.

---

## 5. Nhật Ký Kiểm Toán (`DR-04`, `FR-07`) & Ba Mốc Đo Độ Trễ

### 5.1 Cấu trúc bản ghi `decision_log` (PostgreSQL + `evidence/audit.jsonl`)
Đủ 8 trường chuẩn SRS (`ts`, `subject`, `action`, `resource_type`/`resource_id`, `decision`, `reason`, `engine`, `latency_ms`) kèm các trường mở rộng phục vụ đánh giá:
* `latency_ms` **(Mốc A):** Thời gian từ lúc gửi yêu cầu tới engine đến khi engine trả `allow`/`deny` (Keycloak không tính bước cấp token). **Đây là mốc dùng để so sánh p95 chính giữa 3 engine.**
* `end_to_end_ms` **(Mốc B):** Thời gian bên trong `decision_core.decide(...)` (chuẩn bị facts/entities + gọi engine).
* `request_total_ms` **(Mốc C):** Tổng thời gian xử lý toàn bộ HTTP request ở BE (kiểm JWT + đọc DB + PEP + nghiệp vụ + ghi log). Chỉ dùng tham khảo, không dùng để so sánh engine.
* `source`: `"app"` (từ endpoint ứng dụng / LMS) hoặc `"runner"` (từ `/authorize`).
* `purpose`: `"app"` (mặc định) hoặc `"list_filter"` (khi lọc danh sách `GET /api/syllabi`, `GET /api/courses` để không trộn vào bằng chứng FR-07).

---

## 6. Hợp Đồng Chuẩn Bị Tích Hợp LMS Moodle (`http://192.168.31.233:8080/`)

Phạm vi đợt này chỉ dựng hệ thống mẫu CTĐT hoàn chỉnh; LMS Moodle do thành viên nhóm xây riêng sẽ tích hợp ở bước tiếp theo theo hợp đồng:
1. **Dùng chung Keycloak Lab (`k6-lab`):**
   - Triển khai realm có client OIDC dành riêng cho Moodle (ví dụ client `lms`, `standardFlowEnabled=true`, cấu hình `redirectUris`/`webOrigins` cho `http://192.168.31.233:8080/*` khi nối mạng thật; **không** dùng tài khoản Moodle thật hay Keycloak Trường).
2. **Định danh & Thuộc tính đồng nhất:**
   - Vai trò: `giang_vien`, `sinh_vien` (trong `realm_access.roles`).
   - Mã Khoa: `CNTT`, `TOAN`.
   - Mã môn học dùng chung: `LMS-xxxx` (ví dụ `LMS-ATTT01`, `LMS-GT01`).
3. **Gọi quyết định quyền:**
   - Moodle (hoặc plugin/proxy bên Moodle) gửi `POST /api/authorize` kèm `Authorization: Bearer <JWT>` và `{ "action": "view" | "edit", "resource": {"type": "course", "id": "LMS-ATTT01"}, "engine": "opa" | "cedar" | "keycloak" }`.
4. **Tránh trùng cổng:**
   - Toàn bộ cổng trong `docker-compose.yml` cấu hình qua biến môi trường (`.env`: `KEYCLOAK_PORT`, `API_PORT`, `FE_PORT`, `OPA_PORT`, `POSTGRES_PORT`) để tránh xung đột với cổng `8080` của LMS nếu chạy cùng máy.
