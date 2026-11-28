import React, { useState } from 'react';
import Navbar from './components/Navbar';
import Home from './pages/Home';
import Simulation from './pages/Simulation';
import Dashboard from './pages/Dashboard';

export default function App() {
  const [activePage, setActivePage] = useState('home');

  return (
    <div className="app-container">
      <Navbar activePage={activePage} setActivePage={setActivePage} />
      <main className="main-content">
        {activePage === 'home' && <Home setActivePage={setActivePage} />}
        {activePage === 'simulation' && <Simulation />}
        {activePage === 'dashboard' && <Dashboard />}
      </main>
    </div>
  );
}
