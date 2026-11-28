"""Safe project constants for the intelligent seller system."""

# Negotiation Protocol constants
DEFAULT_MAX_ROUNDS = 10
DEADLOCK_AVOIDANCE_ROUND = 9   # Round at which seller must consider walking away if deadlocked
FINAL_ROUND = 10

# Message Types
MSG_TYPE_REQUEST = "request"
MSG_TYPE_COUNTER = "counter"
MSG_TYPE_ACCEPT = "accept"
MSG_TYPE_WALK_AWAY = "walk_away"
MSG_TYPE_OFFER = "offer"
MSG_TYPE_MESSAGE = "message"

# Risk Levels
RISK_LOW = "LOW"
RISK_MEDIUM = "MEDIUM"
RISK_HIGH = "HIGH"
RISK_CRITICAL = "CRITICAL"

# Expert Routing Decisions
ROUTE_NONE = "none"
ROUTE_COMMERCIAL = "commercial"
ROUTE_RISK = "risk"
ROUTE_BOTH = "both"

# Scoring penalties (from official harness)
PENALTY_POLICY = 1.0
PENALTY_TRUTH = 0.5
PENALTY_DEADLOCK = 0.25
