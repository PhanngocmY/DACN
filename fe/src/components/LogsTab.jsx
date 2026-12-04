import React, { useState } from 'react';
import { RefreshCw, ScrollText } from 'lucide-react';

export default function LogsTab({ logs, onRefresh }) {
  const [filterEngine, setFilterEngine] = useState('all');
  const [filterDecision, setFilterDecision] = useState('all');
  const [filterSource, setFilterSource] = useState('all');

  const filtered = logs.filter((item) => {
    if (filterEngine !== 'all' && item.engine !== filterEngine) return false;
    if (filterDecision !== 'all' && item.decision !== filterDecision) return false;
    if (filterSource !== 'all' && item.source !== filterSource) return false;
    return true;
  });

  return (
    <div className="card">
      <div className="card-header">
        <h3><ScrollText size={18} /> Nhật ký quyết định phân quyền (IF-05 / FR-07)</h3>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
          <select className="ctrl" style={{ width: 'auto' }} value={filterEngine} onChange={(e) => setFilterEngine(e.target.value)}>
            <option value="all">Tất cả engine</option>
            <option value="opa">OPA</option>
            <option value="cedar">Cedar</option>
            <option value="keycloak">Keycloak</option>
          </select>
          <select className="ctrl" style={{ width: 'auto' }} value={filterDecision} onChange={(e) => setFilterDecision(e.target.value)}>
            <option value="all">Mọi kết quả</option>
            <option value="allow">Allow</option>
            <option value="deny">Deny</option>
          </select>
          <select className="ctrl" style={{ width: 'auto' }} value={filterSource} onChange={(e) => setFilterSource(e.target.value)}>
            <option value="all">Mọi nguồn</option>
            <option value="app">Ứng dụng (app)</option>
            <option value="runner">Runner</option>
          </select>
          <button className="btn btn-outline" onClick={onRefresh}>
            <RefreshCw size={14} /> Làm mới
          </button>
        </div>
      </div>

      <p style={{ fontSize: 13, color: '#475569', marginTop: 0 }}>
        Hiển thị <strong>{filtered.length}</strong> bản ghi từ bảng <code>decision_log</code> (PostgreSQL). Các lần lọc danh sách (<code>list_filter</code>) được tách riêng để không lẫn vào bằng chứng FR-07.
      </p>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Thời điểm</th>
              <th>Chủ thể</th>
              <th>Action</th>
              <th>Tài nguyên</th>
              <th>Kết quả</th>
              <th>Lý do (NFR-04)</th>
              <th>Engine</th>
              <th>Engine (A)</th>
              <th>Core (B)</th>
              <th>Request (C)</th>
              <th>Nguồn</th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={11} style={{ textAlign: 'center', color: '#64748b', padding: 24 }}>
                  Chưa có bản ghi nhật ký nào khớp bộ lọc.
                </td>
              </tr>
            ) : (
              filtered.map((row) => (
                <tr key={row.id}>
                  <td style={{ whiteSpace: 'nowrap', fontSize: 12 }}>
                    {row.ts ? new Date(row.ts).toLocaleString('vi-VN') : '-'}
                  </td>
                  <td><code>{row.subject}</code></td>
                  <td><code>{row.action}</code></td>
                  <td style={{ whiteSpace: 'nowrap' }}>
                    <code>{row.resource_type}:{row.resource_id}</code>
                  </td>
                  <td>
                    <span className={`badge ${row.decision === 'allow' ? 'badge-allow' : 'badge-deny'}`}>
                      {row.decision}
                    </span>
                  </td>
                  <td>{row.reason}</td>
                  <td><span className="badge badge-info">{row.engine.toUpperCase()}</span></td>
                  <td style={{ whiteSpace: 'nowrap' }}>{row.latency_ms?.toFixed(3)} ms</td>
                  <td style={{ whiteSpace: 'nowrap' }}>{row.end_to_end_ms != null ? `${row.end_to_end_ms.toFixed(3)} ms` : '-'}</td>
                  <td style={{ whiteSpace: 'nowrap' }}>{row.request_total_ms != null ? `${row.request_total_ms.toFixed(3)} ms` : '-'}</td>
                  <td><code>{row.source}</code></td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
