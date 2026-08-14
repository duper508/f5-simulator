import uuid
import datetime
from fastapi import APIRouter, HTTPException, Request
from simulator.models import AuthTokenRequest, AuthTokenResponse
from simulator.config import settings

router = APIRouter(tags=["F5 Authentication"])

@router.post("/mgmt/shared/authn/login", response_model=AuthTokenResponse)
async def login(req: AuthTokenRequest, request: Request):
    """
    Authenticate against F5 iControl and receive an X-F5-Auth-Token.
    Supports default admin credentials (configurable).
    """
    if req.username != settings.DEFAULT_USERNAME or req.password != settings.DEFAULT_PASSWORD:
        raise HTTPException(
            status_code=401,
            detail={
                "code": 401,
                "message": "Authentication failed.",
                "errorStack": []
            }
        )

    token_str = f"f5-tok-{uuid.uuid4().hex}"
    start_time = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"

    token_data = {
        "token": token_str,
        "name": token_str,
        "userName": req.username,
        "authProviderReference": {"link": "https://localhost/mgmt/shared/authn/providers/tmos"},
        "timeout": 1200,
        "startTime": start_time,
        "address": request.client.host if request.client else "127.0.0.1"
    }

    # Store token in state store
    from simulator.main import state_store
    state_store.auth_tokens[token_str] = token_data

    return AuthTokenResponse(**token_data)

@router.get("/mgmt/shared/authn/token/{token_id}")
async def get_token(token_id: str):
    from simulator.main import state_store
    if token_id not in state_store.auth_tokens:
        raise HTTPException(status_code=404, detail="Token not found or expired")
    return state_store.auth_tokens[token_id]

@router.delete("/mgmt/shared/authn/token/{token_id}")
async def delete_token(token_id: str):
    from simulator.main import state_store
    if token_id in state_store.auth_tokens:
        del state_store.auth_tokens[token_id]
    return {"message": "Token revoked"}
