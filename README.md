# F5 BIG-IP iControl REST API Simulator (Dockerized)

A high-fidelity, containerized mock implementation of the F5 BIG-IP iControl REST API designed for local development, automated integration testing, and CI/CD pipelines in classified/air-gapped government enterprise environments.

---

## Features

* **Full iControl REST Resource Tree**:
  * **Virtual Servers**: List, inspect details, VIP destinations, associated pools, profiles, FQDNs, and real-time stats (`/mgmt/tm/ltm/virtual`).
  * **Load Balancing Pools**: List, inspect health, monitor states, member counts (`/mgmt/tm/ltm/pool`).
  * **Pool Members**: Inspect member states, toggle between `user-enabled` (Active), `user-disabled` (Graceful Drain), and `user-down` (Forced Offline) (`/mgmt/tm/ltm/pool/~{partition}~{pool}/members/~{partition}~{member}`).
  * **Nodes & Multi-Pool Memberships**: Query global node configurations and discover all pools where a given node or IP resides (`/mgmt/tm/ltm/node` and `/mgmt/tm/ltm/node/{node}/memberships`).
  * **System Telemetry & Failover**: Query cluster failover state (Active/Standby), sync status, CPU, memory, and throughput (`/mgmt/tm/sys/traffic`, `/mgmt/tm/sys/failover`, `/mgmt/tm/sys/version`).
* **Dynamic Health Recalculation Engine**:
  * Automatically recalculates pool availability (`available` vs `degraded` vs `offline`) in real-time as member states are toggled.
  * Virtual server status dynamically reflects the health of its underlying pool.
* **Authentication Emulation**:
  * `POST /mgmt/shared/authn/login` issuing realistic `X-F5-Auth-Token` tokens.
  * HTTP Basic Authentication (`Authorization: Basic YWRtaW46YWRtaW4=`).
* **Testing & CI/CD Controls**:
  * `POST /mgmt/simulator/reset`: Instantly restore pristine baseline fixture state between test runs.
  * `POST /mgmt/simulator/fault-injection`: Simulate network latency, 500/503 errors, and drop rates for resilience testing.
* **Air-Gap & STIG Compliant**: Runs as a non-root unprivileged container user (`appuser:appgroup`), requires zero external dependencies at runtime, and includes automatic self-signed TLS certificate generation for HTTPS on port 8443.

---

## Quick Start with Docker Compose

### 1. Start the Simulator
```bash
docker compose up --build -d
```

Check container status and logs:
```bash
docker compose ps
docker compose logs -f
```

The simulator will be accessible at:
* **HTTPS**: `https://localhost:8443` (Default F5 TMOS management port)
* **HTTP**: `http://localhost:8080` (If SSL is disabled)
* **Interactive OpenAPI/Swagger Docs**: `https://localhost:8443/docs`

---

## Running Automated Tests Inside the Container

Run the complete pytest test suite directly inside the Docker container without installing Python on the host:

```bash
docker compose run --rm f5-simulator pytest tests/ -v
```

---

## Environment Variables

| Variable | Default | Description |
| :--- | :--- | :--- |
| `PORT` | `8443` | Port for the API server |
| `SSL_ENABLED` | `true` | Enable HTTPS with auto-generated self-signed TLS certs |
| `AUTH_REQUIRED` | `true` | Enforce F5 token or Basic authentication |
| `SIM_USERNAME` | `admin` | Default service account username |
| `SIM_PASSWORD` | `admin` | Default service account password |
| `SIM_LATENCY_MS` | `0` | Artificial network latency in milliseconds |
| `SIM_FAULT_RATE_PCT` | `0` | Percentage (0-100) of requests to fail with HTTP 500 for chaos testing |

---

## Example Usage & API Workflows

### 1. Authenticate and Obtain `X-F5-Auth-Token`
```bash
curl -k -X POST https://localhost:8443/mgmt/shared/authn/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin"}'
```
**Response:**
```json
{
  "token": "f5-tok-8a3b2c1d4e5f...",
  "name": "f5-tok-8a3b2c1d4e5f...",
  "userName": "admin",
  "timeout": 1200,
  "startTime": "2026-08-14T20:45:00.000Z"
}
```

---

### 2. Query Virtual Servers
```bash
curl -k https://localhost:8443/mgmt/tm/ltm/virtual \
  -H "X-F5-Auth-Token: <TOKEN>"
```

---

### 3. Query Pools and Active Health
```bash
curl -k https://localhost:8443/mgmt/tm/ltm/pool/pool_sharepoint_https \
  -H "X-F5-Auth-Token: <TOKEN>"
```
**Response:**
```json
{
  "name": "pool_sharepoint_https",
  "partition": "Common",
  "membersCount": 3,
  "activeMembersCount": 2,
  "status": {
    "availabilityState": "available",
    "enabledState": "enabled",
    "statusReason": "The pool is available in degraded capacity (2/3 active)"
  }
}
```

---

### 4. Discover Multi-Pool Membership for a Node
```bash
curl -k https://localhost:8443/mgmt/tm/ltm/node/web01.internal.mil/memberships \
  -H "X-F5-Auth-Token: <TOKEN>"
```
**Response:**
```json
{
  "node": "web01.internal.mil",
  "total_memberships": 3,
  "memberships": [
    {
      "pool_name": "pool_sharepoint_https",
      "address": "10.100.20.11",
      "port": 443,
      "session": "user-enabled",
      "pool_active_members": 2
    },
    {
      "pool_name": "pool_intranet_http",
      "address": "10.100.20.11",
      "port": 80,
      "session": "user-enabled",
      "pool_active_members": 2
    },
    {
      "pool_name": "pool_pki_crl",
      "address": "10.100.20.11",
      "port": 8088,
      "session": "user-enabled",
      "pool_active_members": 1
    }
  ]
}
```

---

### 5. Disable a Pool Member (Graceful Drain)
```bash
curl -k -X PATCH https://localhost:8443/mgmt/tm/ltm/pool/pool_sharepoint_https/members/web01.internal.mil:443 \
  -H "X-F5-Auth-Token: <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"session": "user-disabled"}'
```

---

### 6. Reset State to Baseline (for CI/CD Test Isolation)
```bash
curl -k -X POST https://localhost:8443/mgmt/simulator/reset
```

---

## Seed Workloads Included for Testing

1. **`pool_sharepoint_https`**: 3 members (`web01`, `web02`, `web03`). `web03` is initially disabled/drained.
2. **`pool_intranet_http`**: 2 members (`web01`, `web02`). Both active.
3. **`pool_pki_crl`**: 1 member (`web01`). Demonstrates multi-pool node membership across SharePoint, Intranet, and CRL.
4. **`pool_legacy_solo`**: 1 member (`app_solo`). **Critical test target for the portal safety rule: preventing disabling the final active pool member**.
5. **`pool_all_down`**: 2 members with `monitor_status: "down"`. Demonstrates offline/critical alert states.
