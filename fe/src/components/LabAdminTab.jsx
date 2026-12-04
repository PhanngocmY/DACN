import React, { useState } from 'react';
import { KeyRound, RefreshCw, CheckCircle2, AlertTriangle } from 'lucide-react';
import { apiRequest } from '../api/client';

export default function LabAdminTab({ onUnauthorized, onActionCompleted }) {
  const [adminKey, setAdminKey] = useState('k6-lab-admin-key');
  const [data, setData] = useState(null);
  const [statusMsg, setStatusMsg] = useState(null);
  const [loading, setLoading] = useState(false);

  async function loadEnrollments() {
    setLoading(true);
    setStatusMsg(null);
    try {
      const res = await apiRequest('/api/lab/enrollments', {
        headers: { 'X-Lab-Admin-Key': adminKey },
        onUnauthorized,
      });
      setData(res);
    } catch (err) {
      setStatusMsg({ type: 'error', text: err.message });
    } finally {
      setLoading(false);
    }
  }

  async function toggleStatus(courseId, username, newStatus) {
    setLoading(true);
    setStatusMsg(null);
    try {
      const res = await apiRequest('/api/lab/enrollments', {
        method: 'POST',
        headers: { 'X-Lab-Admin-Key': adminKey },
        body: { course_id: courseId, username, status: newStatus },
        onUnauthorized,
      });
      const warn = res.keycloak_sync_warning
        ? ` (Cảnh báo sync Keycloak: ${res.keycloak_sync_warning})`
        : ' — Đã đồng bộ ngay sang OPA, Cedar và Keycloak!';
      setStatusMsg({
        type: 'success',
        text: `Đã cập nhật ${username} ở ${courseId} -> ${newStatus}${warn}`,
      });
      await loadEnrollments();
      if (onActionCompleted) onActionCompleted();
    } catch (err) {
      setStatusMsg({ type: 'error', text: err.message });
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="card">
      <div className="card-header">
        <h3><KeyRound size={18} /> Quản trị Lab: Thay đổi Ghi danh & Đồng bộ Keycloak</h3>
      </div>
      <p style={{ fontSize: 13, color: '#475569', marginTop: 0 }}>
        Tính năng demo lab (ngoài bộ ca SRS, bảo vệ bằng <code>X-Lab-Admin-Key</code>): thay đổi trạng thái ghi danh trong PostgreSQL và đồng bộ sang Keycloak để quan sát quyền thay đổi tức thì ở cả 3 engine.
      </p>

      <div style={{ display: 'flex', gap: 10, marginBottom: 16, flexWrap: 'wrap' }}>
        <input
          className="input"
          style={{ maxWidth: 280 }}
          type="password"
          value={adminKey}
          onChange={(e) => setAdminKey(e.target.value)}
          placeholder="Nhập LAB_ADMIN_KEY..."
        />
        <button className="btn btn-primary" onClick={loadEnrollments} disabled={loading}>
          <RefreshCw size={14} /> Tải danh sách ghi danh
        </button>
      </div>

      {statusMsg && (
        <div className={`alert ${statusMsg.type === 'success' ? 'alert-success' : 'alert-error'}`} style={{ marginBottom: 16 }}>
          {statusMsg.type === 'success' ? <CheckCircle2 size={18} /> : <AlertTriangle size={18} />}
          <span>{statusMsg.text}</span>
        </div>
      )}

      {data && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Môn học</th>
                <th>Sinh viên</th>
                <th>Trạng thái hiện tại</th>
                <th>Cập nhật lúc</th>
                <th>Thao tác nhanh</th>
              </tr>
            </thead>
            <tbody>
              {data.enrollments.map((row) => (
                <tr key={`${row.course_id}-${row.username}`}>
                  <td><code>{row.course_id}</code> — {row.course_ten}</td>
                  <td><code>{row.username}</code> ({row.ho_ten})</td>
                  <td>
                    <span className={`badge ${row.status === 'active' ? 'badge-allow' : 'badge-deny'}`}>
                      {row.status}
                    </span>
                  </td>
                  <td style={{ fontSize: 12 }}>
                    {row.updated_at ? new Date(row.updated_at).toLocaleString('vi-VN') : '-'}
                  </td>
                  <td>
                    {row.status === 'active' ? (
                      <button
                        className="btn btn-danger-outline"
                        disabled={loading}
                        onClick={() => toggleStatus(row.course_id, row.username, 'cancelled')}
                      >
                        Hủy ghi danh (cancelled)
                      </button>
                    ) : (
                      <button
                        className="btn btn-primary"
                        disabled={loading}
                        onClick={() => toggleStatus(row.course_id, row.username, 'active')}
                      >
                        Kích hoạt ghi danh (active)
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
