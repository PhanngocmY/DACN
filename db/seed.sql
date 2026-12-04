-- Dữ liệu giả lập khởi tạo ban đầu (seed idempotent) từ data.json đã chuẩn hóa.
-- Không chứa dữ liệu người thật hay tài khoản Moodle thật.

INSERT INTO khoa (ma, ten) VALUES
    ('CNTT', 'Khoa Công nghệ Thông tin'),
    ('TOAN', 'Khoa Toán - Tin')
ON CONFLICT (ma) DO NOTHING;

INSERT INTO app_user (username, ho_ten, role, khoa_ma) VALUES
    ('gv_cntt_01', 'Giảng viên CNTT 01', 'giang_vien', 'CNTT'),
    ('gv_toan_01', 'Giảng viên Toán 01', 'giang_vien', 'TOAN'),
    ('gv_kiem_2khoa', 'Giảng viên kiêm nhiệm 2 Khoa', 'giang_vien', 'CNTT'),
    ('sv_01', 'Sinh viên 01', 'sinh_vien', 'CNTT'),
    ('sv_02', 'Sinh viên 02', 'sinh_vien', 'CNTT'),
    ('sv_huy', 'Sinh viên Đã Hủy Môn', 'sinh_vien', 'CNTT')
ON CONFLICT (username) DO NOTHING;

INSERT INTO user_khoa_phu (username, khoa_ma) VALUES
    ('gv_kiem_2khoa', 'TOAN')
ON CONFLICT (username, khoa_ma) DO NOTHING;

INSERT INTO syllabus (id, khoa_ma, ten, noi_dung, updated_by) VALUES
    (
        'DC-CNTT-001',
        'CNTT',
        'Đề cương An toàn thông tin',
        'Mục tiêu học phần: Trang bị kiến thức nền tảng về mật mã học, bảo mật hệ thống, kiểm soát truy cập (RBAC/ABAC/ReBAC) và phòng chống tấn công mạng.',
        'gv_cntt_01'
    ),
    (
        'DC-TOAN-001',
        'TOAN',
        'Đề cương Giải tích',
        'Mục tiêu học phần: Cung cấp kiến thức về giới hạn, vi phân, tích phân hàm một biến và nhiều biến, chuỗi số và phương trình vi phân cơ bản.',
        'gv_toan_01'
    )
ON CONFLICT (id) DO NOTHING;

INSERT INTO course (id, ten, noi_dung, updated_by) VALUES
    (
        'LMS-ATTT01',
        'An toàn thông tin (K6 Lab)',
        'Tuần 1: Tổng quan An toàn thông tin. Tuần 2: Mô hình phân quyền RBAC, ABAC và chính sách OPA/Cedar/Keycloak.',
        'gv_cntt_01'
    ),
    (
        'LMS-GT01',
        'Giải tích 1 (K6 Lab)',
        'Chương 1: Hàm số và giới hạn. Chương 2: Đạo hàm, vi phân và ứng dụng trong bài toán tối ưu.',
        'gv_toan_01'
    )
ON CONFLICT (id) DO NOTHING;

INSERT INTO course_instructor (course_id, username) VALUES
    ('LMS-ATTT01', 'gv_cntt_01'),
    ('LMS-GT01', 'gv_toan_01')
ON CONFLICT (course_id, username) DO NOTHING;

INSERT INTO enrollment (course_id, username, status) VALUES
    ('LMS-ATTT01', 'sv_01', 'active'),
    ('LMS-ATTT01', 'sv_huy', 'cancelled'),
    ('LMS-GT01', 'sv_02', 'active')
ON CONFLICT (course_id, username) DO NOTHING;
