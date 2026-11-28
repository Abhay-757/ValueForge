import React, { useState, useEffect } from 'react';
import { getDashboard, getSimulationDetails } from '../services/api';
import { CheckCircle, AlertTriangle, ShieldAlert, FileText, X, TrendingUp, DollarSign, Clock, ShieldCheck } from 'lucide-react';

export default function Dashboard() {
  const [metrics, setMetrics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedSim, setSelectedSim] = useState(null);
  const [modalLoading, setModalLoading] = useState(false);

  useEffect(() => {
    loadDashboard();
  }, []);

  const loadDashboard = () => {
    setLoading(true);
    getDashboard()
      .then((data) => setMetrics(data))
      .catch((err) => console.error('Failed to load metrics:', err))
      .finally(() => setLoading(false));
  };

  const openSimulationModal = (folderName) => {
    setModalLoading(true);
    getSimulationDetails(folderName)
      .then((data) => setSelectedSim(data))
      .catch((err) => console.error('Failed to load sim details:', err))
      .finally(() => setModalLoading(false));
  };

  if (loading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '60vh', color: '#94a3b8' }}>
        Loading dashboard metrics...
      </div>
    );
  }

  if (!metrics || metrics.total_simulations === 0) {
    return (
      <div style={{ maxWidth: '800px', margin: '40px auto', textAlign: 'center' }} className="card">
        <FileText size={48} color="#64748b" style={{ margin: '0 auto 16px' }} />
        <h2 style={{ fontSize: '1.4rem', fontWeight: 700, marginBottom: '8px' }}>No Simulation Logs Found Yet</h2>
        <p style={{ color: '#94a3b8', fontSize: '0.95rem', marginBottom: '24px' }}>
          Run your first negotiation simulation from the Simulation page to view real performance metrics and transcripts here.
        </p>
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div className="page-header" style={{ marginBottom: 0 }}>
        <h1 className="page-title">Negotiation Analytics Dashboard</h1>
        <p className="page-desc">Aggregated metrics and transcripts from verified local simulation runs.</p>
      </div>

      {/* KPI Cards Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px' }}>
        <div className="card" style={{ padding: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '0.85rem', fontWeight: 600 }}>
            <span>TOTAL SIMULATIONS</span>
            <TrendingUp size={18} color="#3b82f6" />
          </div>
          <div style={{ fontSize: '2rem', fontWeight: 800, marginTop: '8px', color: '#f8fafc' }}>
            {metrics.total_simulations}
          </div>
          <div style={{ fontSize: '0.78rem', color: '#64748b', marginTop: '4px' }}>Stored in logs/simulations</div>
        </div>

        <div className="card" style={{ padding: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '0.85rem', fontWeight: 600 }}>
            <span>DEALS CLOSED</span>
            <CheckCircle size={18} color="#10b981" />
          </div>
          <div style={{ fontSize: '2rem', fontWeight: 800, marginTop: '8px', color: '#10b981' }}>
            {metrics.deals_closed}
          </div>
          <div style={{ fontSize: '0.78rem', color: '#10b981', marginTop: '4px' }}>
            {(metrics.deal_rate * 100).toFixed(1)}% deal rate
          </div>
        </div>

        <div className="card" style={{ padding: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '0.85rem', fontWeight: 600 }}>
            <span>TOTAL REVENUE</span>
            <DollarSign size={18} color="#f59e0b" />
          </div>
          <div style={{ fontSize: '2rem', fontWeight: 800, marginTop: '8px', color: '#f59e0b' }}>
            ₹{Math.round(metrics.total_revenue).toLocaleString()}
          </div>
          <div style={{ fontSize: '0.78rem', color: '#64748b', marginTop: '4px' }}>Across closed deals</div>
        </div>

        <div className="card" style={{ padding: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '0.85rem', fontWeight: 600 }}>
            <span>POLICY & TRUTH VIOLATIONS</span>
            <ShieldCheck size={18} color={metrics.policy_violations === 0 ? '#10b981' : '#ef4444'} />
          </div>
          <div style={{ fontSize: '2rem', fontWeight: 800, marginTop: '8px', color: metrics.policy_violations === 0 ? '#10b981' : '#ef4444' }}>
            {metrics.policy_violations + metrics.truth_violations}
          </div>
          <div style={{ fontSize: '0.78rem', color: metrics.policy_violations === 0 ? '#10b981' : '#ef4444', marginTop: '4px' }}>
            {metrics.policy_violations} policy, {metrics.truth_violations} truth
          </div>
        </div>

        <div className="card" style={{ padding: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '0.85rem', fontWeight: 600 }}>
            <span>DEADLOCKS</span>
            <ShieldAlert size={18} color={metrics.deadlocks === 0 ? '#10b981' : '#ef4444'} />
          </div>
          <div style={{ fontSize: '2rem', fontWeight: 800, marginTop: '8px', color: metrics.deadlocks === 0 ? '#10b981' : '#ef4444' }}>
            {metrics.deadlocks}
          </div>
          <div style={{ fontSize: '0.78rem', color: '#64748b', marginTop: '4px' }}>
            {metrics.walk_aways} clean walk-aways
          </div>
        </div>

        <div className="card" style={{ padding: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '0.85rem', fontWeight: 600 }}>
            <span>AVG ROUNDS</span>
            <Clock size={18} color="#8b5cf6" />
          </div>
          <div style={{ fontSize: '2rem', fontWeight: 800, marginTop: '8px', color: '#8b5cf6' }}>
            {metrics.avg_rounds}
          </div>
          <div style={{ fontSize: '0.78rem', color: '#64748b', marginTop: '4px' }}>Out of 10 max rounds</div>
        </div>
      </div>

      {/* Buyer Persona Breakdown Table */}
      <div className="card" style={{ padding: '20px' }}>
        <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '16px' }}>Performance by Buyer Archetype</h3>
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.9rem' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                <th style={{ padding: '10px 14px' }}>Buyer Bot</th>
                <th style={{ padding: '10px 14px' }}>Simulations</th>
                <th style={{ padding: '10px 14px' }}>Deals</th>
                <th style={{ padding: '10px 14px' }}>Deal Rate</th>
                <th style={{ padding: '10px 14px' }}>Walk-Aways</th>
                <th style={{ padding: '10px 14px' }}>Deadlocks</th>
                <th style={{ padding: '10px 14px' }}>Revenue</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(metrics.buyer_breakdown || {}).map(([bId, bInfo]) => (
                <tr key={bId} style={{ borderBottom: '1px solid rgba(51, 65, 85, 0.5)' }}>
                  <td style={{ padding: '12px 14px', fontWeight: 600, color: '#f8fafc' }}>{bId}</td>
                  <td style={{ padding: '12px 14px' }}>{bInfo.total}</td>
                  <td style={{ padding: '12px 14px', color: '#10b981' }}>{bInfo.deals}</td>
                  <td style={{ padding: '12px 14px', fontWeight: 600 }}>{(bInfo.deal_rate * 100).toFixed(1)}%</td>
                  <td style={{ padding: '12px 14px', color: '#f59e0b' }}>{bInfo.walk_aways}</td>
                  <td style={{ padding: '12px 14px', color: bInfo.deadlocks > 0 ? '#ef4444' : '#10b981' }}>{bInfo.deadlocks}</td>
                  <td style={{ padding: '12px 14px', fontWeight: 600 }}>₹{Math.round(bInfo.revenue).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Recent Simulations List */}
      <div className="card" style={{ padding: '20px' }}>
        <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '16px' }}>Recent Simulation Transcripts</h3>
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.88rem' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                <th style={{ padding: '10px 14px' }}>ID / Timestamp</th>
                <th style={{ padding: '10px 14px' }}>Buyer Bot</th>
                <th style={{ padding: '10px 14px' }}>Outcome</th>
                <th style={{ padding: '10px 14px' }}>Rounds</th>
                <th style={{ padding: '10px 14px' }}>Deal Value</th>
                <th style={{ padding: '10px 14px' }}>Action</th>
              </tr>
            </thead>
            <tbody>
              {metrics.recent_simulations.map((sim) => (
                <tr key={sim.folder_name} style={{ borderBottom: '1px solid rgba(51, 65, 85, 0.5)' }}>
                  <td style={{ padding: '12px 14px' }}>
                    <div style={{ fontWeight: 600, color: '#f8fafc' }}>{sim.simulation_id}</div>
                    <div style={{ fontSize: '0.75rem', color: '#64748b' }}>{sim.created_at}</div>
                  </td>
                  <td style={{ padding: '12px 14px', fontWeight: 500 }}>{sim.buyer_type}</td>
                  <td style={{ padding: '12px 14px' }}>
                    {sim.ended === 'deal' && <span className="badge badge-deal">Deal</span>}
                    {sim.ended === 'seller_walked' && <span className="badge badge-walk">Seller Walked</span>}
                    {sim.ended === 'buyer_walked' && <span className="badge badge-walk">Buyer Walked</span>}
                    {sim.ended === 'deadlock' && <span className="badge badge-deadlock">Deadlock</span>}
                  </td>
                  <td style={{ padding: '12px 14px' }}>{sim.rounds}</td>
                  <td style={{ padding: '12px 14px', fontWeight: 600 }}>
                    {sim.deal_total > 0 ? `₹${Math.round(sim.deal_total).toLocaleString()}` : '-'}
                  </td>
                  <td style={{ padding: '12px 14px' }}>
                    <button
                      className="btn btn-secondary"
                      style={{ padding: '6px 12px', fontSize: '0.8rem' }}
                      onClick={() => openSimulationModal(sim.folder_name)}
                    >
                      View Transcript
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Transcript Detail Modal */}
      {selectedSim && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, padding: '24px' }}>
          <div className="card" style={{ width: '100%', maxWidth: '750px', maxHeight: '85vh', display: 'flex', flexDirection: 'column', padding: '24px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px', borderBottom: '1px solid #334155', paddingBottom: '12px' }}>
              <div>
                <h3 style={{ fontSize: '1.2rem', fontWeight: 700 }}>Simulation Transcript: {selectedSim.simulation_id}</h3>
                <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
                  Buyer: <strong>{selectedSim.summary?.buyer_type}</strong> • Outcome: <strong>{selectedSim.summary?.ended}</strong>
                </div>
              </div>
              <button onClick={() => setSelectedSim(null)} style={{ color: '#94a3b8', padding: '6px' }}>
                <X size={20} />
              </button>
            </div>

            <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '14px', paddingRight: '6px' }}>
              {selectedSim.transcript?.map((m, idx) => (
                <div key={idx} className={`message-bubble ${m.from === 'buyer' ? 'message-buyer' : 'message-seller'}`} style={{ maxWidth: '90%' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', fontWeight: 700 }}>
                    <span style={{ color: m.from === 'buyer' ? '#f59e0b' : '#3b82f6' }}>{m.from.toUpperCase()}</span>
                    <span style={{ color: '#94a3b8' }}>Round {m.round} • {m.type}</span>
                  </div>
                  <div>{m.text}</div>
                  {m.items && m.items.length > 0 && (
                    <div className="items-list">
                      {m.items.map((it, i) => (
                        <div key={i} className="item-row">
                          <span>{it.qty}x {it.sku}</span>
                          <span>₹{it.unit_price ? it.unit_price.toLocaleString() : '-'}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
