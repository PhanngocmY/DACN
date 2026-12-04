import React from 'react';
import { ShieldCheck, LogIn, Info } from 'lucide-react';
import { keycloak } from '../auth/keycloak';

const LAB_ACCOUNTS = [
  { username: 'gv_cntt_01', role: 'Giảng viên', khoa: 'CNTT', note: 'Phụ trách LMS-ATTT01, sửa/xem DC-CNTT-001' },
  { username: 'gv_toan_01', role: 'Giảng viên', khoa: 'TOAN', note: 'Phụ trách LMS-GT01, sửa/xem DC-TOAN-001' },
  { username: 'gv_kiem_2khoa', role: 'Giảng viên', khoa: 'CNTT (phụ: TOAN)', note: 'Ca biên CT06 (chỉ Khoa chính được sửa)' },
  { username: 'sv_01', role: 'Sinh viên', khoa: 'CNTT', note: 'Đã ghi danh LMS-ATTT01 (chỉ xem)' },
  { username: 'sv_02', role: 'Sinh viên', khoa: 'CNTT', note: 'Đã ghi danh LMS-GT01 (chưa ghi danh ATTT01)' },
  { username: 'sv_huy', role: 'Sinh viên', khoa: 'CNTT', note: 'Ca biên LM03 (đã hủy ghi danh LMS-ATTT01)' },
];

export default function LoginView({ authError }) {
  return (
    <div className="login-page">
      <div className="login-card">
        <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          <div className="brand-icon" style={{ width: 48, height: 48 }}>
            <ShieldCheck size={26} />
          </div>
          <div>
            <h1 style={{ margin: 0, fontSize: 22 }}>Hệ Thống Mẫu Phân Quyền CTĐT K6</h1>
            <p style={{ margin: '4px 0 0', color: '#475569', fontSize: 14 }}>
              So sánh 3 bộ thực thi phân quyền: <strong>Keycloak AuthZ</strong> · <strong>OPA</strong> · <strong>Cedar</strong>
            </p>
          </div>
        </div>

        {authError && (
          <div className="alert alert-error">
            <span>{authError}</span>
          </div>
        )}

        <div className="alert alert-info">
          <Info size={18} style={{ flexShrink: 0, marginTop: 2 }} />
          <div>
            Ứng dụng xác thực bằng <strong>Keycloak OIDC (Authorization Code + PKCE)</strong> trên realm lab <code>k6-lab</code>.
            Mọi quyết định cho phép/từ chối đều do Backend kiểm tra từ JWT đã ký và dữ kiện PostgreSQL.
          </div>
        </div>

        <div>
          <button
            className="btn btn-primary"
            style={{ padding: '12px 20px', fontSize: 15 }}
            onClick={() => keycloak.login()}
          >
            <LogIn size={18} />
            Đăng nhập qua Keycloak (OIDC + PKCE)
          </button>
        </div>

        <div>
          <h3 style={{ fontSize: 14, marginBottom: 8, color: '#334155' }}>
            Danh sách tài khoản lab giả lập (dùng để kiểm thử các ca SRS)
          </h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Username</th>
                  <th>Vai trò</th>
                  <th>Khoa</th>
                  <th>Kịch bản đại diện</th>
                </tr>
              </thead>
              <tbody>
                {LAB_ACCOUNTS.map((acc) => (
                  <tr key={acc.username}>
                    <td><code>{acc.username}</code></td>
                    <td>{acc.role}</td>
                    <td>{acc.khoa}</td>
                    <td>{acc.note}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p style={{ fontSize: 12, color: '#64748b', marginTop: 8, marginBottom: 0 }}>
            Lưu ý: Toàn bộ tài khoản là dữ liệu giả lập lab, không liên kết với tài khoản Moodle hay hệ thống của Trường (NFR-01).
          </p>
        </div>
      </div>
    </div>
  );
}
