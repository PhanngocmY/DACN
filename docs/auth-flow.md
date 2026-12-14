# Luồng Xác Thực SSO & Vòng Đời Yêu Cầu Phân Quyền

Tài liệu này mô tả chi tiết hai luồng chạy chính giữa **Moodle (`auth_k6`)**, **Keycloak (`k6-lab`)** và **Decision API (`api`)** dựa trực tiếp trên mã nguồn hiện có.

---

## 1. Quy Ước Ánh Xạ Tài Nguyên & Hành Động

- **Mã tài nguyên (`resource.id`):** Trùng khớp với trường **`shortname`** của khóa học trong Moodle (ví dụ `LMS-ATTT01`, `LMS-GT01`), với `resource.type = "course"` ([`moodle/auth_k6/classes/course_access.php`](../moodle/auth_k6/classes/course_access.php)). Đối với ứng dụng CTĐT, đề cương dùng `resource.type = "syllabus"` (ví dụ `DC-CNTT-001`, `DC-TOAN-001`).
- **Hành động (`action`):** Chỉ chấp nhận `view` hoặc `edit`:
  - Truy cập `/course/view.php` → `action = "view"`.
  - Truy cập `/course/edit.php` hoặc `/course/modedit.php` → `action = "edit"`.
- **Danh tính (`subject`):** Tại `POST /api/authorize`, API **chỉ lấy `subject` từ claim `preferred_username` trong Bearer JWT đã xác thực chữ ký**, không nhận `subject` từ body request ([`api/main.py`](../api/main.py), [`api/auth.py`](../api/auth.py)).

---

## 2. Luồng 1: Đăng Nhập SSO (OIDC Authorization Code + PKCE)

Plugin [`moodle/auth_k6`](../moodle/auth_k6/auth.php) thực hiện OIDC Authorization Code Flow với PKCE `S256` và `response_mode=form_post`, sử dụng client `k6-moodle`:

```mermaid
sequenceDiagram
    autonumber
    actor User as Người dùng (Trình duyệt)
    participant Moodle as Moodle Gateway (8082) + auth_k6
    participant KC as Keycloak (8080, realm k6-lab)

    User->>Moodle: Truy cập /login/index.php
    Moodle->>Moodle: auth_plugin_k6::loginpage_hook() dat alternateloginurl
    User->>Moodle: Chuyển hướng tới /auth/k6/login.php?sesskey=...
    Moodle->>Moodle: Sinh state, nonce, code_verifier (32 bytes)<br/>Lưu $SESSION->k6login (hết hạn sau 300s)
    Moodle-->>User: 302 Redirect tới K6_ISSUER/protocol/openid-connect/auth<br/>(client_id=k6-moodle, S256 code_challenge, response_mode=form_post)
    User->>KC: Đăng nhập tài khoản lab (vd sv_01)
    KC-->>User: Form POST (code, state) về /auth/k6/callback.php
    User->>Moodle: POST /auth/k6/callback.php (code, state)
    Moodle->>Moodle: Kiểm tra state (hash_equals) & thời hạn 300s
    Moodle->>KC: Back-channel POST K6_BACKCHANNEL/protocol/openid-connect/token<br/>(authorization_code + code_verifier)
    KC-->>Moodle: access_token, id_token, expires_in
    Moodle->>KC: Back-channel GET K6_BACKCHANNEL/protocol/openid-connect/certs
    KC-->>Moodle: JWKS (RS256)
    Moodle->>Moodle: Kiểm tra id_token (RS256, iss, aud, azp, exp, nonce, email_verified)<br/>Khớp user Moodle auth='k6' -> complete_user_login()<br/>Lưu $SESSION->k6access (userid, token, expires = now + expires_in)
    Moodle-->>User: 302 Redirect tới /my/
```

### Token, thời hạn và cơ chế refresh

