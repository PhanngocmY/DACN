package authz

import rego.v1

default allow := false

# Hướng A (Mục 4.4): OPA nhận dữ kiện trực tiếp từ PostgreSQL qua input.facts
user := input.facts.user if {
    input.facts.user != null
}

res := input.facts.resource if {
    input.facts.resource != null
}

# Luật 1: Giảng viên sửa Đề cương nếu cùng Khoa chính
allow if {
    input.resource.type == "syllabus"
    input.action == "edit"
    user.role == "giang_vien"
    user.khoa == res.khoa
}

# Luật 2: Giảng viên xem Đề cương nếu cùng Khoa chính
allow if {
    input.resource.type == "syllabus"
    input.action == "view"
    user.role == "giang_vien"
    user.khoa == res.khoa
}

# Luật 3: Sinh viên đang ghi danh (active) hoặc Giảng viên phụ trách được xem Khóa học
allow if {
    input.resource.type == "course"
    input.action == "view"
    input.subject in res.enrolled
}

allow if {
    input.resource.type == "course"
    input.action == "view"
    input.subject in res.instructors
}

# Luật 4: Chỉ Giảng viên phụ trách được sửa nội dung Khóa học
allow if {
    input.resource.type == "course"
    input.action == "edit"
    input.subject in res.instructors
}
