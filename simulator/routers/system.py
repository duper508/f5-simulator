from fastapi import APIRouter
from simulator.config import settings

router = APIRouter(tags=["System Info & Telemetry"])

@router.get("/mgmt/tm/sys/failover")
async def get_failover_status():
    from simulator.main import state_store
    sys_data = state_store.state.get("system", {})
    return {
        "kind": "tm:sys:failover:failoverstats",
        "selfLink": "https://localhost/mgmt/tm/sys/failover?ver=17.1.1.1",
        "entries": {
            "https://localhost/mgmt/tm/sys/failover/0": {
                "nestedStats": {
                    "entries": {
                        "color": { "description": "green" },
                        "status": { "description": sys_data.get("failover_state", "active").upper() },
                        "syncStatus": { "description": sys_data.get("sync_status", "In Sync") }
                    }
                }
            }
        }
    }

@router.get("/mgmt/tm/sys/traffic")
async def get_traffic_stats():
    from simulator.main import state_store
    sys_data = state_store.state.get("system", {})
    return {
        "kind": "tm:sys:traffic:trafficstats",
        "selfLink": "https://localhost/mgmt/tm/sys/traffic?ver=17.1.1.1",
        "entries": {
            "https://localhost/mgmt/tm/sys/traffic/0": {
                "nestedStats": {
                    "entries": {
                        "serverSide.totConns": { "value": sys_data.get("active_connections", 18450) },
                        "serverSide.bitsIn": { "value": sys_data.get("throughput_in_bps", 128500000) },
                        "serverSide.bitsOut": { "value": sys_data.get("throughput_out_bps", 342000000) },
                        "cpuUsage": { "value": sys_data.get("cpu_usage_pct", 14.5) },
                        "memoryUsage": { "value": sys_data.get("memory_usage_pct", 42.1) }
                    }
                }
            }
        }
    }

@router.get("/mgmt/tm/sys/version")
async def get_version():
    from simulator.main import state_store
    sys_data = state_store.state.get("system", {})
    return {
        "kind": "tm:sys:version:versionstats",
        "selfLink": "https://localhost/mgmt/tm/sys/version?ver=17.1.1.1",
        "entries": {
            "https://localhost/mgmt/tm/sys/version/0": {
                "nestedStats": {
                    "entries": {
                        "Build": { "description": sys_data.get("build", "0.0.2") },
                        "Edition": { "description": sys_data.get("edition", "Point Release 1") },
                        "Product": { "description": "BIG-IP" },
                        "Version": { "description": sys_data.get("version", "17.1.1.1") }
                    }
                }
            }
        }
    }

@router.get("/mgmt/tm/sys/hardware")
async def get_hardware():
    return {
        "kind": "tm:sys:hardware:hardwarestats",
        "selfLink": "https://localhost/mgmt/tm/sys/hardware?ver=17.1.1.1",
        "entries": {
            "https://localhost/mgmt/tm/sys/hardware/0": {
                "nestedStats": {
                    "entries": {
                        "platform": { "description": "BIG-IP Virtual Edition (VE)" },
                        "applianceName": { "description": "F5-BIG-VE-10G" },
                        "hostBoardSerial": { "description": "f5-sim-uuid-12345678" }
                    }
                }
            }
        }
    }
