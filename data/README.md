# Dữ liệu của lab

| Nhóm | Tệp | Công dụng |
| --- | --- | --- |
| Nghiệp vụ chung | [sample/data.json](sample/data.json) | Người dùng, Khoa, đề cương, phân công và ghi danh. Moodle, OPA và Cedar đọc chung tệp này. [Realm Keycloak](../infrastructure/keycloak/config/realm-template.json) có các vai trò tương ứng. |
| Đáp án kiểm thử | [sample/cases.yaml](sample/cases.yaml) | 15 ca cho cả ba công cụ. [Quy tắc nghiệp vụ](../docs/specifications/authorization-rules.md) giải thích từng ca. |
| Nội dung Moodle | [moodle/catalog.json](moodle/catalog.json) · [moodle/learning-plan.json](moodle/learning-plan.json) | Tên khóa, bài học, bài tập, lịch và câu hỏi song ngữ. |
| Định danh đăng nhập | [moodle/subjects.json](moodle/subjects.json) | Ánh xạ username sang OIDC sub, dùng chung khi tạo realm và khi Moodle xử lý đăng nhập. |
| Nâng cấp dữ liệu | [moodle/legacy-fingerprints.json](moodle/legacy-fingerprints.json) | Nhận diện nội dung mẫu cũ khi cập nhật khóa học. |
| Tài liệu mẫu | [examples/](examples/README.md) | Ba ví dụ Keycloak và Cedar giữ nguyên từ [ZIP gốc](../docs/specifications/originals/README.md). |

[Tra cứu tài khoản](../docs/guides/accounts.md) · [Kiểm tra dữ liệu](../scripts/verification/README.md) · [Luật đang chạy](../policies/README.md)
