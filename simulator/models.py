from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

# F5 Auth Models
class AuthTokenRequest(BaseModel):
    username: str
    password: str
    loginProviderName: Optional[str] = "tmos"

class AuthTokenResponse(BaseModel):
    token: str
    name: str
    userName: str
    authProviderReference: Dict[str, str] = Field(
        default_factory=lambda: {"link": "https://localhost/mgmt/shared/authn/providers/tmos"}
    )
    timeout: int = 1200
    startTime: str
    address: str = "127.0.0.1"

# F5 Pool Member State Update Request (PATCH / PUT)
class PoolMemberUpdateRequest(BaseModel):
    session: Optional[str] = None  # "user-enabled" | "user-disabled"
    state: Optional[str] = None    # "enabled" | "user-down"
    ratio: Optional[int] = None
    priorityGroup: Optional[int] = None
    description: Optional[str] = None

# F5 Node State Update Request (PATCH / PUT)
class NodeUpdateRequest(BaseModel):
    session: Optional[str] = None  # "user-enabled" | "user-disabled"
    state: Optional[str] = None    # "enabled" | "user-down"
    description: Optional[str] = None

# Simulator Control Models
class FaultInjectionConfig(BaseModel):
    enabled: bool = False
    failure_rate_pct: int = Field(default=0, ge=0, le=100)
    simulate_delay_ms: int = Field(default=0, ge=0, le=30000)
    error_status_code: int = Field(default=500, ge=400, le=599)
    target_endpoint_pattern: Optional[str] = None

class SimulatorResetResponse(BaseModel):
    status: str
    message: str
    virtual_servers_count: int
    pools_count: int
    nodes_count: int
