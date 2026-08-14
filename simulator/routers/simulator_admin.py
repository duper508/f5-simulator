from fastapi import APIRouter, Body
from typing import Dict, Any
from simulator.models import FaultInjectionConfig, SimulatorResetResponse

router = APIRouter(tags=["Simulator Management & Testing Controls"])

@router.post("/mgmt/simulator/reset", response_model=SimulatorResetResponse)
async def reset_simulator():
    """
    Reset all Virtual Servers, Pools, Members, and Nodes back to the pristine initial fixture state.
    Essential for automated integration testing and reproducible local dev.
    """
    from simulator.main import state_store
    state_store.reset()
    state_store.fault_config = {
        "enabled": False,
        "failure_rate_pct": 0,
        "simulate_delay_ms": 0,
        "error_status_code": 500,
        "target_endpoint_pattern": None
    }
    summary = state_store.get_system_summary()
    return SimulatorResetResponse(
        status="SUCCESS",
        message="F5 Simulator state successfully reset to initial fixture baseline.",
        virtual_servers_count=summary["counts"]["virtual_servers"]["total"],
        pools_count=summary["counts"]["pools"]["total"],
        nodes_count=summary["counts"]["nodes"]["total"]
    )

@router.get("/mgmt/simulator/summary")
async def get_simulator_summary():
    """
    Return high-level telemetry and status breakdown for dashboard testing.
    """
    from simulator.main import state_store
    return state_store.get_system_summary()

@router.get("/mgmt/simulator/state")
async def dump_raw_state():
    """
    Export the full in-memory JSON state representation of the simulated F5.
    """
    from simulator.main import state_store
    return state_store.state

@router.post("/mgmt/simulator/fault-injection")
async def configure_fault_injection(config: FaultInjectionConfig):
    """
    Inject simulated network faults, delays, or HTTP error codes (e.g. 500/503/504)
    to test the client resilience and retry behavior.
    """
    from simulator.main import state_store
    state_store.fault_config = config.model_dump()
    return {
        "status": "CONFIGURED",
        "fault_configuration": state_store.fault_config
    }
