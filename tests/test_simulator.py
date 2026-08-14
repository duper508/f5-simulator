import pytest
from httpx import AsyncClient, ASGITransport
from simulator.main import app, state_store

@pytest.fixture(autouse=True)
def reset_state():
    state_store.reset()

@pytest.mark.asyncio
async def test_auth_login_success():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.post("/mgmt/shared/authn/login", json={"username": "admin", "password": "admin"})
        assert res.status_code == 200
        data = res.json()
        assert "token" in data
        assert data["userName"] == "admin"

@pytest.mark.asyncio
async def test_auth_login_failure():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.post("/mgmt/shared/authn/login", json={"username": "admin", "password": "wrongpassword"})
        assert res.status_code == 401

@pytest.mark.asyncio
async def test_virtual_servers_listing():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Login to get token
        login_res = await client.post("/mgmt/shared/authn/login", json={"username": "admin", "password": "admin"})
        token = login_res.json()["token"]

        headers = {"X-F5-Auth-Token": token}
        res = await client.get("/mgmt/tm/ltm/virtual", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert data["kind"] == "tm:ltm:virtual:virtualcollectionstate"
        assert len(data["items"]) >= 5

        # Check SharePoint VS details
        sp_vs = next(v for v in data["items"] if v["name"] == "vs_sharepoint_prod_https")
        assert sp_vs["destinationPort"] == 443
        assert sp_vs["destinationIp"] == "10.100.10.50"
        assert sp_vs["pool"] == "/Common/pool_sharepoint_https"
        assert sp_vs["status"]["availabilityState"] == "available"

@pytest.mark.asyncio
async def test_pool_and_member_operations():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Basic YWRtaW46YWRtaW4="} # admin:admin in base64

        # 1. Get SharePoint pool
        res = await client.get("/mgmt/tm/ltm/pool/pool_sharepoint_https", headers=headers)
        assert res.status_code == 200
        pool = res.json()
        assert pool["membersCount"] == 3
        assert pool["activeMembersCount"] == 2 # web01 (up), web02 (up), web03 (user-disabled)

        # 2. Get members
        m_res = await client.get("/mgmt/tm/ltm/pool/pool_sharepoint_https/members", headers=headers)
        assert m_res.status_code == 200
        members = m_res.json()["items"]
        assert len(members) == 3

        # 3. Disable web01 (graceful drain)
        patch_res = await client.patch(
            "/mgmt/tm/ltm/pool/pool_sharepoint_https/members/web01.internal.mil:443",
            json={"session": "user-disabled"},
            headers=headers
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["session"] == "user-disabled"

        # 4. Verify pool recalculation -> Active is now 1 (web02)
        pool_after = (await client.get("/mgmt/tm/ltm/pool/pool_sharepoint_https", headers=headers)).json()
        assert pool_after["activeMembersCount"] == 1
        assert "degraded" in pool_after["status"]["statusReason"].lower()

        # 5. Re-enable web03
        enable_res = await client.patch(
            "/mgmt/tm/ltm/pool/pool_sharepoint_https/members/web03.internal.mil:443",
            json={"session": "user-enabled"},
            headers=headers
        )
        assert enable_res.status_code == 200
        assert enable_res.json()["session"] == "user-enabled"

        # 6. Verify pool recalculation -> Active is now 2
        pool_after2 = (await client.get("/mgmt/tm/ltm/pool/pool_sharepoint_https", headers=headers)).json()
        assert pool_after2["activeMembersCount"] == 2

@pytest.mark.asyncio
async def test_node_multi_pool_discovery():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Basic YWRtaW46YWRtaW4="}

        # Query memberships for web01
        res = await client.get("/mgmt/tm/ltm/node/web01.internal.mil/memberships", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert data["total_memberships"] == 3 # SharePoint, Intranet HTTP, PKI CRL
        pool_names = [m["pool_name"] for m in data["memberships"]]
        assert "pool_sharepoint_https" in pool_names
        assert "pool_intranet_http" in pool_names
        assert "pool_pki_crl" in pool_names

@pytest.mark.asyncio
async def test_solo_member_pool_inspection():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Basic YWRtaW46YWRtaW4="}

        res = await client.get("/mgmt/tm/ltm/pool/pool_legacy_solo", headers=headers)
        assert res.status_code == 200
        pool = res.json()
        assert pool["membersCount"] == 1
        assert pool["activeMembersCount"] == 1

@pytest.mark.asyncio
async def test_system_stats_and_telemetry():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Basic YWRtaW46YWRtaW4="}

        res = await client.get("/mgmt/tm/sys/traffic", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert "serverSide.totConns" in str(data)

        res_fo = await client.get("/mgmt/tm/sys/failover", headers=headers)
        assert res_fo.status_code == 200
        assert "ACTIVE" in str(res_fo.json())

@pytest.mark.asyncio
async def test_simulator_reset_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Basic YWRtaW46YWRtaW4="}

        # Modify node
        await client.patch("/mgmt/tm/ltm/node/web01.internal.mil", json={"session": "user-disabled"}, headers=headers)

        # Reset simulator
        reset_res = await client.post("/mgmt/simulator/reset")
        assert reset_res.status_code == 200
        assert reset_res.json()["status"] == "SUCCESS"

        # Verify state is restored
        node_res = await client.get("/mgmt/tm/ltm/node/web01.internal.mil", headers=headers)
        assert node_res.json()["session"] == "user-enabled"
