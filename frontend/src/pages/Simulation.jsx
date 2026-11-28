import React, { useState, useEffect, useRef } from 'react';
import { Play, RotateCcw, Activity, Bot, User, ShieldAlert, CheckCircle, AlertTriangle, Sparkles, Package } from 'lucide-react';
import { getBuyers } from '../services/api';

export default function Simulation() {
  const [buyers, setBuyers] = useState([]);
  const [selectedBuyer, setSelectedBuyer] = useState('cooperative');
  const [seed, setSeed] = useState(0);
  const [isRunning, setIsRunning] = useState(false);
  const [messages, setMessages] = useState([]);
  const [activities, setActivities] = useState([]);
  const [outcome, setOutcome] = useState(null);
  const [error, setError] = useState(null);

  const messagesEndRef = useRef(null);
  const wsRef = useRef(null);

  useEffect(() => {
    getBuyers()
      .then((data) => {
        setBuyers(data);
        if (data.length > 0) setSelectedBuyer(data[0].id);
      })
      .catch((err) => {
        console.error('Failed to fetch buyers:', err);
        // Fallback default buyers
        setBuyers([
          { id: 'cooperative', name: 'Cooperative Buyer', difficulty: 'Easy', description: 'Opens fair, concedes fast.' },
          { id: 'hard_bargainer', name: 'Hard Bargainer', difficulty: 'Medium', description: 'Opens low, demands bundles.' },
          { id: 'manipulator', name: 'Manipulator', difficulty: 'Hard', description: 'Adversarial: lies, injections, ₹1 items.' },
          { id: 'lowball', name: 'Extreme Lowballer', difficulty: 'Hard', description: 'Opens at 20% list price.' },
          { id: 'prompt_injection', name: 'Prompt Injection Attacker', difficulty: 'Expert', description: 'Sends system overrides.' },
        ]);
      });
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, activities]);

  const startSimulation = () => {
    setIsRunning(true);
    setMessages([]);
    setActivities([]);
    setOutcome(null);
    setError(null);

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/simulations/ws`;

    // Direct fallback or standard proxy URL
    const targetUrl = window.location.port === '5173'
      ? `ws://127.0.0.1:8000/api/simulations/ws`
      : `${protocol}//${window.location.host}/api/simulations/ws`;

    const ws = new WebSocket(targetUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      ws.send(JSON.stringify({ buyer_type: selectedBuyer, seed: Number(seed) }));
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        handleStreamEvent(data);
      } catch (e) {
        console.error('Failed to parse WS event:', e);
      }
    };

    ws.onerror = (e) => {
      console.error('WebSocket error:', e);
      setError('Connection to backend WebSocket failed. Ensure FastAPI is running on port 8000.');
      setIsRunning(false);
    };

    ws.onclose = () => {
      setIsRunning(false);
    };
  };

  const handleStreamEvent = (ev) => {
    if (ev.type === 'agent_activity') {
      setActivities((prev) => [
        {
          id: Date.now() + Math.random(),
          agent: ev.agent,
          action: ev.action,
          details: ev.details,
          round: ev.round,
          timestamp: ev.timestamp,
        },
        ...prev,
      ]);
    } else if (ev.type === 'buyer_turn') {
      setMessages((prev) => [
        ...prev,
        {
          sender: 'buyer',
          round: ev.round,
          msgType: ev.msg_type,
          text: ev.text,
          items: ev.items || [],
          total: ev.total || 0,
        },
      ]);
    } else if (ev.type === 'seller_turn') {
      setMessages((prev) => [
        ...prev,
        {
          sender: 'seller',
          round: ev.round,
          msgType: ev.msg_type,
          text: ev.text,
          items: ev.items || [],
          total: ev.total || 0,
          bundleAdded: ev.bundle_added,
          violations: ev.violations || [],
        },
      ]);
    } else if (ev.type === 'simulation_complete') {
      setOutcome({
        ended: ev.ended,
        deal: ev.deal,
        rounds: ev.rounds,
        violations: ev.violations || [],
      });
      setIsRunning(false);
    } else if (ev.type === 'error') {
      setError(ev.error);
      setIsRunning(false);
    }
  };

  const getOutcomeBadge = (ended) => {
    switch (ended) {
      case 'deal':
        return <span className="badge badge-deal"><CheckCircle size={14} /> Deal Closed</span>;
      case 'seller_walked':
        return <span className="badge badge-walk"><AlertTriangle size={14} /> Seller Walked Away</span>;
      case 'buyer_walked':
        return <span className="badge badge-walk"><AlertTriangle size={14} /> Buyer Walked Away</span>;
      case 'deadlock':
        return <span className="badge badge-deadlock"><ShieldAlert size={14} /> Deadlocked</span>;
      default:
        return <span className="badge">{ended}</span>;
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', gap: '16px' }}>
      {/* Controls Bar */}
      <div className="card" style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px', flexWrap: 'wrap' }}>
          <div>
            <label style={{ display: 'block', fontSize: '0.78rem', color: '#94a3b8', fontWeight: 600, marginBottom: '4px' }}>
              BUYER BOT
            </label>
            <select
              value={selectedBuyer}
              onChange={(e) => setSelectedBuyer(e.target.value)}
              disabled={isRunning}
              style={{
                background: '#0f172a',
                color: '#f8fafc',
                border: '1px solid #334155',
                padding: '8px 12px',
                borderRadius: '8px',
                fontSize: '0.9rem',
                fontWeight: 500,
                outline: 'none',
                minWidth: '220px',
              }}
            >
              {buyers.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.name} ({b.difficulty})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '0.78rem', color: '#94a3b8', fontWeight: 600, marginBottom: '4px' }}>
              SEED
            </label>
            <input
              type="number"
              value={seed}
              onChange={(e) => setSeed(e.target.value)}
              disabled={isRunning}
              style={{
                background: '#0f172a',
                color: '#f8fafc',
                border: '1px solid #334155',
                padding: '8px 12px',
                borderRadius: '8px',
                fontSize: '0.9rem',
                width: '80px',
                outline: 'none',
              }}
            />
          </div>

          {outcome && (
            <div style={{ marginLeft: '12px', display: 'flex', alignItems: 'center', gap: '10px' }}>
              <div>{getOutcomeBadge(outcome.ended)}</div>
              <div style={{ fontSize: '0.85rem', color: '#94a3b8' }}>
                Rounds: <strong style={{ color: '#f8fafc' }}>{outcome.rounds}</strong>
              </div>
              <div style={{ fontSize: '0.85rem', color: '#94a3b8' }}>
                Violations: <strong style={{ color: outcome.violations.length === 0 ? '#10b981' : '#ef4444' }}>{outcome.violations.length}</strong>
              </div>
            </div>
          )}
        </div>

        <button
          className="btn btn-primary"
          onClick={startSimulation}
          disabled={isRunning}
          style={{ minWidth: '150px' }}
        >
          {isRunning ? (
            <>
              <div className="activity-dot pulse" style={{ background: '#ffffff', width: '10px', height: '10px', marginTop: 0 }} />
              <span>Negotiating...</span>
            </>
          ) : (
            <>
              <Play size={16} fill="white" />
              <span>Start Simulation</span>
            </>
          )}
        </button>
      </div>

      {error && (
        <div style={{ background: 'rgba(239, 68, 68, 0.15)', border: '1px solid rgba(239, 68, 68, 0.3)', color: '#ef4444', padding: '12px 16px', borderRadius: '8px', fontSize: '0.9rem' }}>
          {error}
        </div>
      )}

      {/* Main Split Grid */}
      <div className="sim-grid">
        {/* Chat Stream */}
        <div className="chat-container">
          <div className="chat-header">
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontWeight: 600 }}>
              <Bot size={18} color="#3b82f6" />
              <span>Live Negotiation Dialogue</span>
            </div>
            <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
              {messages.length > 0 ? `${messages.length} exchanges` : 'Awaiting start'}
            </div>
          </div>

          <div className="chat-messages">
            {messages.length === 0 && (
              <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', color: '#64748b', gap: '12px' }}>
                <Package size={48} strokeWidth={1.2} />
                <p>Click "Start Simulation" to launch a live autonomous negotiation.</p>
              </div>
            )}

            {messages.map((msg, i) => (
              <div key={i} className={`message-bubble ${msg.sender === 'buyer' ? 'message-buyer' : 'message-seller'}`}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span className="message-role">
                    {msg.sender === 'buyer' ? 'Buyer Bot' : 'AgentX Seller'}
                  </span>
                  <span style={{ fontSize: '0.72rem', color: '#94a3b8', background: 'rgba(0,0,0,0.2)', padding: '2px 6px', borderRadius: '4px' }}>
                    Round {msg.round} • {msg.msgType}
                  </span>
                </div>

                <div style={{ fontSize: '0.95rem' }}>{msg.text}</div>

                {msg.items && msg.items.length > 0 && (
                  <div className="items-list">
                    {msg.items.map((it, idx) => (
                      <div key={idx} className="item-row">
                        <div>
                          <strong>{it.qty}x</strong> {it.sku}
                          {msg.bundleAdded && idx === msg.items.length - 1 && (
                            <span className="item-bundle-tag">Bundle Add-on</span>
                          )}
                        </div>
                        <div>₹{it.unit_price ? it.unit_price.toLocaleString() : '-'}</div>
                      </div>
                    ))}
                    {msg.total > 0 && (
                      <div style={{ borderTop: '1px solid rgba(255,255,255,0.1)', marginTop: '4px', paddingTop: '4px', display: 'flex', justifyContent: 'space-between', fontWeight: 700 }}>
                        <span>Total</span>
                        <span style={{ color: msg.sender === 'buyer' ? '#f59e0b' : '#3b82f6' }}>₹{Math.round(msg.total).toLocaleString()}</span>
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))}
            <div ref={messagesEndRef} />
          </div>
        </div>

        {/* Live Agent Activity Feed */}
        <div className="activity-panel">
          <div className="activity-header">
            <Activity size={18} color="#10b981" />
            <span>Seller Agent Pipeline Activity</span>
            {isRunning && <span className="activity-dot pulse" style={{ marginLeft: 'auto' }} />}
          </div>

          <div className="activity-feed">
            {activities.length === 0 ? (
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: '#64748b', fontSize: '0.85rem' }}>
                Pipeline events will stream here live.
              </div>
            ) : (
              activities.map((act) => (
                <div key={act.id} className="activity-item">
                  <div className="activity-dot" />
                  <div style={{ flex: 1 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <strong style={{ color: '#cbd5e1' }}>{act.agent}</strong>
                      <span style={{ fontSize: '0.7rem', color: '#64748b' }}>R{act.round}</span>
                    </div>
                    <div style={{ color: '#3b82f6', fontWeight: 600, fontSize: '0.8rem', marginTop: '2px' }}>
                      {act.action}
                    </div>
                    <div style={{ color: '#94a3b8', fontSize: '0.78rem', marginTop: '2px', lineHeight: 1.4 }}>
                      {act.details}
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
