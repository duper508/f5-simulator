from fastapi import APIRouter, HTTPException, Body
from typing import Dict, Any

router = APIRouter(tags=["Nodes"])

@router.get("/mgmt/tm/ltm/node")
async def list_nodes():
    """
    List all backend nodes.
    """
    from simulator.main import state_store
    items = state_store.list_nodes()
    return {
        "kind": "tm:ltm:node:nodecollectionstate",
        "selfLink": "https://localhost/mgmt/tm/ltm/node?ver=17.1.1.1",
        "items": items
    }

@router.get("/mgmt/tm/ltm/node/{node_name}")
async def get_node(node_name: str):
    """
    Get a single node by name or ~Common~node_name.
    """
    from simulator.main import state_store
    partition = "Common"
    clean_name = node_name
    if node_name.startswith("~"):
        parts = node_name.strip("~").split("~")
        if len(parts) >= 2:
            partition = parts[0]
            clean_name = parts[1]

    node = state_store.get_node(clean_name, partition)
    if not node:
        raise HTTPException(
            status_code=404,
            detail={"code": 404, "message": f"Node '{node_name}' not found."}
        )
    return node

@router.patch("/mgmt/tm/ltm/node/{node_name}")
@router.put("/mgmt/tm/ltm/node/{node_name}")
async def update_node(node_name: str, update_data: Dict[str, Any] = Body(...)):
    """
    Update global node state (e.g. session: user-disabled to disable across all pools).
    """
    from simulator.main import state_store
    partition = "Common"
    clean_name = node_name
    if node_name.startswith("~"):
        parts = node_name.strip("~").split("~")
        if len(parts) >= 2:
            partition = parts[0]
            clean_name = parts[1]

    updated = state_store.update_node(clean_name, update_data, partition)
    if not updated:
        raise HTTPException(
            status_code=404,
            detail={"code": 404, "message": f"Node '{node_name}' not found."}
        )
    return updated

@router.get("/mgmt/tm/ltm/node/{node_name}/memberships")
async def get_node_memberships(node_name: str):
    """
    Helper discovery endpoint: returns all pools and member instances across the F5
    where this node or its IP address is configured.
    """
    from simulator.main import state_store
    memberships = state_store.find_node_memberships(node_name)
    return {
        "node": node_name,
        "total_memberships": len(memberships),
        "memberships": memberships
    }
