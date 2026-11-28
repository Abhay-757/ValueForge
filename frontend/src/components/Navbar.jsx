import React from 'react';
import { Bot, MessageSquareText, LayoutDashboard, Sparkles } from 'lucide-react';

export default function Navbar({ activePage, setActivePage }) {
  const navItems = [
    { id: 'home', label: 'Home', icon: Sparkles },
    { id: 'simulation', label: 'Simulation', icon: MessageSquareText },
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  ];

  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-icon">
          <Bot size={22} />
        </div>
        <div>
          <div className="brand-title">AgentX</div>
          <div className="brand-subtitle">AI Seller Agent</div>
        </div>
      </div>

      <nav className="nav-links">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activePage === item.id;
          return (
            <button
              key={item.id}
              className={`nav-item ${isActive ? 'active' : ''}`}
              onClick={() => setActivePage(item.id)}
            >
              <Icon size={18} />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="sidebar-footer">
        <div>IIT Bombay Techfest</div>
        <div style={{ color: '#475569', fontSize: '0.72rem' }}>Challenge 2: Selling to Machines</div>
      </div>
    </aside>
  );
}
