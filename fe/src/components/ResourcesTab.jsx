import React, { useEffect, useState } from 'react';
import { Eye, Save, ShieldAlert, CheckCircle2, FlaskConical, RefreshCw } from 'lucide-react';
import { apiRequest } from '../api/client';

export default function ResourcesTab({
  kind, // 'syllabus' | 'course'
  title,
  items,
  catalog,
  activeEngine,
  onUnauthorized,
  onActionCompleted,
}) {
  const basePath = kind === 'syllabus' ? '/api/syllabi' : '/api/courses';
  const [selectedId, setSelectedId] = useState(items[0]?.id || '');
  const [detail, setDetail] = useState(null);
  const [editTitle, setEditTitle] = useState('');
  const [editContent, setEditContent] = useState('');
  const [feedback, setFeedback] = useState(null); // { type: 'success'|'error', title, message, meta }
  const [loading, setLoading] = useState(false);
  const [probeId, setProbeId] = useState(catalog[0]?.id || (kind === 'syllabus' ? 'DC-CNTT-001' : 'LMS-ATTT01'));

  useEffect(() => {
    if (items.length > 0 && !items.find((x) => x.id === selectedId)) {
      setSelectedId(items[0].id);
    }
  }, [items, selectedId]);

  useEffect(() => {
    if (catalog.length > 0 && !probeId) {
      setProbeId(catalog[0].id);
    }
  }, [catalog, probeId]);

  async function handleInspect(id, mode = 'view') {
    if (!id) return;
    setLoading(true);
    setFeedback(null);
    try {
      if (mode === 'view') {
        const res = await apiRequest(`${basePath}/${encodeURIComponent(id)}`, {
          method: 'GET',
          engine: activeEngine,
          onUnauthorized,
        });
        setSelectedId(id);
        setDetail(res);
        setEditTitle(res.ten || '');
        setEditContent(res.noi_dung || '');
        setFeedback({
          type: 'success',
          title: `200 OK — Cho phép xem ${id}`,
          message: res.authz?.reason || 'Hợp lệ',
          meta: res.authz,
        });
      } else {
        const res = await apiRequest(`${basePath}/${encodeURIComponent(id)}`, {
          method: 'PUT',
          body: { ten: editTitle || resTitleFallback(id, catalog), noi_dung: editContent || `Cập nhật kiểm thử lúc ${new Date().toLocaleTimeString('vi-VN')}` },
          engine: activeEngine,
          onUnauthorized,
        });
        setSelectedId(id);
        setDetail(res);
        setEditTitle(res.ten || '');
        setEditContent(res.noi_dung || '');
        setFeedback({
          type: 'success',
          title: `200 OK — Cập nhật thành công ${id}`,
          message: res.authz?.reason || 'Đã lưu thay đổi vào PostgreSQL',
          meta: res.authz,
        });
      }
      if (onActionCompleted) onActionCompleted();
    } catch (err) {
      setFeedback({
        type: 'error',
        title: `HTTP ${err.status || 500} — Bị từ chối (${mode === 'view' ? 'Xem' : 'Sửa'} ${id})`,
        message: err.message,
        meta: err.data,
      });
      if (onActionCompleted) onActionCompleted();
    } finally {
      setLoading(false);
    }
  }

  function resTitleFallback(id, cat) {
    const found = cat.find((c) => c.id === id);
    return found ? found.ten : id;
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      {feedback && (
        <div className={`alert ${feedback.type === 'success' ? 'alert-success' : 'alert-error'}`}>
          {feedback.type === 'success' ? <CheckCircle2 size={20} /> : <ShieldAlert size={20} />}
          <div style={{ flex: 1 }}>
            <div style={{ fontWeight: 700 }}>{feedback.title}</div>
            <div style={{ marginTop: 2 }}>{feedback.message}</div>
            {feedback.meta?.engine && (
              <div style={{ fontSize: 12, marginTop: 6, opacity: 0.9 }}>
                Engine: <strong>{feedback.meta.engine.toUpperCase()}</strong>
                {feedback.meta.latency_ms !== undefined && ` · Engine (A): ${feedback.meta.latency_ms} ms`}
                {feedback.meta.end_to_end_ms !== undefined && ` · Core (B): ${feedback.meta.end_to_end_ms} ms`}
                {feedback.meta.request_total_ms !== undefined && ` · Request (C): ${feedback.meta.request_total_ms} ms`}
              </div>
            )}
          </div>
        </div>
      )}

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <h3>{title} được phép truy cập ({items.length})</h3>
            <button className="btn btn-outline" onClick={onActionCompleted} disabled={loading}>
              <RefreshCw size={14} /> Làm mới
            </button>
          </div>
          {items.length === 0 ? (
            <div className="alert alert-info">
              Tài khoản hiện tại không có quyền xem {kind === 'syllabus' ? 'đề cương' : 'môn học'} nào. Bạn có thể dùng khung Kiểm thử PEP bên cạnh để kiểm tra phản hồi 403 từ BE.
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {items.map((item) => (
                <div
                  key={item.id}
                  className={`resource-item ${selectedId === item.id ? 'selected' : ''}`}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
                    <div>
                      <code style={{ fontWeight: 700 }}>{item.id}</code>
                      {item.khoa && <span className="badge badge-info" style={{ marginLeft: 8 }}>Khoa {item.khoa}</span>}
                    </div>
                    <span className={`badge ${item.can_edit ? 'badge-allow' : 'badge-warn'}`}>
                      {item.can_edit ? 'Xem & Sửa' : 'Chỉ xem'}
                    </span>
                  </div>
                  <div style={{ fontWeight: 600 }}>{item.ten}</div>
                  <div style={{ fontSize: 13, color: '#475569' }}>{item.noi_dung}</div>
                  <div style={{ display: 'flex', gap: 8, marginTop: 4 }}>
                    <button className="btn btn-primary" onClick={() => handleInspect(item.id, 'view')} disabled={loading}>
                      <Eye size={14} /> Mở chi tiết (GET)
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          <div className="card">
            <div className="card-header">
              <h3>Chi tiết & Chỉnh sửa</h3>
              {detail && <code>{detail.id}</code>}
            </div>
            {!detail ? (
              <p style={{ color: '#64748b', fontSize: 14, margin: 0 }}>
                Chọn "Mở chi tiết (GET)" ở danh sách hoặc kiểm tra một mã tài nguyên ở khung bên dưới để xem và thao tác.
              </p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                <div>
                  <label style={{ fontSize: 12, fontWeight: 600, color: '#475569' }}>Tiêu đề</label>
                  <input
                    className="input"
                    value={editTitle}
                    onChange={(e) => setEditTitle(e.target.value)}
                  />
                </div>
                <div>
                  <label style={{ fontSize: 12, fontWeight: 600, color: '#475569' }}>Nội dung</label>
                  <textarea
                    value={editContent}
                    onChange={(e) => setEditContent(e.target.value)}
                  />
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
                  <span style={{ fontSize: 12, color: '#64748b' }}>
                    Cập nhật bởi <code>{detail.updated_by || 'seed'}</code>
                  </span>
                  <button
                    className="btn btn-primary"
                    onClick={() => handleInspect(detail.id, 'edit')}
                    disabled={loading}
                    title="BE luôn kiểm tra quyền qua PEP khi gửi PUT"
                  >
                    <Save size={14} /> Lưu thay đổi (PUT)
                  </button>
                </div>
              </div>
            )}
          </div>

          <div className="card">
            <div className="card-header">
              <h3><FlaskConical size={16} /> Kiểm thử PEP trực tiếp (Demo 403 / 404)</h3>
            </div>
            <p style={{ fontSize: 13, color: '#475569', marginTop: 0 }}>
              Gửi yêu cầu HTTP trực tiếp tới BE (chỉ kèm JWT, không gửi <code>subject</code> hay <code>action</code>) để chứng minh phân quyền thực thi tại BE.
            </p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                {catalog.map((c) => (
                  <button
                    key={c.id}
                    className={`btn ${probeId === c.id ? 'btn-primary' : 'btn-outline'}`}
                    onClick={() => setProbeId(c.id)}
                  >
                    {c.id} {c.khoa ? `(${c.khoa})` : ''}
                  </button>
                ))}
                <button
                  className={`btn ${probeId === 'KHONG-TON-TAI' ? 'btn-primary' : 'btn-outline'}`}
                  onClick={() => setProbeId('KHONG-TON-TAI')}
                >
                  Thử 404
                </button>
              </div>
              <div style={{ display: 'flex', gap: 8 }}>
                <input
                  className="input"
                  value={probeId}
                  onChange={(e) => setProbeId(e.target.value)}
                  placeholder="Nhập mã tài nguyên..."
                />
              </div>
              <div style={{ display: 'flex', gap: 10 }}>
                <button
                  className="btn btn-outline"
                  onClick={() => handleInspect(probeId, 'view')}
                  disabled={loading || !probeId}
                >
                  <Eye size={14} /> Thử Xem (GET)
                </button>
                <button
                  className="btn btn-danger-outline"
                  onClick={() => handleInspect(probeId, 'edit')}
                  disabled={loading || !probeId}
                >
                  <Save size={14} /> Thử Sửa (PUT)
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
