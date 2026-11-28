"""API and WebSocket endpoints for negotiation simulations."""
import json
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException
from typing import List, Dict, Any
from backend.schemas.api_schemas import SimulationStartRequest, SimulationSummary
from backend.services.simulation_engine import SimulationRunner
from backend.services.log_manager import LogManager

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/simulations", tags=["Simulation"])
runner = SimulationRunner()


@router.post("/run")
async def run_sync_simulation(req: SimulationStartRequest):
    """Runs a single simulation synchronously and returns transcript and outcome."""
    result = await runner.run_simulation(buyer_type=req.buyer_type, seed=req.seed or 0, delay_seconds=0.0)
    return result


@router.get("", response_model=List[SimulationSummary])
def list_past_simulations():
    """Lists past saved simulations from logs/simulations/."""
    return LogManager.list_simulations()


@router.get("/{sim_id}")
def get_simulation_details(sim_id: str):
    """Returns the transcript, events, and summary for an individual simulation."""
    data = LogManager.get_simulation(sim_id)
    if not data:
        raise HTTPException(status_code=404, detail=f"Simulation {sim_id} not found")
    return data


@router.websocket("/ws")
async def simulation_websocket(websocket: WebSocket):
    """WebSocket endpoint that streams live simulation turns, agent activity, and outcome."""
    await websocket.accept()
    try:
        # Await startup config message from frontend
        raw_msg = await websocket.receive_text()
        config = json.loads(raw_msg)
        buyer_type = config.get("buyer_type", "cooperative")
        seed = int(config.get("seed", 0))

        async def emit_to_ws(event: Dict[str, Any]):
            await websocket.send_text(json.dumps(event, ensure_ascii=False))

        # Run simulation with 0.4s delay per event for smooth visual streaming
        await runner.run_simulation(
            buyer_type=buyer_type,
            seed=seed,
            emit_event=emit_to_ws,
            delay_seconds=0.4
        )

    except WebSocketDisconnect:
        logger.info("Simulation WebSocket disconnected by client.")
    except Exception as e:
        logger.error(f"Error in simulation WebSocket: {e}", exc_info=True)
        try:
            await websocket.send_text(json.dumps({"type": "error", "error": str(e)}))
        except Exception:
            pass
    finally:
        try:
            await websocket.close()
        except Exception:
            pass