- **Phiên chờ đăng nhập (`$SESSION->k6login`):** [`login.php`](../moodle/auth_k6/login.php) đặt thời hạn `300` giây (`5` phút) cho cặp `state` / `nonce` / `verifier`.
- **Healthcheck container:** Vì `auth_plugin_k6::loginpage_hook()` chuyển hướng `/login/index.php` sang Keycloak (`HTTP 303`), healthcheck của `moodle` ([`moodle/container/health/health.php`](../moodle/container/health/health.php)) và `gateway` ([`moodle/docker-compose.yml`](../moodle/docker-compose.yml)) gọi `/login/index.php?loginredirect=0` để kiểm tra trực tiếp form đăng nhập gốc (`HTTP 200`).
- **Phiên truy cập Moodle (`$SESSION->k6access`):** [`callback.php`](../moodle/auth_k6/callback.php) lưu `access_token` và mốc hết hạn `time() + (int)$tokens['expires_in']` vào `$SESSION->k6access` (theo cấu hình realm `k6-lab`, mặc định access token sống `300` giây).
- **Refresh token:**
  - **Trong Moodle (`auth_k6`):** Plugin **không** xin/lưu `refresh_token`. Trước mỗi lần gọi kiểm tra quyền khóa học, `course_access::check()` kiểm tra `($session['expires'] ?? 0) > time()`. Nếu token hết hạn ở client hoặc API trả HTTP `401`, Moodle chặn truy cập với HTTP `401` (`expired`: *"Phiên truy cập đã hết hạn. Hãy đăng xuất và đăng nhập lại."*) để người dùng đăng nhập SSO lại.
  - **Trong React FE ([`fe/src/api/client.js`](../fe/src/api/client.js)):** `keycloak-js` tự động gọi `keycloak.updateToken(30)` trước mỗi request để làm mới access token khi còn dưới 30 giây; nếu refresh thất bại hoặc API trả `401`, FE quay về màn hình đăng nhập.

---

## 3. Luồng 2: Vòng Đời Một Yêu Cầu Phân Quyền Trong Moodle

Mỗi lần người dùng bấm vào khóa học (xem hoặc sửa), hook [`\core\hook\after_config`](../moodle/auth_k6/db/hooks.php) chạy trước khi Moodle render trang hoặc chuyển hướng ghi danh:

```mermaid
sequenceDiagram
    autonumber
    actor User as Người dùng (Đã đăng nhập SSO)
    participant Moodle as Moodle (course/view.php or edit.php)
    participant PEP as auth_k6 course_access.php
    participant API as FastAPI POST /api/authorize
    participant Core as DecisionCore + Facts (PostgreSQL)
    participant Eng as Engine (OPA / Cedar / Keycloak)

    User->>Moodle: GET /course/view.php?id=... (hoặc edit.php)
    Moodle->>PEP: Hook after_config -> before_course_page()
    PEP->>PEP: Tra bảng course lấy (id, shortname)<br/>Xác định action = view | edit
    PEP->>PEP: Kiểm tra $SESSION->k6access (userid, token, expires > time)

    alt Thiếu token hoặc token hết hạn ở session
        PEP-->>User: HTTP 401 (expired - yêu cầu đăng nhập lại)
    else Có token còn hạn
        PEP->>API: POST /api/authorize<br/>Authorization: Bearer token<br/>{"action":"view","resource":{"type":"course","id":shortname}}
        API->>API: verify_bearer_token() -> subject = preferred_username
        alt Token không hợp lệ / hết hạn tại API
            API-->>PEP: HTTP 401 Unauthorized
            PEP-->>User: HTTP 401 (expired)
        else Token hợp lệ
            API->>Core: decide(subject, action, "course", shortname, engine)
            Core->>Core: fetch_facts() từ PostgreSQL
            Core->>Eng: Gọi 1 engine (opa | cedar | keycloak)
            alt Engine timeout / 5xx / lỗi mạng
                Eng-->>Core: EngineUnavailableError
                Core->>Core: Ghi decision_log (decision="error")
                Core-->>API: EngineUnavailableError
                API-->>PEP: HTTP 503 (ENGINE_UNAVAILABLE, allow=false)
                PEP-->>User: HTTP 503 (unavailable)
            else Engine trả quyết định
                Eng-->>Core: allow | deny (+ latency_ms)
                Core->>Core: Ghi decision_log + logs/audit.jsonl
                Core-->>API: 200 OK {"decision": "allow" | "deny", ...}
                API-->>PEP: HTTP 200 + decision
                alt decision == "allow"
                    PEP-->>Moodle: Cho phép đi tiếp render khóa học
                    Moodle-->>User: HTTP 200 (Nội dung khóa học)
                else decision == "deny" (hoặc giá trị khác)
                    PEP-->>User: HTTP 403 (accessdenied)
                end
            end
        end
    end
```

### Ghi chú xử lý lỗi & Fail-Closed

- **Không cache xuyên request:** Biến `course_access::$approved` chỉ sống trong 1 PHP request để đảm bảo mọi lần bấm tải trang sau đều hỏi lại chính sách mới nhất (ví dụ khi sinh viên vừa bị hủy ghi danh `cancelled`).
- **Tách lỗi mạng / HTTP != 200:** [`auth_k6_request`](../moodle/auth_k6/lib.php) trả về `['status' => int, 'body' => array]` và chỉ ném exception khi lỗi vận chuyển cURL hoặc JSON `200` không hợp lệ. Nhờ đó `course_access::check()` luôn phân biệt đúng `401` (hết hạn phiên), `403` (bị chặn bởi chính sách) và `503` (dịch vụ phân quyền/engine gián đoạn), không bao giờ cho qua khi gặp lỗi.
