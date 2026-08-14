from fastapi import APIRouter, HTTPException, Query
from typing import Optional

router = APIRouter(tags=["Virtual Servers"])

@router.get("/mgmt/tm/ltm/virtual")
async def list_virtual_servers(
    partition: Optional[str] = Query(None, alias="$filter")
):
    """
    List all Virtual Servers in F5 iControl REST collection format.
    """
    from simulator.main import state_store
    items = state_store.list_virtual_servers()
    return {
        "kind": "tm:ltm:virtual:virtualcollectionstate",
        "selfLink": "https://localhost/mgmt/tm/ltm/virtual?ver=17.1.1.1",
        "items": items
    }

@router.get("/mgmt/tm/ltm/virtual/{vs_name}")
async def get_virtual_server(vs_name: str):
    """
    Get a single Virtual Server by name or F5 encoded path (~Common~vs_name).
    """
    from simulator.main import state_store
    # Parse partition from name if present
    partition = "Common"
    if vs_name.startswith("~"):
        parts = vs_name.strip("~").split("~")
        if len(parts) >= 2:
            partition = parts[0]
            vs_name = parts[1]

    vs = state_store.get_virtual_server(vs_name, partition)
    if not vs:
        raise HTTPException(
            status_code=404,
            detail={
                "code": 404,
                "message": f"Virtual Server '{vs_name}' not found on partition '{partition}'.",
                "errorStack": []
            }
        )
    return vs

@router.get("/mgmt/tm/ltm/virtual/{vs_name}/stats")
async def get_virtual_server_stats(vs_name: str):
    """
    Simulate F5 Virtual Server statistics endpoint.
    """
    from simulator.main import state_store
    vs = state_store.get_virtual_server(vs_name)
    if not vs:
        raise HTTPException(status_code=404, detail="Virtual server not found")

    return {
        "kind": "tm:ltm:virtual:virtualstats",
        "selfLink": f"https://localhost/mgmt/tm/ltm/virtual/{vs_name}/stats?ver=17.1.1.1",
        "entries": {
            f"https://localhost/mgmt/tm/ltm/virtual/{vs_name}/stats": {
                "nestedStats": {
                    "kind": "tm:ltm:virtual:virtualstats",
                    "selfLink": f"https://localhost/mgmt/tm/ltm/virtual/{vs_name}/stats?ver=17.1.1.1",
                    "entries": {
                        "clientside.curConns": { "value": 142 },
                        "clientside.maxConns": { "value": 850 },
                        "clientside.totConns": { "value": 1420950 },
                        "clientside.bitsIn": { "value": 89201400000 },
                        "clientside.bitsOut": { "value": 312095000000 },
                        "clientside.pktsIn": { "value": 9840210 },
                        "clientside.pktsOut": { "value": 18204900 },
                        "status.availabilityState": { "description": vs["status"]["availabilityState"] },
                        "status.enabledState": { "description": vs["status"]["enabledState"] },
                        "status.statusReason": { "description": vs["status"]["statusReason"] }
                    }
                }
            }
        }
    }
