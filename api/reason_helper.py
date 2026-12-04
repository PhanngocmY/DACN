from typing import Any, Dict, Optional


class ReasonHelper:
    """
    Sinh lý do quyết định chung chung, khách quan theo NFR-04.
    Đọc dữ kiện từ PostgreSQL (qua facts), tuyệt đối không liệt kê người dùng khác.
    """

    def evaluate_reason(
        self,
        subject: str,
        action: str,
        resource_type: str,
        resource_id: str,
        decision: str,
        facts: Optional[Dict[str, Any]] = None,
    ) -> str:
        if decision == "allow":
            return "Hợp lệ / Cho phép truy cập"

        if facts is None:
            from api.facts import fetch_facts

            facts = fetch_facts(subject, resource_type, resource_id)

        user = facts.get("user")
        if not user:
            return "Chủ thể không tồn tại trong hệ thống"

        user_role = user.get("role", "")
        user_khoa = user.get("khoa", "")
        user_khoa_phu = user.get("khoa_phu", [])
        res_type_lower = resource_type.lower()
        res = facts.get("resource")

        if res_type_lower == "syllabus":
            if not res:
                return "Đề cương không tồn tại"
            if user_role != "giang_vien":
                return "Chỉ giảng viên mới có quyền thao tác trên đề cương"
            syl_khoa = res.get("khoa", "")
            if user_khoa != syl_khoa:
                if syl_khoa in user_khoa_phu:
                    return "Chỉ khoa chính mới có quyền chỉnh sửa đề cương (CT06)"
                return "Khác Khoa quản lý"
            return "Không có quyền truy cập đề cương"

        if res_type_lower == "course":
            if not res:
                return "Khóa học không tồn tại"
            instructors = res.get("instructors", [])
            enrolled = res.get("enrolled", [])
            cancelled = res.get("cancelled", [])

            if action == "edit" and subject not in instructors:
                return "Không thuộc danh sách giảng viên phụ trách khóa học"

            if action == "view":
                if subject in cancelled:
                    return "Đã hủy ghi danh khóa học"
                if subject not in enrolled and subject not in instructors:
                    if user_role == "sinh_vien":
                        return "Chưa ghi danh vào khóa học"
                    if user_role == "giang_vien":
                        return "Không phụ trách khóa học này"
                    return "Không thuộc danh sách được xem khóa học"

        return "Yêu cầu bị từ chối theo chính sách mặc định (Default Deny)"
