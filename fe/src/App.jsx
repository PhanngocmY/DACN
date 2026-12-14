import React, { useCallback, useEffect, useState } from 'react';
import {
  ShieldCheck,
  LayoutDashboard,
  BookOpen,
  GraduationCap,
  ScrollText,
  Gauge,
  KeyRound,
  LogOut,
  User,
} from 'lucide-react';
import { getAppConfig, initKeycloak, keycloak } from './auth/keycloak';
import { apiRequest } from './api/client';
import LoginView from './components/LoginView';
import OverviewTab from './components/OverviewTab';
import ResourcesTab from './components/ResourcesTab';
import LogsTab from './components/LogsTab';
import BenchmarkTab from './components/BenchmarkTab';
import LabAdminTab from './components/LabAdminTab';

export default function App() {
  const { labMode } = getAppConfig();
  const [authReady, setAuthReady] = useState(false);
  const [authenticated, setAuthenticated] = useState(false);
  const [authError, setAuthError] = useState('');
  const [activeTab, setActiveTab] = useState('overview');
  const [engine, setEngine] = useState('opa');

  const [profile, setProfile] = useState(null);
  const [syllabi, setSyllabi] = useState([]);
  const [courses, setCourses] = useState([]);
  const [catalog, setCatalog] = useState({ syllabi: [], courses: [] });
  const [logs, setLogs] = useState([]);
  const [benchmarks, setBenchmarks] = useState([]);

  const handleUnauthorized = useCallback(() => {
    setAuthenticated(false);
    setAuthError('Phiên đăng nhập không hợp lệ hoặc đã hết hạn (401). Vui lòng đăng nhập lại.');
  }, []);

  const loadAllData = useCallback(async (selectedEngine) => {
    try {
      const [meRes, sylRes, crsRes, logRes, benchRes] = await Promise.all([
        apiRequest('/api/me', { engine: selectedEngine, onUnauthorized: handleUnauthorized }),
        apiRequest('/api/syllabi', { engine: selectedEngine, onUnauthorized: handleUnauthorized }),
        apiRequest('/api/courses', { engine: selectedEngine, onUnauthorized: handleUnauthorized }),
        apiRequest('/api/logs?source=app&limit=100', { engine: selectedEngine, onUnauthorized: handleUnauthorized }),
        apiRequest('/api/benchmark', { engine: selectedEngine, onUnauthorized: handleUnauthorized }),
      ]);
      setProfile(meRes);
      setSyllabi(sylRes.items || []);
      setCourses(crsRes.items || []);
      setLogs(logRes.items || []);
      setBenchmarks(benchRes.latest || []);

      if (labMode) {
        const [catRes, engRes] = await Promise.all([
          apiRequest('/api/lab/catalog', {
            engine: selectedEngine,
            onUnauthorized: handleUnauthorized,
          }),
          apiRequest('/api/lab/engine', {
            engine: selectedEngine,
            onUnauthorized: handleUnauthorized,
          }),
        ]);
        setCatalog(catRes);
        if (engRes?.engine && engRes.engine !== selectedEngine) {
          setEngine(engRes.engine);
        }
      }
    } catch (err) {
      if (err.status !== 401) {
        console.error('Error loading dashboard data:', err);
      }
    }
  }, [handleUnauthorized, labMode]);

  useEffect(() => {
    initKeycloak()
      .then((auth) => {
        setAuthenticated(Boolean(auth));
        setAuthReady(true);
      })
      .catch((err) => {
        setAuthError(`Không thể kết nối Keycloak OIDC: ${err?.message || 'kiểm tra container keycloak'}`);
        setAuthReady(true);
      });
  }, []);

  useEffect(() => {
    if (authenticated) {
      loadAllData(engine);
    }
  }, [authenticated, engine, loadAllData]);

  if (!authReady) {
    return (
      <div className="login-page">
        <div className="card" style={{ textAlign: 'center', padding: 36 }}>
          <p style={{ margin: 0, fontWeight: 600 }}>Đang khởi tạo phiên xác thực Keycloak OIDC...</p>
        </div>
      </div>
    );
  }

  if (!authenticated) {
    return <LoginView authError={authError} />;
  }

  const navItems = [
    { id: 'overview', label: 'Trang chủ', icon: LayoutDashboard },
    { id: 'syllabi', label: 'Đề cương (CTĐT)', icon: BookOpen },
    { id: 'courses', label: 'Môn học (LMS)', icon: GraduationCap },
    { id: 'logs', label: 'Nhật ký quyết định', icon: ScrollText },
    { id: 'benchmark', label: 'Độ trễ P95', icon: Gauge },
    ...(labMode ? [{ id: 'lab', label: 'Quản trị Lab', icon: KeyRound }] : []),
  ];

  const currentNav = navItems.find((n) => n.id === activeTab);
  const canSwitchEngine =
    profile?.role === 'giang_vien' || (profile?.jwt_roles || []).includes('giang_vien');

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <ShieldCheck size={20} />
          </div>
          <div>
            <h1>K6 AuthZ Lab</h1>
            <p>CTĐT · Keycloak · OPA · Cedar</p>
          </div>
        </div>

        <nav className="nav-list">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.id}
                className={`nav-btn ${activeTab === item.id ? 'active' : ''}`}
                onClick={() => setActiveTab(item.id)}
              >
                <Icon size={17} />
                {item.label}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-footer">
          <div>Realm: <code>k6-lab</code></div>
          <div style={{ marginTop: 4 }}>Chế độ: {labMode ? 'Lab Demo' : 'Standard'}</div>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-title">
            <h2>{currentNav?.label}</h2>
            <p>Hệ thống mẫu kiểm chứng phân quyền chi tiết qua Bearer JWT & Policy Enforcement Point</p>
          </div>

          <div className="topbar-controls">
            {labMode && (
              <div className="engine-box">
                <label htmlFor="engine-select">Engine (X-Auth-Engine):</label>
                <select
                  id="engine-select"
                  value={engine}
                  disabled={!canSwitchEngine}
                  title={
                    canSwitchEngine
                      ? 'Chọn engine phân quyền'
                      : 'Chỉ giảng viên mới có quyền đổi engine'
                  }
                  onChange={async (e) => {
                    if (!canSwitchEngine) return;
                    const next = e.target.value;
                    if (labMode) {
                      try {
                        await apiRequest('/api/lab/engine', {
                          method: 'POST',
                          body: { engine: next },
                          onUnauthorized: handleUnauthorized,
                        });
                      } catch (err) {
                        console.error('Error updating active engine:', err);
                        return;
                      }
                    }
                    setEngine(next);
                  }}
                >
                  <option value="opa">OPA (Rego)</option>
                  <option value="cedar">Cedar (Rust / HTTP)</option>
                  <option value="keycloak">Keycloak (UMA)</option>
                </select>
              </div>
            )}

            <a
              className="btn btn-outline"
              href={import.meta.env.VITE_MOODLE_URL || 'http://localhost:8082'}
              target="_blank"
              rel="noreferrer"
            >
              Mở Moodle LMS
            </a>

            <div className="user-pill">
              <User size={15} />
              <span>
                <strong>{profile?.username || keycloak.tokenParsed?.preferred_username}</strong>
                {profile?.khoa ? ` · Khoa ${profile.khoa}` : ''}
              </span>
            </div>

            <button
              className="btn btn-outline"
              onClick={() => keycloak.logout({ redirectUri: window.location.origin })}
            >
              <LogOut size={15} /> Đăng xuất
            </button>
          </div>
        </header>

        <main className="content">
          {activeTab === 'overview' && (
            <OverviewTab
              profile={profile}
              syllabiCount={syllabi.length}
              coursesCount={courses.length}
              logs={logs}
              benchmarks={benchmarks}
              activeEngine={engine}
              onNavigate={setActiveTab}
            />
          )}

          {activeTab === 'syllabi' && (
            <ResourcesTab
              kind="syllabus"
              title="Đề cương học phần"
              items={syllabi}
              catalog={catalog.syllabi || []}
              activeEngine={engine}
              onUnauthorized={handleUnauthorized}
              onActionCompleted={() => loadAllData(engine)}
            />
          )}

          {activeTab === 'courses' && (
            <ResourcesTab
              kind="course"
              title="Môn học LMS"
              items={courses}
              catalog={catalog.courses || []}
              activeEngine={engine}
              onUnauthorized={handleUnauthorized}
              onActionCompleted={() => loadAllData(engine)}
            />
          )}

          {activeTab === 'logs' && (
            <LogsTab
              logs={logs}
              onRefresh={() => loadAllData(engine)}
            />
          )}

          {activeTab === 'benchmark' && (
            <BenchmarkTab
              benchmarks={benchmarks}
              onRefresh={() => loadAllData(engine)}
            />
          )}

          {activeTab === 'lab' && labMode && (
            <LabAdminTab
              onUnauthorized={handleUnauthorized}
              onActionCompleted={() => loadAllData(engine)}
            />
          )}
        </main>
      </div>
    </div>
  );
}
