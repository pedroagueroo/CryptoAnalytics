import { NavLink } from 'react-router-dom';
import './Navbar.css';

export default function Navbar() {
  return (
    <nav className="navbar">
      <div className="navbar-inner">
        <div className="navbar-brand">
          <span className="brand-icon">📊</span>
          <span className="brand-text">TradingSystem</span>
          <span className="brand-tag">v2</span>
        </div>

        <div className="navbar-links">
          <NavLink to="/" className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'} end>
            <span className="nav-icon">🏠</span>
            <span>Dashboard</span>
          </NavLink>
          <NavLink to="/analysis" className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}>
            <span className="nav-icon">🧠</span>
            <span>Análisis</span>
          </NavLink>
          <NavLink to="/predictions" className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}>
            <span className="nav-icon">🔮</span>
            <span>Predicciones</span>
          </NavLink>
          <NavLink to="/reports" className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}>
            <span className="nav-icon">📋</span>
            <span>Reportes</span>
          </NavLink>
          <NavLink to="/journal" className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}>
            <span className="nav-icon">📓</span>
            <span>Journal</span>
          </NavLink>
        </div>

        <div className="navbar-status">
          <span className="status-dot online pulse"></span>
          <span className="status-text">Live</span>
        </div>
      </div>
    </nav>
  );
}
