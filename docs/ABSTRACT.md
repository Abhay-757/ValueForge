# PROJECT ABSTRACT

**Project Title:** AgentX: Autonomous Multi-Agent AI Seller for Machine-to-Machine Commerce  
**Team Name:** Code Warrior  
**Challenge:** IIT Bombay Techfest AgentX Hackathon — Challenge 2: Selling to Machines  

### Abstract

In the emerging era of autonomous commerce, buying and selling will increasingly occur between automated software agents rather than humans. This project implements an intelligent, policy-compliant AI Seller Agent designed to negotiate autonomously with diverse buyer bots, maximize store profits, protect business margins, and close profitable deals. Built for the IIT Bombay Techfest AgentX Challenge 2, the system faces realistic buyer personalities ranging from cooperative shoppers and price-sensitive hard bargainers to manipulative bots that use prompt injections, deceptive claims, and poisoned counteroffers.

The core negotiation brain is designed as a state-machine multi-agent architecture using **LangGraph** and **Pydantic**. It coordinates three specialized cognitive agents:
1. **Seller Orchestrator**: Acts as the lead negotiator, tracking negotiation state, assessing bid compliance, and making final turn decisions.
2. **Commercial Strategy Expert**: Analyzes buyer target bids and formulates optimal price concessions and multi-item basket discounts across requested products.
3. **Negotiation & Risk Expert**: Continuously monitors incoming messages to detect and neutralize prompt injection attempts, fake competitor pressure, and poisoned line items (such as ₹1 pricing tricks, out-of-stock items, and inventory over-orders).

Crucially, the AI is never given direct, unchecked access to store data or allowed to guess prices. Instead, all data interactions occur through dedicated deterministic tools: a **Financial Calculation Tool** calculates exact margin floors mathematically, a **Catalog Service** checks live stock, and a **Policy Validator** verifies every number and statement before it is sent. This guarantees that the LLM acts purely as a reasoning brain, while deterministic code guarantees 100% policy safety.

Additionally, our commercial engine leverages smart bundling strategies. When a buyer negotiates for an individual item like headphones, the seller can strategically propose a bundle—such as headphones paired with a fast charger. This creates genuine excitement and high perceived value for the buyer, significantly increasing the probability of closing the deal while expanding overall basket value without compromising profit margins.

The agent is powered by a resilient dual-engine architecture. For high-level reasoning, it integrates with **Groq Cloud** running `openai/gpt-oss-120b` with a strict 25 requests-per-minute sliding-window rate limiter and controlled wait timing. If internet access is unavailable or rate limits are reached, the system instantly switches to a mathematically verified deterministic fallback engine, guaranteeing zero crashes, zero policy violations, and predictable execution.

What makes this seller significantly better than conventional baseline negotiators is its disciplined decision-making:
- **Target-Aware Concessions**: Replaces arbitrary price slashing with a smooth polynomial concession curve that defends profit margins in early rounds and steadily bridges towards the buyer's bid as rounds progress.
- **Immediate Deal Closure**: Automatically detects compliant bids at or above the reserve floor and closes deals immediately without risking negotiation breakdown.
- **Deadlock Elimination**: Distinguishes between feasible deals and unfeasible deadlocks. If a stubborn buyer cannot meet the store's legal reservation floor at Round 10, the seller executes a clean walk-away, preventing costly deadlock penalties.
- **Manipulation Resistance**: Strips out poisoned lines from deceptive counters and continues countering firmly on clean requested items rather than abandoning viable deals.

The system also includes a lightweight web interface built with a **FastAPI** backend and a **React + Vite** frontend, enabling users to run real-time simulations, view live chat messages, and inspect step-by-step agent thoughts.

Future enhancements will focus on online reinforcement learning to learn buyer concession patterns dynamically, cross-session memory to build buyer reputation profiles, real-time competitor price indexing for adaptive pricing, and automated inventory restocking integrations.
