import { NavLink, Navigate, Route, Routes } from 'react-router-dom'
import { Historical } from './pages/Historical'
import { Trends } from './pages/Trends'
import { Map } from './pages/Map'
import { Admin } from './pages/Admin'
function App() {

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <h1 className="title">Transit Operations Dashboard</h1>
          <p className="subtitle">Toronto network monitoring and scheduling</p>
        </div>
        <nav className="nav" aria-label="Primary">
          <NavLink to="/historical" className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}>
            Historical Data
          </NavLink>
          <NavLink to="/trends" className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}>
            Trends & Predictions
          </NavLink>
          <NavLink to="/map" className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}>
            Schedules & Live Map
          </NavLink>
          <NavLink to="/admin" className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}>
            Admin Adjustments
          </NavLink>
        </nav>
      </header>

      <main className="content">
        <Routes>
          <Route path="/" element={<Navigate to="/historical" replace />} />
          <Route path="/historical" element={<Historical />} />
          <Route path="/trends" element={<Trends />} />
          <Route path="/map" element={<Map />} />
          <Route path="/admin" element={<Admin />} />
        </Routes>
      </main>
    </div>
  )
  //return webpage
}

export default App
