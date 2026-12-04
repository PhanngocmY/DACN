import React from 'react';
import { BookOpen, GraduationCap, Activity, Gauge, CheckCircle2, XCircle } from 'lucide-react';

const SRS_MATRIX = [
  { fr: 'FR-01', desc: 'Giảng viên xem/sửa đề cương thuộc Khoa chính', test: 'Vào tab Đề cương, thử GET/PUT DC-CNTT-001 (gv_cntt_01) hoặc DC-TOAN-001 (gv_toan_01).' },
  { fr: 'FR-02', desc: 'Từ chối thao tác đề cương ngoài Khoa hoặc vai trò SV (CT06)', test: 'Thử mở hoặc sửa DC-TOAN-001 bằng gv_cntt_01, gv_kiem_2khoa hoặc sv_01 -> nhận 403.' },
  { fr: 'FR-03', desc: 'Sinh viên chỉ xem môn học đã ghi danh (active)', test: 'sv_01 vào LMS-ATTT01 -> 200 OK; sv_02 vào LMS-GT01 -> 200 OK.' },
  { fr: 'FR-04', desc: 'Từ chối SV chưa ghi danh, đã hủy môn, hoặc sửa môn', test: 'sv_02 hoặc sv_huy mở LMS-ATTT01 -> 403; sv_01 thử sửa LMS-ATTT01 -> 403.' },
  { fr: 'FR-05', desc: 'Giảng viên chỉ xem/sửa môn học được phân công', test: 'gv_cntt_01 mở/sửa LMS-ATTT01 -> 200 OK; mở LMS-GT01 -> 403.' },
  { fr: 'FR-07', desc: 'Nhật ký quyết định đủ 8 trường + 3 mốc độ trễ', test: 'Xem trực tiếp tại tab Nhật ký quyết định (IF-05).' },
  { fr: 'FR-08', desc: 'Đo độ trễ p50/p90/p95 trên 3 engine (A & B)', test: 'Xem kết quả tại tab Hiệu năng P95.' },
];

export default function OverviewTab({ profile, syllabiCount, coursesCount, logs, benchmarks, activeEngine, onNavigate }) {
  const allowCount = logs.filter((l) => l.decision === 'allow').length;
  const denyCount = logs.filter((l) => l.decision === 'deny').length;
  const fastestBench = benchmarks.length
    ? [...benchmarks].sort((a, b) => a.p95 - b.p95)[0]
    : null;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      <div className="grid-4">
        <div className="stat-card">
          <div className="stat-label">Người dùng hiện tại</div>
          <div className="stat-value" style={{ fontSize: 19 }}>{profile?.ho_ten || profile?.username}</div>
          <div className="stat-sub">
            <code>{profile?.username}</code> · {profile?.role === 'giang_vien' ? 'Giảng viên' : 'Sinh viên'} · Khoa {profile?.khoa}
            {profile?.khoa_phu?.length ? ` (Phụ: ${profile.khoa_phu.join(', ')})` : ''}
          </div>
        </div>

        <div className="stat-card" style={{ cursor: 'pointer' }} onClick={() => onNavigate('syllabi')}>
          <div className="stat-label" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <BookOpen size={14} /> Đề cương được xem
          </div>
          <div className="stat-value">{syllabiCount}</div>
          <div className="stat-sub">Lọc tự động qua PEP (engine: <strong>{activeEngine.toUpperCase()}</strong>)</div>
        </div>

        <div className="stat-card" style={{ cursor: 'pointer' }} onClick={() => onNavigate('courses')}>
          <div className="stat-label" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <GraduationCap size={14} /> Môn học được xem
          </div>
          <div className="stat-value">{coursesCount}</div>
          <div className="stat-sub">Chỉ hiển thị môn ghi danh active hoặc phụ trách</div>
        </div>

        <div className="stat-card" style={{ cursor: 'pointer' }} onClick={() => onNavigate('logs')}>
          <div className="stat-label" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <Activity size={14} /> Nhật ký gần đây
          </div>
          <div className="stat-value" style={{ display: 'flex', alignItems: 'center', gap: 12, fontSize: 20 }}>
            <span style={{ color: '#0f9d58', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
              <CheckCircle2 size={18} /> {allowCount}
            </span>
            <span style={{ color: '#d93025', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
              <XCircle size={18} /> {denyCount}
            </span>
          </div>
          <div className="stat-sub">
            {fastestBench
              ? `P95 nhanh nhất: ${fastestBench.engine.toUpperCase()} (${fastestBench.p95.toFixed(2)} ms)`
              : 'Chưa có lượt chạy benchmark trong DB'}
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h3><Gauge size={18} /> Hướng dẫn kiểm thử các yêu cầu SRS ngay trên giao diện</h3>
          <span className="badge badge-info">Engine đang chọn: {activeEngine.toUpperCase()}</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Mã</th>
                <th>Yêu cầu chức năng</th>
                <th>Cách kiểm chứng nhanh</th>
              </tr>
            </thead>
            <tbody>
              {SRS_MATRIX.map((row) => (
                <tr key={row.fr}>
                  <td><span className="badge badge-info">{row.fr}</span></td>
                  <td style={{ fontWeight: 600 }}>{row.desc}</td>
                  <td>{row.test}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
