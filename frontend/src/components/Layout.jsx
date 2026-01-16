import { NavLink } from 'react-router-dom'
import './Layout.css'

function Layout({ children, onLogout }) {
  return (
    <div className="layout">
      {/* Sidebar */}
      <aside className="sidebar">
        <div className="sidebar-header">
          <h1 className="logo">
            <span className="logo-icon">👤</span>
            Face DB
          </h1>
        </div>
        
        <nav className="sidebar-nav">
          <NavLink to="/" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`} end>
            <span className="nav-icon">📊</span>
            ダッシュボード
          </NavLink>
          <NavLink to="/videos" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            <span className="nav-icon">🎬</span>
            動画一覧
          </NavLink>
          <NavLink to="/persons" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            <span className="nav-icon">👥</span>
            人物一覧
          </NavLink>
          <NavLink to="/search" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            <span className="nav-icon">🔍</span>
            画像検索
          </NavLink>
          <NavLink to="/merge" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            <span className="nav-icon">🔗</span>
            人物統合
          </NavLink>
          <NavLink to="/deepfacelab" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            <span className="nav-icon">🎭</span>
            DeepFaceLab
          </NavLink>
        </nav>
        
        <div className="sidebar-footer">
          <button className="btn btn-secondary logout-btn" onClick={onLogout}>
            <span>🚪</span>
            ログアウト
          </button>
        </div>
      </aside>
      
      {/* Main Content */}
      <main className="main-content">
        {children}
      </main>
    </div>
  )
}

export default Layout
