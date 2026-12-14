# Kiến Trúc Zero-Trust Authorization (`DACN`)

Tài liệu này mô tả kiến trúc phân quyền chi tiết theo nguyên tắc **Zero-Trust** (không mặc định tin cậy nội bộ, mọi yêu cầu truy cập tài nguyên đều phải xác thực danh tính và thẩm định quyền động tại thời điểm truy cập) dựa trực tiếp trên mã nguồn và cấu hình hiện có của repository.

---

## 1. Tổng Quan & Vai Trò Các Thành Phần

```mermaid
flowchart TB
    subgraph Clients["Lớp Người Dùng & Ứng Dụng"]
        FE["React FE (5173)<br/>OIDC PKCE (keycloak-js)"]
        MDL["Moodle 4.5.8 + Gateway (8082)<br/>Plugin auth_k6 (OIDC + PEP)"]
    end

    subgraph Identity["Xác Thực Danh Tính"]
        KC["Keycloak 26.0.0 (8080)<br/>Realm k6-lab (OIDC + UMA AuthZ)"]
    end

    subgraph PDP["Decision API & PEP (8000)"]
        API["FastAPI (api/main.py)<br/>JWT Verify (api/auth.py) + PEP (api/pep.py)"]
        CORE["DecisionCore (api/decision_core.py)<br/>Chon 1 engine: AUTH_ENGINE / X-Auth-Engine"]
        FACTS["Facts Loader (api/facts.py)"]
        AUDIT["AuditLogger (api/audit.py)"]
    end

    subgraph Data["Nguồn Dữ Liệu Duy Nhất"]
        PG[("PostgreSQL 16 (5432)<br/>app_user, syllabus, course,<br/>enrollment, decision_log")]
    end

    subgraph Engines["3 Policy Engines (Chạy 1 engine / request)"]
        OPA["OPA 1.0.0 (8181)<br/>policy.rego"]
        CEDAR["Rust cedar-service (8182)<br/>cedar-policy v4 + schema"]
        KCA["Keycloak UMA Endpoint<br/>response_mode=decision"]
    end

    FE -->|"1. OIDC PKCE"| KC
    MDL -->|"1. OIDC PKCE"| KC
    FE -->|"2. Bearer JWT (/api/*)"| API
    MDL -->|"2. Bearer JWT (POST /api/authorize)"| API
    API -->|"JWKS RS256"| KC
    API --> CORE
    CORE --> FACTS
    FACTS --> PG
    CORE -->|"AUTH_ENGINE=opa"| OPA
    CORE -->|"AUTH_ENGINE=cedar (HTTP + entities)"| CEDAR
    CORE -->|"AUTH_ENGINE=keycloak (UMA)"| KCA
    CORE --> AUDIT
    AUDIT --> PG
```

### Chi tiết từng thành phần

1. **PEP (Policy Enforcement Point):**
   - **Trong Moodle LMS:** [`moodle/auth_k6/classes/course_access.php`](../moodle/auth_k6/classes/course_access.php) gắn hook `\core\hook\after_config` ([`db/hooks.php`](../moodle/auth_k6/db/hooks.php)) và `auth_k6_after_require_login` ([`lib.php`](../moodle/auth_k6/lib.php)) để chặn mọi truy cập vào trang khóa học (`/course/view.php`, `/course/edit.php`, `/course/modedit.php`) và gọi `POST /api/authorize` kèm Bearer JWT của phiên Moodle.
   - **Trong ứng dụng CTĐT (API + React FE):** [`api/pep.py`](../api/pep.py) (`enforce_resource_access`) bảo vệ các endpoint `/api/syllabi/{id}` và `/api/courses/{id}` trước khi đọc/ghi dữ liệu nghiệp vụ.

2. **Decision API / PDP (Policy Decision Point):**
   - [`api/auth.py`](../api/auth.py): Kiểm tra chữ ký `RS256`, thời hạn `exp`, issuer (`KEYCLOAK_PUBLIC_URL/realms/k6-lab`) qua JWKS của Keycloak (`KEYCLOAK_INTERNAL_URL`) và trích xuất `subject` từ claim `preferred_username` (không tin `subject` do client gửi ở `/api/authorize`).
   - [`api/decision_core.py`](../api/decision_core.py): Điều phối truy vấn `facts`, gọi engine được chọn, tính 2 mốc thời gian tách biệt (`latency_ms` của riêng engine và `end_to_end_ms` từ lúc vào `DecisionCore`), sinh lý do không rò rỉ dữ liệu người dùng khác ([`api/reason_helper.py`](../api/reason_helper.py), `NFR-04`) và gọi `AuditLogger`.

3. **PostgreSQL — Nguồn dữ liệu duy nhất (`db/schema.sql`):**
   - Lưu toàn bộ thực thể nghiệp vụ (`khoa`, `app_user`, `user_khoa_phu`, `syllabus`, `course`, `course_instructor`, `enrollment`), bảng `decision_log` và `benchmark_run`.
   - Khi thay đổi ghi danh qua `POST /api/lab/enrollments` ([`api/routers/lab.py`](../api/routers/lab.py)) hoặc chạy [`scripts/sync_keycloak.py`](../scripts/sync_keycloak.py), dữ liệu được đồng bộ sang Keycloak Authorization Services để 3 engine luôn nhất quán.

