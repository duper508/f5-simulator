import json
import os
import threading
from typing import Dict, Any, List, Optional
import copy

class F5StateStore:
    def __init__(self, fixtures_path: Optional[str] = None):
        self._lock = threading.RLock()
        self._fixtures_path = fixtures_path or os.path.join(os.path.dirname(__file__), "fixtures.json")
        self.state: Dict[str, Any] = {}
        self.auth_tokens: Dict[str, Dict[str, Any]] = {}
        self.fault_config: Dict[str, Any] = {
            "enabled": False,
            "failure_rate_pct": 0,
            "simulate_delay_ms": 0,
            "error_status_code": 500,
            "target_endpoint_pattern": None
        }
        self.reset()

    def reset(self):
        """Reload state from seed fixtures file."""
        with self._lock:
            with open(self._fixtures_path, "r", encoding="utf-8") as f:
                self.state = json.load(f)
            self._recalculate_all_health()

    def get_system_summary(self) -> Dict[str, Any]:
        with self._lock:
            self._recalculate_all_health()
            sys_info = copy.deepcopy(self.state.get("system", {}))
            
            vs_items = self.state.get("virtual_servers", [])
            pool_items = self.state.get("pools", [])
            node_items = self.state.get("nodes", [])

            vs_up = sum(1 for v in vs_items if v.get("calculated_status", {}).get("availabilityState") == "available")
            vs_down = len(vs_items) - vs_up

            pool_up = sum(1 for p in pool_items if p.get("calculated_status", {}).get("availabilityState") == "available")
            pool_down = sum(1 for p in pool_items if p.get("calculated_status", {}).get("availabilityState") == "offline")
            pool_degraded = sum(1 for p in pool_items if "degraded" in p.get("calculated_status", {}).get("statusReason", "").lower())

            nodes_up = sum(1 for n in node_items if n.get("session") == "user-enabled")
            nodes_disabled = len(node_items) - nodes_up

            return {
                "system": sys_info,
                "counts": {
                    "virtual_servers": {
                        "total": len(vs_items),
                        "available": vs_up,
                        "offline": vs_down
                    },
                    "pools": {
                        "total": len(pool_items),
                        "available": pool_up,
                        "offline": pool_down,
                        "degraded": pool_degraded
                    },
                    "nodes": {
                        "total": len(node_items),
                        "enabled": nodes_up,
                        "disabled": nodes_disabled
                    }
                }
            }

    def list_virtual_servers(self) -> List[Dict[str, Any]]:
        with self._lock:
            self._recalculate_all_health()
            items = []
            for vs in self.state.get("virtual_servers", []):
                items.append(self._format_virtual_server(vs))
            return items

    def get_virtual_server(self, name: str, partition: str = "Common") -> Optional[Dict[str, Any]]:
        with self._lock:
            self._recalculate_all_health()
            clean_name = self._normalize_name(name)
            for vs in self.state.get("virtual_servers", []):
                if vs["name"] == clean_name and vs.get("partition", "Common") == partition:
                    return self._format_virtual_server(vs)
            return None

    def list_pools(self) -> List[Dict[str, Any]]:
        with self._lock:
            self._recalculate_all_health()
            items = []
            for pool in self.state.get("pools", []):
                items.append(self._format_pool(pool))
            return items

    def get_pool(self, name: str, partition: str = "Common") -> Optional[Dict[str, Any]]:
        with self._lock:
            self._recalculate_all_health()
            clean_name = self._normalize_name(name)
            for pool in self.state.get("pools", []):
                if pool["name"] == clean_name and pool.get("partition", "Common") == partition:
                    return self._format_pool(pool)
            return None

    def get_pool_members(self, pool_name: str, partition: str = "Common") -> Optional[List[Dict[str, Any]]]:
        with self._lock:
            self._recalculate_all_health()
            clean_name = self._normalize_name(pool_name)
            for pool in self.state.get("pools", []):
                if pool["name"] == clean_name and pool.get("partition", "Common") == partition:
                    members = []
                    for m in pool.get("members", []):
                        members.append(self._format_pool_member(pool["name"], m, partition))
                    return members
            return None

    def get_pool_member(self, pool_name: str, member_name: str, partition: str = "Common") -> Optional[Dict[str, Any]]:
        with self._lock:
            self._recalculate_all_health()
            clean_pool = self._normalize_name(pool_name)
            clean_member = self._normalize_name(member_name)
            for pool in self.state.get("pools", []):
                if pool["name"] == clean_pool and pool.get("partition", "Common") == partition:
                    for m in pool.get("members", []):
                        if m["name"] == clean_member or f"{m['name']}" == clean_member:
                            return self._format_pool_member(pool["name"], m, partition)
            return None

    def update_pool_member(
        self,
        pool_name: str,
        member_name: str,
        updates: Dict[str, Any],
        partition: str = "Common"
    ) -> Optional[Dict[str, Any]]:
        with self._lock:
            clean_pool = self._normalize_name(pool_name)
            clean_member = self._normalize_name(member_name)
            target_pool = None
            for p in self.state.get("pools", []):
                if p["name"] == clean_pool and p.get("partition", "Common") == partition:
                    target_pool = p
                    break
            if not target_pool:
                return None

            target_member = None
            for m in target_pool.get("members", []):
                if m["name"] == clean_member:
                    target_member = m
                    break
            if not target_member:
                return None

            # Apply updates
            if "session" in updates and updates["session"] is not None:
                target_member["session"] = updates["session"]
            if "state" in updates and updates["state"] is not None:
                target_member["state"] = updates["state"]
            if "ratio" in updates and updates["ratio"] is not None:
                target_member["ratio"] = updates["ratio"]
            if "priorityGroup" in updates and updates["priorityGroup"] is not None:
                target_member["priority_group"] = updates["priorityGroup"]
            if "description" in updates and updates["description"] is not None:
                target_member["description"] = updates["description"]

            self._recalculate_all_health()
            return self._format_pool_member(target_pool["name"], target_member, partition)

    def list_nodes(self) -> List[Dict[str, Any]]:
        with self._lock:
            items = []
            for n in self.state.get("nodes", []):
                items.append(self._format_node(n))
            return items

    def get_node(self, name: str, partition: str = "Common") -> Optional[Dict[str, Any]]:
        with self._lock:
            clean_name = self._normalize_name(name)
            for n in self.state.get("nodes", []):
                if n["name"] == clean_name and n.get("partition", "Common") == partition:
                    return self._format_node(n)
            return None

    def update_node(
        self,
        name: str,
        updates: Dict[str, Any],
        partition: str = "Common"
    ) -> Optional[Dict[str, Any]]:
        with self._lock:
            clean_name = self._normalize_name(name)
            target_node = None
            for n in self.state.get("nodes", []):
                if n["name"] == clean_name and n.get("partition", "Common") == partition:
                    target_node = n
                    break
            if not target_node:
                return None

            if "session" in updates and updates["session"] is not None:
                target_node["session"] = updates["session"]
            if "state" in updates and updates["state"] is not None:
                target_node["state"] = updates["state"]
            if "description" in updates and updates["description"] is not None:
                target_node["description"] = updates["description"]

            # If node state changed globally, optionally reflect onto members pointing to this node
            new_session = target_node.get("session")
            for pool in self.state.get("pools", []):
                for m in pool.get("members", []):
                    if m.get("node_name") == clean_name or m.get("address") == target_node.get("address"):
                        if new_session:
                            m["session"] = new_session

            self._recalculate_all_health()
            return self._format_node(target_node)

    def find_node_memberships(self, node_name_or_ip: str) -> List[Dict[str, Any]]:
        """Discover all pools and member instances belonging to a node/IP."""
        with self._lock:
            clean_id = self._normalize_name(node_name_or_ip)
            results = []
            for pool in self.state.get("pools", []):
                for m in pool.get("members", []):
                    if (
                        m.get("node_name") == clean_id
                        or m.get("address") == clean_id
                        or m.get("name").startswith(f"{clean_id}:")
                    ):
                        results.append({
                            "pool_name": pool["name"],
                            "partition": pool.get("partition", "Common"),
                            "pool_description": pool.get("description", ""),
                            "member_name": m["name"],
                            "address": m["address"],
                            "port": m["port"],
                            "session": m.get("session", "user-enabled"),
                            "state": m.get("state", "enabled"),
                            "monitor_status": m.get("monitor_status", "up"),
                            "pool_total_members": len(pool.get("members", [])),
                            "pool_active_members": self._count_active_members(pool)
                        })
            return results

    def _normalize_name(self, raw_name: str) -> str:
        """Handle F5 URI encoding such as ~Common~vs_name -> vs_name."""
        if not raw_name:
            return ""
        parts = raw_name.replace("~", "/").strip("/").split("/")
        return parts[-1]

    def _count_active_members(self, pool: Dict[str, Any]) -> int:
        count = 0
        for m in pool.get("members", []):
            is_up = m.get("monitor_status", "up").lower() == "up"
            is_sess_en = m.get("session", "user-enabled").lower() in ("user-enabled", "enabled")
            is_state_en = m.get("state", "enabled").lower() in ("enabled", "up", "unchecked")
            if is_up and is_sess_en and is_state_en:
                count += 1
        return count

    def _recalculate_all_health(self):
        """Dynamically compute health status for all pools and virtual servers."""
        pool_status_map = {}
        for pool in self.state.get("pools", []):
            total_members = len(pool.get("members", []))
            active_members = self._count_active_members(pool)
            min_active = pool.get("min_active_members", 1)

            if total_members == 0:
                avail_state = "unknown"
                enabled_state = "enabled"
                reason = "The pool has no members defined"
            elif active_members >= total_members and total_members > 0:
                avail_state = "available"
                enabled_state = "enabled"
                reason = f"The pool is available ({active_members}/{total_members} members UP)"
            elif active_members >= min_active and active_members > 0:
                avail_state = "available"
                enabled_state = "enabled"
                reason = f"The pool is available in degraded capacity ({active_members}/{total_members} active)"
            else:
                avail_state = "offline"
                enabled_state = "enabled"
                reason = f"The children pool member(s) are down ({active_members}/{total_members} active)"

            pool["calculated_status"] = {
                "availabilityState": avail_state,
                "enabledState": enabled_state,
                "statusReason": reason,
                "activeMembers": active_members,
                "totalMembers": total_members
            }
            pool_status_map[f"/{pool.get('partition', 'Common')}/{pool['name']}"] = pool["calculated_status"]

        for vs in self.state.get("virtual_servers", []):
            pool_ref = vs.get("pool")
            if not pool_ref:
                vs["calculated_status"] = {
                    "availabilityState": "unknown",
                    "enabledState": "enabled" if vs.get("enabled", True) else "disabled",
                    "statusReason": "The virtual server has no default pool"
                }
            elif pool_ref in pool_status_map:
                p_status = pool_status_map[pool_ref]
                vs["calculated_status"] = {
                    "availabilityState": p_status["availabilityState"],
                    "enabledState": "enabled" if vs.get("enabled", True) else "disabled",
                    "statusReason": p_status["statusReason"]
                }
            else:
                vs["calculated_status"] = {
                    "availabilityState": "unknown",
                    "enabledState": "enabled" if vs.get("enabled", True) else "disabled",
                    "statusReason": "Referenced pool not found"
                }

    def _format_virtual_server(self, vs: Dict[str, Any]) -> Dict[str, Any]:
        partition = vs.get("partition", "Common")
        name = vs["name"]
        full_path = f"/{partition}/{name}"
        status = vs.get("calculated_status", {
            "availabilityState": "available",
            "enabledState": "enabled",
            "statusReason": "The virtual server is available"
        })
        return {
            "kind": "tm:ltm:virtual:virtualstate",
            "name": name,
            "partition": partition,
            "fullPath": full_path,
            "generation": 1,
            "selfLink": f"https://localhost/mgmt/tm/ltm/virtual/~{partition}~{name}?ver=17.1.1.1",
            "addressStatus": "yes",
            "autoLasthop": "default",
            "destination": vs.get("destination", f"/{partition}/{vs.get('destination_ip', '127.0.0.1')}:{vs.get('destination_port', 80)}"),
            "destinationIp": vs.get("destination_ip", "10.0.0.1"),
            "destinationPort": vs.get("destination_port", 80),
            "ipProtocol": vs.get("ip_protocol", "tcp"),
            "pool": vs.get("pool", ""),
            "poolReference": {
                "link": f"https://localhost/mgmt/tm/ltm/pool/~{vs.get('pool', '').strip('/')}?ver=17.1.1.1"
            } if vs.get("pool") else None,
            "profiles": vs.get("profiles", []),
            "description": vs.get("description", ""),
            "fqdns": vs.get("fqdns", []),
            "enabled": vs.get("enabled", True),
            "status": status
        }

    def _format_pool(self, pool: Dict[str, Any]) -> Dict[str, Any]:
        partition = pool.get("partition", "Common")
        name = pool["name"]
        full_path = f"/{partition}/{name}"
        status = pool.get("calculated_status", {
            "availabilityState": "available",
            "enabledState": "enabled",
            "statusReason": "The pool is available"
        })
        return {
            "kind": "tm:ltm:pool:poolstate",
            "name": name,
            "partition": partition,
            "fullPath": full_path,
            "generation": 1,
            "selfLink": f"https://localhost/mgmt/tm/ltm/pool/~{partition}~{name}?ver=17.1.1.1",
            "loadBalancingMode": pool.get("load_balancing_mode", "round-robin"),
            "minActiveMembers": pool.get("min_active_members", 1),
            "monitor": pool.get("monitor", "default"),
            "description": pool.get("description", ""),
            "membersReference": {
                "link": f"https://localhost/mgmt/tm/ltm/pool/~{partition}~{name}/members?ver=17.1.1.1",
                "isSubcollection": True
            },
            "status": status,
            "membersCount": len(pool.get("members", [])),
            "activeMembersCount": status.get("activeMembers", 0)
        }

    def _format_pool_member(self, pool_name: str, m: Dict[str, Any], partition: str = "Common") -> Dict[str, Any]:
        m_name = m["name"]
        full_path = f"/{partition}/{m_name}"
        is_up = m.get("monitor_status", "up").lower() == "up"
        is_sess_en = m.get("session", "user-enabled").lower() in ("user-enabled", "enabled")
        is_state_en = m.get("state", "enabled").lower() in ("enabled", "up", "unchecked")

        if not is_up:
            avail_state = "offline"
            status_reason = "Pool member is down by monitor"
        elif not is_sess_en:
            avail_state = "available"  # or disabled
            status_reason = "Pool member session is user-disabled (draining)"
        elif not is_state_en:
            avail_state = "offline"
            status_reason = "Pool member is forced offline"
        else:
            avail_state = "available"
            status_reason = "Pool member is active and available"

        return {
            "kind": "tm:ltm:pool:members:membersstate",
            "name": m_name,
            "nodeName": m.get("node_name", m_name.split(":")[0]),
            "partition": partition,
            "fullPath": full_path,
            "generation": 1,
            "selfLink": f"https://localhost/mgmt/tm/ltm/pool/~{partition}~{pool_name}/members/~{partition}~{m_name}?ver=17.1.1.1",
            "address": m.get("address", "10.0.0.1"),
            "port": m.get("port", 80),
            "session": m.get("session", "user-enabled"),
            "state": m.get("state", "enabled"),
            "monitor": m.get("monitor", "default"),
            "monitorStatus": m.get("monitor_status", "up"),
            "ratio": m.get("ratio", 1),
            "priorityGroup": m.get("priority_group", 0),
            "activeConnections": m.get("active_connections", 0),
            "totalRequests": m.get("total_requests", 0),
            "status": {
                "availabilityState": avail_state,
                "enabledState": "enabled" if is_sess_en else "disabled",
                "statusReason": status_reason
            }
        }

    def _format_node(self, node: Dict[str, Any]) -> Dict[str, Any]:
        partition = node.get("partition", "Common")
        name = node["name"]
        full_path = f"/{partition}/{name}"
        return {
            "kind": "tm:ltm:node:nodestate",
            "name": name,
            "partition": partition,
            "fullPath": full_path,
            "generation": 1,
            "selfLink": f"https://localhost/mgmt/tm/ltm/node/~{partition}~{name}?ver=17.1.1.1",
            "address": node.get("address", "10.0.0.1"),
            "session": node.get("session", "user-enabled"),
            "state": node.get("state", "unchecked"),
            "monitor": node.get("monitor", "default"),
            "description": node.get("description", ""),
            "connectionLimit": node.get("connection_limit", 0),
            "dynamicRatio": node.get("dynamic_ratio", 1)
        }
