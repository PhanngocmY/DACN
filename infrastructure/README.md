# Hạ tầng triển khai

Mỗi dịch vụ có `docker-compose.yml`, `.env.example` và `README.md` riêng. PostgreSQL nằm cạnh dịch vụ sử dụng nó trong `docker-compose.db.yml`. Tệp `docker-compose.sso.yml` chỉ được ghép vào khi chạy [Moodle tích hợp](../scripts/moodle-sso.sh).

| Môi trường | Cấu hình | Cổng |
| --- | --- | --- |
| Moodle với Keycloak | [Moodle SSO](moodle/docker-compose.sso.yml) và [Keycloak SSO](keycloak/docker-compose.sso.yml) | [Đăng nhập và quản trị](../docs/guides/accounts.md) qua 18080, API cục bộ 18000 |
| Đánh giá ba công cụ | [Compose gốc](../docker-compose.yml) | API 8000, Keycloak 8081, OPA 8181, Cedar 8182 |
| Moodle độc lập | [manage.sh](moodle/manage.sh) và [Compose Moodle](moodle/docker-compose.yml) | Mặc định 8080 |

## Cấu hình theo dịch vụ

- **Keycloak** có [realm và client](keycloak/config/), [bộ tạo realm](keycloak/scripts/render_realm.py) và [cấu hình DB](keycloak/docker-compose.db.yml). Luật phân quyền nằm trong [policies/keycloak](../policies/keycloak/).
- **Moodle** có [cấu hình PHP, Nginx và Moodle](moodle/config/), [khởi tạo, cron và kiểm tra tình trạng](moodle/container/), [Dockerfile](moodle/docker/) và [tiện ích quản trị](moodle/scripts/). Dữ liệu được gắn từ [data/](../data/README.md) ở chế độ chỉ đọc.
- **Decision API, Cedar và OPA** dùng [mã nguồn](../src/README.md) và [chính sách](../policies/README.md) trong kho chung.

Xem [hướng dẫn cấu hình](../docs/guides/configuration.md) và [kiểm thử hạ tầng](../tests/README.md). Bảng dưới đây mô tả cổng mặc định khi chạy từng dịch vụ độc lập.

| Service          | Default Binding                                                | Configuration & Entry Points                                                                                                                                            |
| :--------------- | :------------------------------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Decision API** | `127.0.0.1:8000`                                               | [Guide](decision-api/README.md) · [Dockerfile](decision-api/docker/app.Dockerfile) · [Source & build context](../src/decision-api/)                                     |
| **Cedar**        | `127.0.0.1:8182`                                               | [Guide](cedar-service/README.md) · [Dockerfile](cedar-service/docker/app.Dockerfile) · [Source & build context](../src/cedar-service/) · [Policies](../policies/cedar/) |
| **Keycloak**     | `127.0.0.1:8081`                                               | [Guide](keycloak/README.md) · [PostgreSQL](keycloak/docker-compose.db.yml) · [Policy sources](../policies/keycloak/README.md)                                           |
| **OPA**          | `127.0.0.1:8181`                                               | [Guide](opa/README.md) · [Policies](../policies/opa/) · [Shared data](../data/sample/data.json)                                                                         |
| **Moodle**       | `0.0.0.0:8080` via gateway (`MOODLE_URL` controls browser URL) | [Guide](moodle/README.md) · [PostgreSQL](moodle/docker-compose.db.yml) · [App config](moodle/config/)                                                                   |

Dockerfiles live inside each stack's `docker/` folder. The `.dockerignore` files for Decision API and Cedar live at the root of their respective build contexts under `src/`, where Docker evaluates them. Both Compose definitions resolve `build.dockerfile` relative to `build.context`. See [Docker Compose build](https://docs.docker.com/reference/compose-file/build/) and [Docker build context](https://docs.docker.com/build/concepts/context/).

## Verification Checklist by Change Type

| When modifying                          | Files or behaviors to verify                                                                                                                                                                                                         |
| :-------------------------------------- | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `docker-compose.yml` or `.env.example`  | Validate both the standalone stack and root Compose if included. Check ports, mounts, healthchecks, and defaults. Local `.env` files for Keycloak and Moodle are generated privately with mode `0600`.                               |
| `docker/`                               | Verify build context, `COPY` sources, and `.dockerignore`. Rebuild the modified service image.                                                                                                                                       |
| `docker-compose.db.yml` or project name | Verify internal DB network isolation and volume names. Running root Compose vs standalone Keycloak creates distinct PostgreSQL volumes. See [Keycloak realm lifecycle](keycloak/README.md#apply-changes-to-a-realm).                 |
| Policies or sample data                 | Verify source paths, read-only bind mounts, and reload workflow per engine. Keycloak renders its realm into `keycloak/.runtime/import/`. Re-run conformance after edits. See [Testing Guide](../docs/verification/testing-guide.md). |
| Moodle config, scripts, or fixtures     | Validate the standalone Moodle stack and run smoke tests via `manage.sh`. See [Moodle operations](moodle/README.md#operate-the-lab).                                                                                                 |

Run these host-side checks from the repository root (requires only Docker Compose CLI and Python 3):

```bash
bash scripts/check-compose.sh  # Compose v2.32.4 is the verified minimum compatibility baseline
bash scripts/run-tests.sh
```

Infrastructure tests validate configurations invoked from both the repository root and each stack directory, and cross-check Dockerfiles, build contexts, and mounts against root Compose. For container builds and live verification, see the [Testing Guide](../docs/verification/testing-guide.md).
