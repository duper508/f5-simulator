from fastapi import APIRouter, HTTPException, Body
from typing import Dict, Any
from simulator.models import PoolMemberUpdateRequest

router = APIRouter(tags=["Pools & Members"])

@router.get("/mgmt/tm/ltm/pool")
async def list_pools():
    """
    List all load balancing pools.
    """
    from simulator.main import state_store
    items = state_store.list_pools()
    return {
        "kind": "tm:ltm:pool:poolcollectionstate",
        "selfLink": "https://localhost/mgmt/tm/ltm/pool?ver=17.1.1.1",
        "items": items
    }

@router.get("/mgmt/tm/ltm/pool/{pool_name}")
async def get_pool(pool_name: str):
    """
    Get a single load balancing pool by name or ~Common~pool_name.
    """
    from simulator.main import state_store
    partition = "Common"
    clean_name = pool_name
    if pool_name.startswith("~"):
        parts = pool_name.strip("~").split("~")
        if len(parts) >= 2:
            partition = parts[0]
            clean_name = parts[1]

    pool = state_store.get_pool(clean_name, partition)
    if not pool:
        raise HTTPException(
            status_code=404,
            detail={
                "code": 404,
                "message": f"Pool '{pool_name}' not found.",
                "errorStack": []
            }
        )
    return pool

@router.get("/mgmt/tm/ltm/pool/{pool_name}/members")
async def list_pool_members(pool_name: str):
    """
    List all members in a given pool.
    """
    from simulator.main import state_store
    partition = "Common"
    clean_name = pool_name
    if pool_name.startswith("~"):
        parts = pool_name.strip("~").split("~")
        if len(parts) >= 2:
            partition = parts[0]
            clean_name = parts[1]

    members = state_store.get_pool_members(clean_name, partition)
    if members is None:
        raise HTTPException(
            status_code=404,
            detail={"code": 404, "message": f"Pool '{pool_name}' not found."}
        )
    return {
        "kind": "tm:ltm:pool:members:memberscollectionstate",
        "selfLink": f"https://localhost/mgmt/tm/ltm/pool/{pool_name}/members?ver=17.1.1.1",
        "items": members
    }

@router.get("/mgmt/tm/ltm/pool/{pool_name}/members/{member_name}")
async def get_pool_member(pool_name: str, member_name: str):
    """
    Get details of a single pool member.
    """
    from simulator.main import state_store
    partition = "Common"
    clean_pool = pool_name
    if pool_name.startswith("~"):
        parts = pool_name.strip("~").split("~")
        if len(parts) >= 2:
            partition = parts[0]
            clean_pool = parts[1]

    clean_member = member_name
    if member_name.startswith("~"):
        parts = member_name.strip("~").split("~")
        if len(parts) >= 2:
            clean_member = parts[1]

    member = state_store.get_pool_member(clean_pool, clean_member, partition)
    if not member:
        raise HTTPException(
            status_code=404,
            detail={"code": 404, "message": f"Member '{member_name}' not found in pool '{pool_name}'."}
        )
    return member

@router.patch("/mgmt/tm/ltm/pool/{pool_name}/members/{member_name}")
@router.put("/mgmt/tm/ltm/pool/{pool_name}/members/{member_name}")
async def update_pool_member(
    pool_name: str,
    member_name: str,
    update_data: Dict[str, Any] = Body(...)
):
    """
    Update pool member state / session (enable, disable, drain, force offline).
    Standard F5 PATCH accepts:
      - {"session": "user-disabled"}  (Graceful drain)
      - {"session": "user-enabled"}   (Enable)
      - {"state": "user-down"}        (Forced Offline)
      - {"state": "enabled"}          (Online)
    """
    from simulator.main import state_store
    partition = "Common"
    clean_pool = pool_name
    if pool_name.startswith("~"):
        parts = pool_name.strip("~").split("~")
        if len(parts) >= 2:
            partition = parts[0]
            clean_pool = parts[1]

    clean_member = member_name
    if member_name.startswith("~"):
        parts = member_name.strip("~").split("~")
        if len(parts) >= 2:
            clean_member = parts[1]

    updated = state_store.update_pool_member(clean_pool, clean_member, update_data, partition)
    if not updated:
        raise HTTPException(
            status_code=404,
            detail={"code": 404, "message": f"Member '{member_name}' in pool '{pool_name}' not found."}
        )
    return updated