4. **Nhật ký kiểm toán (`api/audit.py`):**
   - Ghi đồng thời vào bảng PostgreSQL `decision_log` và tệp JSONL runtime `logs/audit.jsonl` (qua biến `AUDIT_JSONL_PATH`, tách riêng `purpose="list_filter"` và `"shadow"` để không làm nhiễu bằng chứng).
   - Nếu ghi PostgreSQL thất bại, `AuditLogger` ghi cảnh báo qua `logger.warning(...)` thay vì nuốt lỗi âm thầm.

---

## 2. Nguyên Tắc Thực Thi: Mỗi Request Chạy Một Engine

- Trên mỗi request hợp lệ, `DecisionCore.decide()` chỉ gọi **đúng một engine** (`opa`, `cedar`, hoặc `keycloak`) được xác định bởi `resolve_engine()` trong [`api/pep.py`](../api/pep.py):
  - Mặc định lấy `_active_engine` (nếu đã đổi qua `POST /api/lab/engine` bởi `giang_vien` hoặc `X-Lab-Admin-Key`) hoặc biến môi trường `AUTH_ENGINE` (mặc định `opa`).
  - Khi `LAB_MODE=true`, header `X-Auth-Engine` cho phép FE hoặc `run_e2e.py` chỉ định engine cụ thể cho request đó.
- **Lưu ý về `/api/compare`:** Endpoint `/api/compare` **không tồn tại** trong `api/`. Hệ thống chỉ có cơ chế `SHADOW_ENGINES` (mặc định rỗng trong [`.env.example`](../.env.example)): khi bật, `DecisionCore` gọi tuần tự các engine còn lại ở chế độ `purpose="shadow"` chỉ để ghi log đối chiếu, không ảnh hưởng tới quyết định trả về cho người dùng.

---

## 3. Cơ Chế Fail-Closed (Từ Chối Mặc Định Khi Lỗi)

Hệ thống áp dụng **Fail-Closed** ở cả lớp API và PEP Moodle — **không bao giờ fail-open**:

| Tình huống | Mã HTTP trả về | Phản hồi / Hành vi tại API | Hành vi tại Moodle (`auth_k6`) |
| --- | --- | --- | --- |
| Thiếu Bearer token, token hết hạn, sai chữ ký hoặc thiếu `preferred_username` | **`401 Unauthorized`** | [`api/auth.py`](../api/auth.py) trả `401` kèm header `WWW-Authenticate: Bearer`. | [`course_access.php`](../moodle/auth_k6/classes/course_access.php) trả HTTP `401` với thông báo `expired` (yêu cầu đăng xuất và đăng nhập lại). |
| Chính sách từ chối (`decision="deny"`) | **`403 Forbidden`** | `enforce_resource_access` ghi `decision_log` (`deny`) và trả `403` kèm lý do chung (`NFR-04`). | Trả HTTP `403` với thông báo `accessdenied`. |
| Engine timeout, mất kết nối mạng, trả HTTP `>= 500` hoặc dữ liệu lỗi | **`503 Service Unavailable`** | `EngineOPA`, `EngineCedar` và `EngineKeycloak` đều ném `EngineUnavailableError`. `DecisionCore` ghi audit `decision="error"` (`ENGINE_UNAVAILABLE`) và [`api/main.py`](../api/main.py) trả JSON: `{"decision": "error", "allow": false, "reason_code": "ENGINE_UNAVAILABLE", "engine": "...", "detail": "..."}`. | `auth_k6_request` trả kèm mã HTTP; mọi mã `>= 500` hoặc lỗi cURL/JSON đều đưa về HTTP `503` (`unavailable`), chặn truy cập khóa học. |

---

## 4. Cách Dữ Liệu Được Đưa Vào Từng Engine

1. **Cedar (`EngineCedar` → `cedar-service`):**
   - `cedar-service` nạp `schema.cedarschema`, `policies.cedar` và `data.json` lúc khởi động để kiểm tra hợp lệ (`Validator::validate` ở chế độ `ValidationMode::Strict`).
   - Trên mỗi request thật từ API, [`api/facts.py`](../api/facts.py) truy vấn PostgreSQL, sau đó `EngineCedar.build_entities()` ([`api/engine_cedar.py`](../api/engine_cedar.py)) dựng mảng `entities` JSON động (`User`, `Syllabus`, `Course` với `instructors`/`enrolled`) và gửi trong body `POST /v1/authorize`. Nhờ đó mọi thay đổi ghi danh trong DB có hiệu lực tức thì mà không cần khởi động lại `cedar-service`.
   - *(Dự phòng: nếu đặt `CEDAR_BACKEND=embedded`, Python dùng trực tiếp `cedarpy.is_authorized` với cùng tập `entities` động.)*

2. **OPA (`EngineOPA`):**
   - [`api/engine_opa.py`](../api/engine_opa.py) đóng gói `subject`, `action`, `resource` và `facts` (từ `fetch_facts()`) vào `input` gửi `POST /v1/data/authz/allow` tới OPA (`policies/opa/policy.rego`).

3. **Keycloak (`EngineKeycloak`):**
   - [`api/engine_keycloak.py`](../api/engine_keycloak.py) gửi yêu cầu UMA Ticket (`grant_type=urn:ietf:params:oauth:grant-type:uma-ticket`, `audience=k6-decision-api`, `permission={resource_id}#{action}`, `response_mode=decision`) tới token endpoint của realm `k6-lab`.
   - Với luồng `/api/authorize` và PEP ứng dụng, `EngineKeycloak` dùng trực tiếp `bearer_token` của người dùng; riêng endpoint kiểm thử `/authorize` (không có Bearer JWT từ trình duyệt) dùng password grant + `token_cache` (với `LAB_DEMO_PASSWORD`) để lấy token trước khi đo bước UMA.
