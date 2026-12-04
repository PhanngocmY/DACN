import React from 'react';
import { Gauge, RefreshCw } from 'lucide-react';

export default function BenchmarkTab({ benchmarks, onRefresh }) {
  const maxP95 = benchmarks.reduce((acc, b) => Math.max(acc, b.p95 || 0), 1);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      <div className="card">
        <div className="card-header">
          <h3><Gauge size={18} /> So sánh độ trễ P50 / P90 / P95 giữa 3 Engine (FR-08)</h3>
          <button className="btn btn-outline" onClick={onRefresh}>
            <RefreshCw size={14} /> Làm mới
          </button>
        </div>

        {benchmarks.length === 0 ? (
          <div className="alert alert-info">
            <div>
              Chưa có dữ liệu trong bảng <code>benchmark_run</code>. Hãy chạy lệnh sau trên terminal để đo chuẩn N=1000 (warm-up 100):
              <pre style={{ margin: '8px 0 0', background: '#fff', padding: 10, borderRadius: 8, overflowX: 'auto' }}>
                docker compose exec api python runner/benchmark.py
              </pre>
            </div>
          </div>
        ) : (
          <>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14, marginBottom: 20 }}>
              {benchmarks.map((b) => {
                const pct = Math.min(100, Math.round(((b.p95 || 0) / maxP95) * 100));
                return (
                  <div key={b.id} style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13 }}>
                      <strong>{b.engine.toUpperCase()}</strong>
                      <span>
                        Mốc (A) P95: <strong>{b.p95.toFixed(3)} ms</strong>
                        {b.p95_e2e != null && ` · Mốc (B) P95: ${b.p95_e2e.toFixed(3)} ms`}
                      </span>
                    </div>
                    <div className="bar-track">
                      <div className="bar-fill" style={{ width: `${pct}%` }} />
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Engine</th>
                    <th>N (Warm-up)</th>
                    <th>P50 (A)</th>
                    <th>P90 (A)</th>
                    <th>P95 (A)</th>
                    <th>P50 (B)</th>
                    <th>P90 (B)</th>
                    <th>P95 (B)</th>
                    <th>Cấu hình máy</th>
                    <th>Thời điểm đo</th>
                  </tr>
                </thead>
                <tbody>
                  {benchmarks.map((b) => (
                    <tr key={b.id}>
                      <td><span className="badge badge-info">{b.engine.toUpperCase()}</span></td>
                      <td>{b.n} ({b.warmup})</td>
                      <td>{b.p50.toFixed(3)} ms</td>
                      <td>{b.p90.toFixed(3)} ms</td>
                      <td><strong>{b.p95.toFixed(3)} ms</strong></td>
                      <td>{b.p50_e2e != null ? `${b.p50_e2e.toFixed(3)} ms` : '-'}</td>
                      <td>{b.p90_e2e != null ? `${b.p90_e2e.toFixed(3)} ms` : '-'}</td>
                      <td>{b.p95_e2e != null ? `${b.p95_e2e.toFixed(3)} ms` : '-'}</td>
                      <td style={{ fontSize: 12 }}>
                        {b.config_json?.cpu || 'Host'} ({b.config_json?.ram || 'RAM'})
                      </td>
                      <td style={{ fontSize: 12, whiteSpace: 'nowrap' }}>
                        {b.started_at ? new Date(b.started_at).toLocaleString('vi-VN') : '-'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
