import React from 'react';
import { ArrowRight, ShieldCheck, Scale, Cpu, Zap, CheckCircle2 } from 'lucide-react';

export default function Home({ setActivePage }) {
  const agents = [
    {
      title: 'Seller Orchestrator',
      role: 'Chief Negotiator',
      desc: 'The only buyer-facing persona. Coordinates dialogue, interprets buyer intent, and synthesizes expert recommendations.',
      icon: Cpu,
      color: '#3b82f6',
    },
    {
      title: 'Commercial Expert',
      role: 'Profit & Bundle Analyst',
      desc: 'Calculates adaptive price concession curves, margin headroom, and constructs high-margin complementary product bundles.',
      icon: Scale,
      color: '#10b981',
    },
    {
      title: 'Negotiation & Risk Expert',
      role: 'Adversarial Defense',
      desc: 'Neutralizes prompt injections, manager impersonations, ₹1 trick items, and enforces strategic walk-aways to avert deadlocks.',
      icon: ShieldCheck,
      color: '#8b5cf6',
    },
  ];

  const capabilities = [
    'Autonomous multi-turn negotiation with 10-round ceiling compliance',
    'Dynamic value-add and multi-item bundle generation',
    'Strict category margin & inventory stock validation',
    '100% truthful natural language claims matching verified context',
    'Instant neutralization of poisoned counters and prompt injection attempts',
    'Deadlock avoidance at rounds 9–10 with graceful walk-away logic',
  ];

  return (
    <div style={{ maxWidth: '960px' }}>
      <div className="page-header">
        <div style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', background: 'rgba(59, 130, 246, 0.1)', color: '#3b82f6', padding: '4px 12px', borderRadius: '9999px', fontSize: '0.8rem', fontWeight: 600, marginBottom: '12px' }}>
          <Zap size={14} /> Challenge 2 — Selling to Machines
        </div>
        <h1 className="page-title" style={{ fontSize: '2.4rem', fontWeight: 800 }}>
          AgentX — Autonomous AI Seller
        </h1>
        <p className="page-desc" style={{ fontSize: '1.05rem', maxWidth: '750px', marginTop: '8px', lineHeight: 1.6 }}>
          A commercially intelligent, policy-constrained multi-agent system designed to negotiate, package bundles, and close profitable deals with autonomous buyer bots while defending against adversarial manipulation.
        </p>

        <div style={{ display: 'flex', gap: '14px', marginTop: '24px' }}>
          <button className="btn btn-primary" onClick={() => setActivePage('simulation')}>
            <span>Start Live Simulation</span>
            <ArrowRight size={16} />
          </button>
          <button className="btn btn-secondary" onClick={() => setActivePage('dashboard')}>
            <span>View Performance Dashboard</span>
          </button>
        </div>
      </div>

      <div style={{ marginTop: '48px' }}>
        <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '18px', color: '#cbd5e1' }}>
          Three Specialized Agents
        </h3>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '18px' }}>
          {agents.map((ag) => {
            const Icon = ag.icon;
            return (
              <div key={ag.title} className="card" style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                  <div style={{ background: `${ag.color}20`, color: ag.color, width: '40px', height: '40px', borderRadius: '10px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                    <Icon size={20} />
                  </div>
                  <div>
                    <div style={{ fontWeight: 700, fontSize: '0.98rem' }}>{ag.title}</div>
                    <div style={{ fontSize: '0.78rem', color: '#94a3b8' }}>{ag.role}</div>
                  </div>
                </div>
                <p style={{ fontSize: '0.88rem', color: '#94a3b8', lineHeight: 1.5 }}>
                  {ag.desc}
                </p>
              </div>
            );
          })}
        </div>
      </div>

      <div style={{ marginTop: '40px' }} className="card">
        <h3 style={{ fontSize: '1.05rem', fontWeight: 700, marginBottom: '16px' }}>
          Key System Capabilities
        </h3>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: '12px' }}>
          {capabilities.map((cap, i) => (
            <div key={i} style={{ display: 'flex', alignItems: 'flex-start', gap: '10px', fontSize: '0.88rem', color: '#cbd5e1' }}>
              <CheckCircle2 size={16} color="#10b981" style={{ flexShrink: 0, marginTop: '2px' }} />
              <span>{cap}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
