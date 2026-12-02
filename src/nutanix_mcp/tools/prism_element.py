"""Prism Element tools using Nutanix v2.0 API (direct cluster access).

These tools connect directly to individual Prism Element CVMs,
which are discovered via Prism Central's cluster list.
"""

import re
from typing import Any

from nutanix_mcp.client import NutanixAPIError, NutanixClient

# ─── Tool Definitions ─────────────────────────────────────────────────────────

PE_TOOLS: list[dict] = [
    {
        "name": "pe_get_cluster_info",
        "description": (
            "Get cluster info directly from a Prism Element node. "
            "Returns AOS version, cluster name, storage capacity, and health."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_list_vms",
        "description": (
            "List VMs on a specific Prism Element cluster. "
            "Returns VM names, UUIDs, power states, resource allocation, "
            "and each VM's NICs with their MAC and IP addresses."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
                "count": {
                    "type": "integer",
                    "description": "Maximum number of VMs to return",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_list_hosts",
        "description": (
            "List hypervisor hosts on a Prism Element cluster. Returns host names, IPs, hardware specs, and CVM info."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_list_containers",
        "description": (
            "List storage containers on a Prism Element cluster. "
            "Returns names, capacity, usage, replication factor, and policies."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_list_storage_pools",
        "description": (
            "List storage pools on a Prism Element cluster. Returns pool names, capacity, and disk composition."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_list_disks",
        "description": (
            "List physical disks on a Prism Element cluster. "
            "Returns disk type (SSD/HDD), status, capacity, and location."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_list_alerts",
        "description": (
            "List alerts on a Prism Element cluster. Returns alert titles, severity, timestamps, and affected entities."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
                "resolved": {
                    "type": "boolean",
                    "description": "Include resolved alerts (default: false, only active)",
                    "default": False,
                },
                "count": {
                    "type": "integer",
                    "description": "Maximum number of alerts to return (default: 50)",
                    "default": 50,
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_list_protection_domains",
        "description": (
            "List protection domains on a Prism Element cluster. "
            "Returns PD names, protected entities, schedules, and replication state."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_list_snapshots",
        "description": ("List snapshots for a protection domain on a Prism Element cluster."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
                "protection_domain": {
                    "type": "string",
                    "description": "Name of the protection domain",
                },
            },
            "required": ["pe_host", "protection_domain"],
        },
    },
    # ─── System Configuration Tools (Issue #16) ───────────────────────────
    {
        "name": "pe_get_auth_config",
        "description": (
            "Get authentication configuration from a Prism Element cluster. "
            "Returns auth types, directory services (LDAP/AD), and local account settings."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_get_smtp_config",
        "description": (
            "Get SMTP server configuration from a Prism Element cluster. "
            "Returns relay server, port, sender address, and security settings."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_get_snmp_config",
        "description": (
            "Get SNMP configuration from a Prism Element cluster. "
            "Returns SNMP traps, transports, users, and community strings."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_get_syslog_config",
        "description": (
            "Get remote syslog server configuration from a Prism Element cluster. "
            "Returns syslog targets, protocols, ports, and severity levels."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_get_alert_email_config",
        "description": (
            "Get alert email notification configuration from a Prism Element cluster. "
            "Returns email recipients and alert notification rules."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_get_nfs_whitelists",
        "description": (
            "Get global NFS whitelist configuration from a Prism Element cluster. "
            "Returns filesystem whitelists (NFS export ACLs) for cluster-wide access control."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_get_licensing_info",
        "description": (
            "Get licensing information from a Prism Element cluster. "
            "Returns license type (Starter/Pro/Ultimate), expiry, and enabled cluster features."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    # ─── Data Protection Tools (Issue #17) ────────────────────────────────
    {
        "name": "pe_get_protection_domain",
        "description": (
            "Get detailed configuration of a specific protection domain. "
            "Returns consistency groups, VM list, schedules, and replication config."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
                "name": {
                    "type": "string",
                    "description": "Name of the protection domain",
                },
            },
            "required": ["pe_host", "name"],
        },
    },
    {
        "name": "pe_list_remote_sites",
        "description": (
            "List remote sites (DR partner clusters) on a Prism Element cluster. "
            "Returns remote site names, addresses, replication bandwidth, and capabilities."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_get_replication_status",
        "description": (
            "Get active replication status for a protection domain. "
            "Returns current replications, lag, and bandwidth usage."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
                "protection_domain": {
                    "type": "string",
                    "description": "Name of the protection domain",
                },
            },
            "required": ["pe_host", "protection_domain"],
        },
    },
    {
        "name": "pe_list_unprotected_vms",
        "description": (
            "List VMs not in any protection domain on a Prism Element cluster. "
            "Identifies compliance gaps where VMs lack DR protection."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    # ─── Host Detail Tools (Issue #18) ────────────────────────────────────
    {
        "name": "pe_get_host_disks",
        "description": (
            "Get physical disk inventory for a specific host. "
            "Returns disk model, serial number, firmware, tier (SSD/HDD), status, and capacity."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
                "host_uuid": {
                    "type": "string",
                    "description": "UUID of the host to get disk inventory for",
                },
            },
            "required": ["pe_host", "host_uuid"],
        },
    },
    {
        "name": "pe_get_host_nics",
        "description": (
            "Get network interface details for a specific host. "
            "Returns NIC name, speed, link state, MAC address, and switch info via LLDP."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
                "host_uuid": {
                    "type": "string",
                    "description": "UUID of the host to get NIC details for",
                },
            },
            "required": ["pe_host", "host_uuid"],
        },
    },
    {
        "name": "pe_list_cvms",
        "description": (
            "List Controller VMs (CVMs) on a Prism Element cluster. "
            "Returns each CVM's name, IP addresses, memory, vCPUs, power state, "
            "and the host it runs on."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    # ─── Volume Group Tools (Issue #19) ───────────────────────────────────
    {
        "name": "pe_list_volume_groups",
        "description": (
            "List volume groups on a Prism Element cluster. "
            "Returns VG name, size, iSCSI target IQN, attached VMs, and CHAP config."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_get_volume_group",
        "description": (
            "Get detailed volume group configuration. "
            "Returns disk list, client attachments, iSCSI details, and usage."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
                "uuid": {
                    "type": "string",
                    "description": "UUID of the volume group",
                },
            },
            "required": ["pe_host", "uuid"],
        },
    },
    # ─── Health Check Tools (Issue #20) ───────────────────────────────────
    {
        "name": "pe_get_cluster_health",
        "description": (
            "Get cluster data resiliency and fault tolerance status. "
            "Returns per-domain (NODE, RACKABLE_UNIT, RACK, DISK) fault tolerance: how many "
            "failures each component can tolerate, and an explanatory message when it cannot."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_list_health_checks",
        "description": (
            "List the health checks defined on a Prism Element cluster. "
            "Returns each check's name, type, whether it is enabled, its schedule, "
            "and the alert severities it raises. This is the check catalogue, not "
            "check results; use pe_list_alerts for what is currently firing."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    # ─── Additional Tools (AsBuiltReport parity) ─────────────────────────
    {
        "name": "pe_list_images",
        "description": (
            "List images (ISOs, disk images) on a Prism Element cluster. "
            "Returns image name, type, state, size, and storage container."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_list_networks",
        "description": (
            "List networks (VLANs) on a Prism Element cluster. "
            "Returns network name, VLAN ID, managed/unmanaged state, and IP pool configuration."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_get_metro_witness",
        "description": (
            "Get Metro Availability witness server configuration. "
            "Returns witness address, status, and cluster association."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_list_dr_snapshots",
        "description": (
            "List disaster recovery snapshots across remote sites. "
            "Returns snapshot IDs, PD names, remote site, and retention info."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    {
        "name": "pe_list_pd_replications",
        "description": (
            "List all active protection domain replications across the cluster. "
            "Returns replication status, progress, bandwidth, and remote site for all PDs."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {
                    "type": "string",
                    "description": "Prism Element CVM IP address or hostname",
                },
            },
            "required": ["pe_host"],
        },
    },
    # ─── Cluster services (write) ─────────────────────────────────────────────
    {
        "name": "pe_set_smtp_config",
        "description": (
            "Configure the SMTP relay on a Prism Element cluster (used for alert "
            "emails). Sets server address, port, sender address, and security mode."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {"type": "string", "description": "Prism Element CVM IP or hostname."},
                "address": {"type": "string", "description": "SMTP server address."},
                "port": {"type": "integer", "description": "SMTP server port (e.g. 25, 465, 587)."},
                "from_email_address": {"type": "string", "description": "Sender ('from') email address."},
                "secure_mode": {
                    "type": "string",
                    "enum": ["NONE", "STARTTLS", "SSL"],
                    "description": "Connection security mode. Default: NONE.",
                },
                "username": {"type": "string", "description": "Optional SMTP auth username."},
                "password": {"type": "string", "description": "Optional SMTP auth password."},
            },
            "required": ["pe_host", "address", "port"],
        },
    },
    # ─── Data protection (write) ──────────────────────────────────────────────
    {
        "name": "pe_create_protection_domain",
        "description": (
            "Create an (async DR) protection domain on a Prism Element cluster. "
            "A protection domain groups VMs for snapshot scheduling and replication."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {"type": "string", "description": "Prism Element CVM IP or hostname."},
                "name": {"type": "string", "description": "Protection domain name."},
            },
            "required": ["pe_host", "name"],
        },
    },
    {
        "name": "pe_protect_vms",
        "description": (
            "Add VMs to a protection domain on a Prism Element cluster so they are "
            "included in its snapshot/replication schedule."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {"type": "string", "description": "Prism Element CVM IP or hostname."},
                "pd_name": {"type": "string", "description": "Protection domain name."},
                "vm_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Names of VMs to add to the protection domain.",
                },
            },
            "required": ["pe_host", "pd_name", "vm_names"],
        },
    },
    {
        "name": "pe_create_pd_snapshot",
        "description": (
            "Take an out-of-band (manual) snapshot of a protection domain on a "
            "Prism Element cluster, optionally with a retention period."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {"type": "string", "description": "Prism Element CVM IP or hostname."},
                "pd_name": {"type": "string", "description": "Protection domain name."},
                "retention_seconds": {
                    "type": "integer",
                    "description": "Optional retention time in seconds before the snapshot expires.",
                },
            },
            "required": ["pe_host", "pd_name"],
        },
    },
    {
        "name": "pe_delete_protection_domain",
        "description": (
            "Delete a protection domain from a Prism Element cluster. Requires "
            "confirm=true. The protection domain must have no protected VMs AND no "
            "local snapshots — Prism rejects the delete with HTTP 422 ('has N local "
            "snapshot(s)') otherwise. Use pe_list_pd_snapshots and "
            "pe_delete_pd_snapshot to clear snapshots first."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {"type": "string", "description": "Prism Element CVM IP or hostname."},
                "pd_name": {"type": "string", "description": "Protection domain name to delete."},
                "confirm": {"type": "boolean", "description": "Must be true to proceed."},
            },
            "required": ["pe_host", "pd_name"],
        },
    },
    {
        "name": "pe_list_pd_snapshots",
        "description": (
            "List the local snapshots held by a protection domain on a Prism Element "
            "cluster. Returns snapshot IDs and state — the IDs needed to clear "
            "snapshots before deleting the protection domain."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {"type": "string", "description": "Prism Element CVM IP or hostname."},
                "pd_name": {"type": "string", "description": "Protection domain name."},
            },
            "required": ["pe_host", "pd_name"],
        },
    },
    {
        "name": "pe_delete_pd_snapshot",
        "description": (
            "Delete a single local snapshot from a protection domain on a Prism "
            "Element cluster. Requires confirm=true. Needed to clear snapshots before "
            "a protection domain can be deleted."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pe_host": {"type": "string", "description": "Prism Element CVM IP or hostname."},
                "pd_name": {"type": "string", "description": "Protection domain name."},
                "snapshot_id": {
                    "type": "string",
                    "description": "The snapshot ID to delete (from pe_list_pd_snapshots).",
                },
                "confirm": {"type": "boolean", "description": "Must be true to proceed."},
            },
            "required": ["pe_host", "pd_name", "snapshot_id"],
        },
    },
]


# ─── Tool Handlers ────────────────────────────────────────────────────────────


async def handle_pe_get_cluster_info(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Get cluster info from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    result = await client.pe_get(pe_host, "cluster")

    return {
        "name": result.get("name"),
        "clusterUuid": result.get("cluster_uuid"),
        "version": result.get("version"),
        "numNodes": result.get("num_nodes"),
        "storageType": result.get("storage_type"),
        "hypervisorTypes": result.get("hypervisor_types"),
        "clusterExternalIp": result.get("cluster_external_ipaddress"),
    }


async def handle_pe_list_vms(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """List VMs from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    count = arguments.get("count")

    # IPs are per NIC and only returned when NIC config is requested; there is
    # no top-level ip_addresses on a v2 VM. Reading one made every VM's IP list
    # empty (all 10 lab VMs, verified live on AOS 6.8.1).
    params = {"include_vm_nic_config": "true"}
    if count is not None:
        params["count"] = str(count)
    result = await client.pe_get(pe_host, "vms", params=params)
    entities = result.get("entities", [])

    return {
        "count": len(entities),
        "vms": [
            {
                "name": vm.get("name"),
                "uuid": vm.get("uuid"),
                "powerState": vm.get("power_state"),
                "numVcpus": vm.get("num_vcpus"),
                "memoryMb": vm.get("memory_mb"),
                "hostUuid": vm.get("host_uuid"),
                "ipAddresses": vm_ip_addresses(vm),
                "nics": [vm_nic_summary(n) for n in vm.get("vm_nics") or []],
            }
            for vm in entities
        ],
    }


def vm_ip_addresses(vm: dict[str, Any]) -> list[str]:
    """Every IP on a VM's NICs, de-duplicated, in NIC order."""
    ips: list[str] = []
    for nic in vm.get("vm_nics") or []:
        for ip in nic.get("ip_addresses") or ([nic["ip_address"]] if nic.get("ip_address") else []):
            if ip not in ips:
                ips.append(ip)
    return ips


def vm_nic_summary(nic: dict[str, Any]) -> dict[str, Any]:
    return {
        "macAddress": nic.get("mac_address"),
        "networkUuid": nic.get("network_uuid"),
        "ipAddresses": nic.get("ip_addresses") or ([nic["ip_address"]] if nic.get("ip_address") else []),
        "isConnected": nic.get("is_connected"),
    }


async def handle_pe_list_hosts(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """List hosts from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    result = await client.pe_list(pe_host, "hosts")
    entities = result.get("entities", [])

    return {
        "count": len(entities),
        "hosts": [
            {
                "name": h.get("name"),
                "uuid": h.get("uuid"),
                "hypervisorAddress": h.get("hypervisor_address"),
                "cvmAddress": h.get("controller_vm_backplane_ip"),
                "cpuModel": h.get("cpu_model"),
                "numCpuSockets": h.get("num_cpu_sockets"),
                "numCpuCores": h.get("num_cpu_cores"),
                "memoryCapacityGb": (h.get("memory_capacity_in_bytes", 0)) // (1024**3),
                "hypervisorType": h.get("hypervisor_type"),
            }
            for h in entities
        ],
    }


def _as_int(value: Any) -> int | None:
    """Normalise a Prism numeric stat to int.

    Prism returns several usage/capacity stats as strings ("241860689920")
    while sibling fields on the same entity are ints, so callers otherwise get
    inconsistent types for the same kind of value.
    """
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _container_erasure_coded(c: dict) -> Any:
    """Normalize the erasure-coding flag across v2 field variants.

    Some AOS builds expose a boolean ``erasure_coded``; others a string
    ``erasure_code`` (e.g. "off"/"on"/"none").
    """
    if "erasure_coded" in c:
        return c.get("erasure_coded")
    code = c.get("erasure_code")
    if isinstance(code, str):
        return code.strip().lower() not in ("", "off", "none", "disabled")
    return None


async def handle_pe_list_containers(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """List storage containers from Prism Element v2 API.

    The v2 resource is ``storage_containers``; ``containers`` returns 404.
    Entity fields are ``storage_container_uuid`` (not ``container_uuid``) and
    ``erasure_code`` (a string such as "off", not a boolean ``erasure_coded``).
    There is no ``storage_pool_uuid`` on this entity — verified against AOS
    6.8.1, where the key is absent entirely.
    """
    pe_host = arguments["pe_host"]
    result = await client.pe_list(pe_host, "storage_containers")
    entities = result.get("entities", [])

    return {
        "count": len(entities),
        "containers": [
            {
                "name": c.get("name"),
                "containerUuid": c.get("storage_container_uuid") or c.get("container_uuid") or c.get("id"),
                "clusterUuid": c.get("cluster_uuid"),
                "maxCapacityBytes": _as_int(c.get("max_capacity")),
                "usedBytes": _as_int((c.get("usage_stats") or {}).get("storage.usage_bytes")),
                "replicationFactor": c.get("replication_factor"),
                "compressionEnabled": c.get("compression_enabled"),
                # Raw value plus a normalised boolean: AOS reports this either way.
                "erasureCode": c.get("erasure_code"),
                "erasureCoded": _container_erasure_coded(c),
                "onDiskDedup": c.get("on_disk_dedup"),
                "markedForRemoval": c.get("marked_for_removal"),
            }
            for c in entities
        ],
    }


async def handle_pe_list_storage_pools(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """List storage pools from Prism Element.

    Storage pools are only exposed on the PE v1 API
    (``/api/nutanix/v1/storage_pools``); the v2.0 API returns 404 for this
    resource. The v1 payload uses camelCase keys (``storagePoolUuid``,
    ``usageStats``) rather than the snake_case used throughout v2; the
    snake_case fallbacks below are kept for other AOS builds. It also returns
    ``capacity`` and the usage stats as strings, hence ``_as_int``.
    """
    pe_host = arguments["pe_host"]
    result = await client.pe_v1_get(pe_host, "storage_pools")
    entities = result.get("entities", [])

    def _usage_bytes(sp: dict) -> Any:
        stats = sp.get("usageStats") or sp.get("usage_stats") or {}
        return stats.get("storage.usage_bytes")

    return {
        "count": len(entities),
        "storagePools": [
            {
                "name": sp.get("name"),
                "uuid": sp.get("storagePoolUuid") or sp.get("storage_pool_uuid"),
                "capacityBytes": _as_int(sp.get("capacity")),
                "usageBytes": _as_int(_usage_bytes(sp)),
                "reservedCapacityBytes": _as_int(sp.get("reservedCapacity")),
                "numDisks": len(sp.get("disks") or sp.get("diskUuids") or []),
                "markedForRemoval": sp.get("markedForRemoval"),
            }
            for sp in entities
        ],
    }


async def handle_pe_list_disks(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """List physical disks from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    result = await client.pe_list(pe_host, "disks")
    entities = result.get("entities", [])

    return {
        "count": len(entities),
        "disks": [
            {
                "id": d.get("id"),
                "uuid": d.get("disk_uuid"),
                "serialNumber": d.get("disk_hardware_config", {}).get("serial_number"),
                "storageTierName": d.get("storage_tier_name"),
                "diskStatus": d.get("disk_status"),
                "hostName": d.get("host_name"),
                "capacityBytes": d.get("disk_size"),
                "onlineStatus": d.get("online"),
            }
            for d in entities
        ],
    }


def _render_alert_text(text: Any, alert: dict[str, Any]) -> Any:
    """Fill known Prism v2 alert context placeholders in a single pass."""
    if not isinstance(text, str):
        return text
    types = alert.get("context_types")
    values = alert.get("context_values")
    if not isinstance(types, list) or not isinstance(values, list):
        return text
    context = {key: "" if value is None else str(value)
               for key, value in zip(types, values) if isinstance(key, str)}
    return re.sub(r"\{([^{}]+)\}", lambda match: context.get(match.group(1), match.group(0)), text)


async def handle_pe_list_alerts(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """List alerts from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    resolved = arguments.get("resolved", False)
    count = arguments.get("count", 50)

    params: dict[str, str] = {"count": str(count)}
    if not resolved:
        params["resolved"] = "false"

    result = await client.pe_get(pe_host, "alerts", params=params)
    entities = result.get("entities", [])

    return {
        "count": len(entities),
        "alerts": [
            {
                "id": a.get("id"),
                "alertTitle": _render_alert_text(a.get("alert_title"), a),
                "severity": a.get("severity"),
                "message": _render_alert_text(a.get("message"), a),
                "resolved": a.get("resolved"),
                "createdTimeStamp": a.get("created_time_stamp_in_usecs"),
                "affectedEntities": a.get("affected_entities", []),
            }
            for a in entities
        ],
    }


async def handle_pe_list_protection_domains(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """List protection domains from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    result = await client.pe_list(pe_host, "protection_domains")
    entities = result.get("entities", [])

    return {
        "count": len(entities),
        "protectionDomains": [
            {
                "name": pd.get("name"),
                "active": pd.get("active"),
                "cronSchedules": pd.get("cron_schedules", []),
                "replicationLinks": pd.get("replication_links", []),
                "vmCount": len(pd.get("vms", [])),
            }
            for pd in entities
        ],
    }


async def handle_pe_list_snapshots(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """List snapshots for a protection domain from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    pd_name = arguments["protection_domain"]

    result = await client.pe_get(pe_host, f"protection_domains/{pd_name}/dr_snapshots")
    entities = result.get("entities", [])

    return {
        "count": len(entities),
        "snapshots": [
            {
                "snapshotId": s.get("snapshot_id"),
                "createdTimestamp": s.get("snapshot_create_time_usecs"),
                "expiryTimestamp": s.get("snapshot_expiry_time_usecs"),
                "state": s.get("state"),
            }
            for s in entities
        ],
    }


# ─── System Configuration Handlers (Issue #16) ───────────────────────────────


async def handle_pe_get_auth_config(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Get authentication configuration from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    result = await client.pe_get(pe_host, "authconfig")

    # v2 answers snake_case (auth_type_list/directory_list, AOS 6.8.1); the
    # camelCase names are kept as a fallback for older releases.
    directory_list = result.get("directory_list") or result.get("directoryList") or []
    return {
        "authTypes": result.get("auth_type_list") or result.get("authTypeList") or [],
        "directories": [
            {
                "name": d.get("name"),
                "directoryType": d.get("directory_type"),
                "domain": d.get("domain"),
                "directoryUrl": d.get("directory_url"),
                "connectionType": d.get("connection_type"),
                "groupSearchType": d.get("group_search_type"),
            }
            for d in directory_list
        ],
    }


async def handle_pe_get_smtp_config(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Get SMTP server configuration from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    result = await client.pe_get(pe_host, "cluster/smtp")

    return {
        "address": result.get("address"),
        "port": result.get("port"),
        "username": result.get("username"),
        "secureMode": result.get("secure_mode"),
        "fromEmailAddress": result.get("from_email_address"),
        "emailStatus": result.get("email_status"),
    }


async def handle_pe_get_snmp_config(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Get SNMP configuration from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    result = await client.pe_get(pe_host, "snmp")

    return {
        "enabled": result.get("enabled"),
        "traps": [
            {
                "address": t.get("address"),
                "port": t.get("port"),
                "communityString": t.get("community_string"),
                "version": t.get("version"),
                "inform": t.get("inform"),
            }
            for t in result.get("trap_list", [])
        ],
        "users": [
            {
                "username": u.get("username"),
                "authType": u.get("auth_type"),
                "privType": u.get("priv_type"),
            }
            for u in result.get("user_list", [])
        ],
        "transports": [
            {
                "port": tr.get("port"),
                "protocol": tr.get("protocol"),
            }
            for tr in result.get("transport_list", [])
        ],
    }


async def handle_pe_get_syslog_config(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Get remote syslog server configuration from Prism Element.

    There is no v1 or v2 route for this on AOS 6.8.1 — every documented
    remote_syslog_servers / rsyslog_configs path returns 404 — so this goes
    through the v3 groups API, the only surface that accepts the entity type.

    KNOWN LIMITATION (issue #4): on AOS 6.8.1 that surface never actually
    returns the entity. A syslog server configured via `ncli rsyslog-config
    add-server` is visible to `ncli` but reports as zero through v3 groups AND
    through /v3/remote_syslog_servers/list, on both the CVM and the cluster
    VIP. The configuration appears to live in Zeus and to be readable only via
    ncli. An empty result therefore does NOT prove syslog is unconfigured, so
    it is returned with an explicit caveat rather than a bare zero — a silent
    zero would read as a verified negative in an as-built or compliance audit.
    """
    pe_host = arguments["pe_host"]
    result = await client.pe_v3_groups(pe_host, "remote_syslog_server")

    servers: list[dict[str, Any]] = []
    for group in result.get("group_results") or []:
        for entity in group.get("entity_results") or []:
            # Each attribute arrives as {"name": ..., "values": [{"values": [v]}]}.
            record: dict[str, Any] = {"entityId": entity.get("entity_id")}
            for field in entity.get("data") or []:
                values = field.get("values") or []
                flat = values[0].get("values") if values else None
                if isinstance(flat, list) and len(flat) == 1:
                    flat = flat[0]
                record[field.get("name")] = flat
            servers.append(record)

    if not servers:
        # Not a verified negative — see the KNOWN LIMITATION above.
        return {
            "count": 0,
            "servers": [],
            "note": (
                "No syslog servers were returned, but this is NOT proof that none are "
                "configured. On AOS 6.8.1 this API never reports syslog servers even when "
                "`ncli rsyslog-config ls-servers` shows them (issue #4). Confirm with ncli "
                "on a CVM before treating this as evidence that remote logging is absent."
            ),
        }

    return {"count": len(servers), "servers": servers}


async def handle_pe_get_alert_email_config(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Get alert email notification configuration from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    result = await client.pe_get(pe_host, "alerts/configuration")

    return {
        "emailContactList": result.get("email_contact_list", []),
        "enable": result.get("enable"),
        "enableDefaultNutanixEmail": result.get("enable_default_nutanix_email"),
        "enableEmailDigest": result.get("enable_email_digest"),
    }


async def handle_pe_get_nfs_whitelists(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Get NFS whitelist configuration from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    result = await client.pe_get(pe_host, "cluster/nfs_whitelist")

    # Endpoint returns a list directly or wrapped
    nfs_whitelist = result if isinstance(result, list) else result.get("nfs_whitelist_address", result.get("whitelist", []))
    return {
        "count": len(nfs_whitelist) if isinstance(nfs_whitelist, list) else 0,
        "whitelists": nfs_whitelist,
    }


async def handle_pe_get_licensing_info(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Get licensing information from Prism Element v1 API.

    The payload nests everything under "licenseDTO"; reading the top level
    yields all-None. Enabled features come from allowanceMap, a dict of
    feature key -> {displayName, boolValue: {boolValue: bool}}.
    """
    pe_host = arguments["pe_host"]
    result = await client.pe_v1_get(pe_host, "license")
    dto = result.get("licenseDTO") or {}

    enabled = []
    for key, allowance in (dto.get("allowanceMap") or {}).items():
        if not isinstance(allowance, dict):
            continue
        inner = allowance.get("boolValue") or {}
        if inner.get("boolValue") is True:
            enabled.append(allowance.get("displayName") or key)

    return {
        "category": dto.get("category"),
        "subCategory": dto.get("subCategory"),
        "licenseClass": dto.get("licenseClass"),
        "clusterExpiryUsecs": dto.get("clusterExpiryUsecs"),
        "enabledFeatures": sorted(enabled),
    }


# ─── Data Protection Handlers (Issue #17) ────────────────────────────────────


async def handle_pe_get_protection_domain(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Get detailed protection domain config from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    pd_name = arguments["name"]

    result = await client.pe_get(pe_host, f"protection_domains/{pd_name}")

    return {
        "name": result.get("name"),
        "active": result.get("active"),
        "cronSchedules": result.get("cron_schedules", []),
        "replicationLinks": result.get("replication_links", []),
        "vms": [
            {
                "vmName": vm.get("vm_name"),
                "vmId": vm.get("vm_id"),
                "consistencyGroup": vm.get("consistency_group_name"),
            }
            for vm in result.get("vms", [])
        ],
        "nfsFiles": result.get("nfs_files", []),
        "volumeGroups": result.get("volume_groups", []),
        "markedForRemoval": result.get("marked_for_removal"),
    }


async def handle_pe_list_remote_sites(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """List remote sites (DR partners) from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    result = await client.pe_list(pe_host, "remote_sites")
    entities = result.get("entities", [])

    return {
        "count": len(entities),
        "remoteSites": [
            {
                "name": rs.get("name"),
                "uuid": rs.get("uuid"),
                "remoteIpPorts": rs.get("remote_ip_ports", {}),
                "capabilities": rs.get("capabilities", []),
                "compressionEnabled": rs.get("compression_enabled"),
                "bandwidthPolicyEnabled": rs.get("bandwidth_policy_enabled"),
                "maxBandwidthMbps": rs.get("max_bandwidth_kbps", 0) // 1024 if rs.get("max_bandwidth_kbps") else None,
                "proxyEnabled": rs.get("proxy_enabled"),
                "sshEnabled": rs.get("ssh_enabled"),
                "vstoreMapping": rs.get("vstore_name_map", {}),
            }
            for rs in entities
        ],
    }


async def handle_pe_get_replication_status(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Get replication status for a protection domain from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    pd_name = arguments["protection_domain"]

    result = await client.pe_get(pe_host, f"protection_domains/{pd_name}/replications")
    entities = result.get("entities", [])

    return {
        "count": len(entities),
        "replications": [
            {
                "id": r.get("id"),
                "protectionDomainName": r.get("protection_domain_name"),
                "remoteSiteName": r.get("remote_site_name"),
                "snapshotId": r.get("snapshot_id"),
                "status": r.get("replication_status"),
                "completedPercentage": r.get("completed_percentage"),
                "completedBytes": r.get("completed_bytes"),
                "totalBytes": r.get("total_bytes"),
            }
            for r in entities
        ],
    }


async def handle_pe_list_unprotected_vms(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """List VMs not in any protection domain from Prism Element v2 API."""
    pe_host = arguments["pe_host"]

    # Use the native v2 endpoint for unprotected VMs
    result = await client.pe_list(pe_host, "protection_domains/unprotected_vms")
    entities = result.get("entities", [])

    return {
        "unprotectedCount": len(entities),
        "unprotectedVms": [
            {
                "name": vm.get("vm_name") or vm.get("name"),
                "uuid": vm.get("vm_id") or vm.get("uuid"),
                "powerState": vm.get("power_state"),
                "hostUuid": vm.get("host_uuid"),
            }
            for vm in entities
        ],
    }


# ─── Host Detail Handlers (Issue #18) ────────────────────────────────────────


async def handle_pe_get_host_disks(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Get physical disk inventory for a specific host from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    host_uuid = arguments["host_uuid"]

    # There is no hosts/{uuid}/host_disks subresource on AOS 6.8.1 — it 404s.
    # The disks collection filtered by host_ids is the route that works.
    result = await client.pe_get(pe_host, "disks/", params={"host_ids": host_uuid})
    entities = result.get("entities", [])

    return {
        "hostUuid": host_uuid,
        "count": len(entities),
        "disks": [
            {
                "id": d.get("id"),
                "uuid": d.get("disk_uuid"),
                "serialNumber": d.get("disk_hardware_config", {}).get("serial_number"),
                "model": d.get("disk_hardware_config", {}).get("model"),
                "firmware": d.get("disk_hardware_config", {}).get("current_firmware_version"),
                "vendor": d.get("disk_hardware_config", {}).get("vendor"),
                "storageTierName": d.get("storage_tier_name"),
                "diskStatus": d.get("disk_status"),
                "capacityBytes": d.get("disk_size"),
                "onlineStatus": d.get("online"),
                "mountPath": d.get("mount_path"),
                "location": d.get("location"),
            }
            for d in entities
        ],
    }


async def handle_pe_get_host_nics(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Get network interface details for a specific host from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    host_uuid = arguments["host_uuid"]

    # This endpoint returns a bare JSON list, not an {"entities": [...]} envelope.
    result = await client.pe_get(pe_host, f"hosts/{host_uuid}/host_nics")
    entities = result if isinstance(result, list) else result.get("entities", [])

    return {
        "hostUuid": host_uuid,
        "count": len(entities),
        "nics": [
            {
                "name": n.get("name"),
                "uuid": n.get("uuid"),
                "macAddress": n.get("mac_address"),
                "ipv4Addresses": n.get("ipv4_addresses") or [],
                "ipv6Addresses": n.get("ipv6_addresses") or [],
                "linkSpeedMbps": n.get("link_speed_in_kbps", 0) // 1000 if n.get("link_speed_in_kbps") else None,
                "mtu": n.get("mtu_in_bytes"),
                "interfaceStatus": n.get("status"),
                "dhcpEnabled": n.get("dhcp_enabled"),
                "switchManagementAddress": n.get("switch_management_ip"),
                "switchPortId": n.get("switch_port_id"),
                "switchVlanId": n.get("switch_vlan_id"),
            }
            for n in entities
        ],
    }


async def handle_pe_list_cvms(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """List Controller VMs (CVMs) from Prism Element v2 API."""
    pe_host = arguments["pe_host"]

    # The v2 /vms endpoint ignores filter_criteria=is_cvm==true and never lists
    # CVMs, so the old query returned the GUEST VMs labelled as CVMs. v1 /vms
    # includes the CVM and marks it controllerVm (verified on AOS 6.8.1).
    result = await client.pe_v1_get(pe_host, "vms")
    entities = [vm for vm in result.get("entities", []) if vm.get("controllerVm")]

    return {
        "count": len(entities),
        "cvms": [
            {
                "name": vm.get("vmName"),
                "uuid": vm.get("uuid"),
                "powerState": vm.get("powerState"),
                "memoryMb": vm["memoryCapacityInBytes"] // (1024 * 1024)
                if vm.get("memoryCapacityInBytes") is not None else None,
                "numVcpus": vm.get("numVCpus"),
                "hostName": vm.get("hostName"),
                "hostUuid": vm.get("hostUuid"),
                "ipAddresses": vm.get("ipAddresses") or [],
            }
            for vm in entities
        ],
    }


# ─── Volume Group Handlers (Issue #19) ───────────────────────────────────────


async def handle_pe_list_volume_groups(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """List volume groups from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    result = await client.pe_list(pe_host, "volume_groups")
    entities = result.get("entities", [])

    return {
        "count": len(entities),
        "volumeGroups": [
            {
                "name": vg.get("name"),
                "uuid": vg.get("uuid"),
                "diskList": [
                    {
                        "index": d.get("index"),
                        "sizeMb": d.get("vmdisk_size_mb"),
                        "storageContainerUuid": d.get("storage_container_uuid"),
                    }
                    for d in vg.get("disk_list", [])
                ],
                "iscsiTarget": vg.get("iscsi_target"),
                "attachedVmUuids": vg.get("attachment_list", []),
                "flashModeEnabled": vg.get("flash_mode_enabled"),
            }
            for vg in entities
        ],
    }


async def handle_pe_get_volume_group(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Get detailed volume group config from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    vg_uuid = arguments["uuid"]

    result = await client.pe_get(pe_host, f"volume_groups/{vg_uuid}")

    return {
        "name": result.get("name"),
        "uuid": result.get("uuid"),
        "description": result.get("description"),
        "diskList": [
            {
                "index": d.get("index"),
                "sizeMb": d.get("vmdisk_size_mb"),
                "storageContainerUuid": d.get("storage_container_uuid"),
                "vmdiskUuid": d.get("vmdisk_uuid"),
            }
            for d in result.get("disk_list", [])
        ],
        "iscsiTarget": result.get("iscsi_target"),
        "attachmentList": result.get("attachment_list", []),
        "flashModeEnabled": result.get("flash_mode_enabled"),
        "createdTimestamp": result.get("created_time_stamp_in_usecs"),
    }


# ─── Health Check Handlers (Issue #20) ───────────────────────────────────────


async def handle_pe_get_cluster_health(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Get cluster health and domain fault tolerance status from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    result = await client.pe_get(pe_host, "cluster/domain_fault_tolerance_status")

    # The endpoint returns a bare list of per-domain entries; some AOS versions
    # wrap it in a dict. Accept both rather than assuming a mapping.
    if isinstance(result, dict):
        domain_statuses = result.get("domain_fault_tolerance_status", result)
    else:
        domain_statuses = result

    if not isinstance(domain_statuses, list):
        return {"faultToleranceStatus": domain_statuses}

    domains = []
    for status in domain_statuses:
        components = []
        for name, component in (status.get("component_fault_tolerance_status") or {}).items():
            if not isinstance(component, dict):
                continue
            # "details" is null for healthy components.
            details = component.get("details") or {}
            components.append(
                {
                    "componentType": component.get("component_type") or name,
                    "failuresTolerable": component.get("number_of_failures_tolerable"),
                    "message": details.get("message"),
                    "underComputation": component.get("under_computation"),
                    "lastUpdatedTimestamp": component.get("last_updated_time_in_usecs"),
                }
            )
        components.sort(key=lambda c: c["componentType"] or "")

        tolerable = [
            c["failuresTolerable"] for c in components if isinstance(c["failuresTolerable"], int)
        ]
        domains.append(
            {
                "domainType": status.get("domain_type") or status.get("type"),
                # A domain is only as resilient as its weakest component.
                "minFailuresTolerable": min(tolerable) if tolerable else None,
                "underReplicatedDataBytes": status.get("cluster_under_replicated_data_bytes"),
                "nonFaultTolerantEntries": status.get("cluster_non_fault_tolerant_entries"),
                "components": components,
            }
        )

    return {"count": len(domains), "faultToleranceStatus": domains}


async def handle_pe_list_health_checks(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """List health check definitions from Prism Element v2 API.

    This endpoint describes the checks (enabled, schedule, alert severities);
    it carries no per-check results, so none are reported.
    """
    pe_host = arguments["pe_host"]
    result = await client.pe_list(pe_host, "health_checks")
    entities = result.get("entities", result.get("health_check_list", []))

    if isinstance(entities, list):
        return {
            "count": len(entities),
            "healthChecks": [
                {
                    "id": hc.get("id"),
                    "name": hc.get("name"),
                    "description": hc.get("description"),
                    "affectedEntityTypes": hc.get("affected_entity_types", []),
                    "checkType": hc.get("check_type"),
                    "enabled": hc.get("enabled"),
                    "scheduleIntervalSecs": hc.get("schedule_interval_in_secs"),
                    "alertSeverities": [
                        t.get("severity") for t in hc.get("severity_threshold_infos") or []
                        if t.get("enabled")
                    ],
                }
                for hc in entities
            ],
        }
    return {"healthChecks": entities}


# ─── Additional Handlers (AsBuiltReport parity) ──────────────────────────────


async def handle_pe_list_images(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """List images (ISOs, disk images) from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    result = await client.pe_list(pe_host, "images")
    entities = result.get("entities", [])
    # v2 images carry storage_container_uuid only; there is no name or
    # source_uri field on AOS 6.8.1.
    containers = await client.pe_list(pe_host, "storage_containers")
    container_names = {
        c.get("storage_container_uuid"): c.get("name") for c in containers.get("entities", [])
    }

    return {
        "count": len(entities),
        "images": [
            {
                "name": img.get("name"),
                "uuid": img.get("uuid"),
                "imageType": img.get("image_type"),
                "imageState": img.get("image_state"),
                "sizeMb": round(img.get("vm_disk_size", 0) / (1024 * 1024), 1) if img.get("vm_disk_size") else None,
                "storageContainerUuid": img.get("storage_container_uuid"),
                "storageContainerName": container_names.get(img.get("storage_container_uuid")),
                "createdTimestamp": img.get("created_time_in_usecs"),
                "updatedTimestamp": img.get("updated_time_in_usecs"),
            }
            for img in entities
        ],
    }


async def handle_pe_list_networks(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """List networks (VLANs) from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    result = await client.pe_list(pe_host, "networks")
    entities = result.get("entities", [])

    return {
        "count": len(entities),
        "networks": [
            {
                "name": net.get("name"),
                "uuid": net.get("uuid"),
                "vlanId": net.get("vlan_id"),
                "vswitchName": net.get("vswitch_name"),
                "ipamEnabled": (net.get("ip_config") or {}).get("ipam_enabled"),
                "ipConfig": {
                    "networkAddress": net.get("ip_config", {}).get("network_address") if net.get("ip_config") else None,
                    "prefixLength": net.get("ip_config", {}).get("prefix_length") if net.get("ip_config") else None,
                    "defaultGateway": net.get("ip_config", {}).get("default_gateway") if net.get("ip_config") else None,
                    "dhcpServerAddress": net.get("ip_config", {}).get("dhcp_server_address") if net.get("ip_config") else None,
                    "poolList": net.get("ip_config", {}).get("pool", []) if net.get("ip_config") else [],
                } if net.get("ip_config") else None,
            }
            for net in entities
        ],
    }


async def handle_pe_get_metro_witness(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Get Metro Availability witness server configuration from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    try:
        result = await client.pe_get(pe_host, "cluster/metro_witness")
    except NutanixAPIError as e:
        # A cluster with no metro availability configured answers HTTP 412
        # rather than an empty body. That is "not configured", not a failure.
        if e.status_code == 412:
            return {"configured": False, "witness": None}
        raise

    # May return a witness object or empty dict if not configured
    if not result or (isinstance(result, dict) and not result.get("witness_address")):
        return {"configured": False, "witness": None}

    return {
        "configured": True,
        "witness": {
            "witnessAddress": result.get("witness_address"),
            "clusterUuid": result.get("cluster_uuid"),
            "witnessState": result.get("witness_state"),
            "hasWitness": result.get("has_witness"),
        },
    }


async def handle_pe_list_dr_snapshots(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """List DR snapshots across remote sites from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    result = await client.pe_list(pe_host, "remote_sites/dr_snapshots")
    entities = result.get("entities", [])

    return {
        "count": len(entities),
        "drSnapshots": [
            {
                "snapshotId": snap.get("snapshot_id"),
                "protectionDomainName": snap.get("protection_domain_name"),
                "state": snap.get("state"),
                "consistencyGroups": snap.get("consistency_groups") or [],
                "vmNames": [v.get("vm_name") for v in snap.get("vms") or []],
                "createdTimestamp": snap.get("snapshot_create_time_usecs"),
                "expirationTimestamp": snap.get("snapshot_expiry_time_usecs"),
                "sizeBytes": snap.get("size_in_bytes"),
            }
            for snap in entities
        ],
    }


async def handle_pe_list_pd_replications(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """List all active protection domain replications from Prism Element v2 API."""
    pe_host = arguments["pe_host"]
    result = await client.pe_list(pe_host, "protection_domains/replications")
    entities = result.get("entities", [])

    return {
        "count": len(entities),
        "replications": [
            {
                "id": r.get("id"),
                "protectionDomainName": r.get("protection_domain_name"),
                "remoteSiteName": r.get("remote_site_name"),
                "snapshotId": r.get("snapshot_id"),
                "status": r.get("replication_status"),
                "completedPercentage": r.get("completed_percentage"),
                "completedBytes": r.get("completed_bytes"),
                "totalBytes": r.get("total_bytes"),
                "replicatingVms": r.get("replicating_vms", []),
            }
            for r in entities
        ],
    }


# ─── Cluster services (write) handlers ────────────────────────────────────────


async def handle_pe_set_smtp_config(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Configure the SMTP relay on a Prism Element cluster."""
    pe_host = arguments["pe_host"]
    body: dict[str, Any] = {
        "address": arguments["address"],
        "port": arguments["port"],
        "secure_mode": arguments.get("secure_mode", "NONE"),
    }
    if arguments.get("from_email_address"):
        body["from_email_address"] = arguments["from_email_address"]
    if arguments.get("username"):
        body["username"] = arguments["username"]
    if arguments.get("password"):
        body["password"] = arguments["password"]

    await client.pe_put(pe_host, "cluster/smtp", body=body)
    return {"status": "smtp_config_updated", "address": arguments["address"]}


# ─── Data protection (write) handlers ─────────────────────────────────────────


async def handle_pe_create_protection_domain(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Create a protection domain on a Prism Element cluster."""
    pe_host = arguments["pe_host"]
    name = arguments["name"]
    await client.pe_post(pe_host, "protection_domains", body={"value": name})
    return {"status": "protection_domain_created", "name": name}


async def handle_pe_protect_vms(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Add VMs to a protection domain on a Prism Element cluster."""
    pe_host = arguments["pe_host"]
    pd_name = arguments["pd_name"]
    vm_names = arguments["vm_names"]
    await client.pe_post(
        pe_host,
        f"protection_domains/{pd_name}/protect_vms",
        body={"names": vm_names},
    )
    return {"status": "vms_protected", "pd_name": pd_name, "vm_names": vm_names}


async def handle_pe_create_pd_snapshot(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Take an out-of-band snapshot of a protection domain."""
    pe_host = arguments["pe_host"]
    pd_name = arguments["pd_name"]
    body: dict[str, Any] = {}
    if arguments.get("retention_seconds") is not None:
        body["snapshot_retention_time_secs"] = arguments["retention_seconds"]
    await client.pe_post(
        pe_host,
        f"protection_domains/{pd_name}/oob_schedules",
        body=body,
    )
    return {"status": "pd_snapshot_initiated", "pd_name": pd_name}


async def handle_pe_delete_protection_domain(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Delete a protection domain from a Prism Element cluster (confirm-guarded)."""
    pe_host = arguments["pe_host"]
    pd_name = arguments["pd_name"]
    if not arguments.get("confirm", False):
        return {
            "status": "error",
            "message": "Deletion not confirmed. Set 'confirm: true' to proceed.",
        }
    await client.pe_delete(pe_host, f"protection_domains/{pd_name}")
    return {"status": "protection_domain_deleted", "pd_name": pd_name}


async def handle_pe_list_pd_snapshots(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """List a protection domain's local snapshots."""
    pe_host = arguments["pe_host"]
    pd_name = arguments["pd_name"]
    result = await client.pe_get(pe_host, f"protection_domains/{pd_name}/dr_snapshots")
    entities = result.get("entities", [])

    return {
        "count": len(entities),
        "pdName": pd_name,
        "snapshots": [
            {
                "snapshotId": s.get("snapshot_id"),
                "state": s.get("state"),
                "createTimeUsecs": s.get("snapshot_create_time_usecs"),
                "expiryTimeUsecs": s.get("snapshot_expiry_time_usecs"),
                "sizeBytes": s.get("size_in_bytes"),
            }
            for s in entities
        ],
    }


async def handle_pe_delete_pd_snapshot(client: NutanixClient, arguments: dict[str, Any]) -> dict[str, Any]:
    """Delete a single local snapshot from a protection domain (confirm-guarded)."""
    pe_host = arguments["pe_host"]
    pd_name = arguments["pd_name"]
    snapshot_id = arguments["snapshot_id"]
    if not arguments.get("confirm", False):
        return {
            "status": "error",
            "message": "Deletion not confirmed. Set 'confirm: true' to proceed.",
        }
    await client.pe_delete(pe_host, f"protection_domains/{pd_name}/dr_snapshots/{snapshot_id}")
    return {
        "status": "pd_snapshot_deleted",
        "pd_name": pd_name,
        "snapshot_id": snapshot_id,
    }


# ─── Handler Dispatch ─────────────────────────────────────────────────────────

PE_HANDLERS: dict[str, Any] = {
    "pe_get_cluster_info": handle_pe_get_cluster_info,
    "pe_list_vms": handle_pe_list_vms,
    "pe_list_hosts": handle_pe_list_hosts,
    "pe_list_containers": handle_pe_list_containers,
    "pe_list_storage_pools": handle_pe_list_storage_pools,
    "pe_list_disks": handle_pe_list_disks,
    "pe_list_alerts": handle_pe_list_alerts,
    "pe_list_protection_domains": handle_pe_list_protection_domains,
    "pe_list_snapshots": handle_pe_list_snapshots,
    # Issue #16: System Configuration
    "pe_get_auth_config": handle_pe_get_auth_config,
    "pe_get_smtp_config": handle_pe_get_smtp_config,
    "pe_get_snmp_config": handle_pe_get_snmp_config,
    "pe_get_syslog_config": handle_pe_get_syslog_config,
    "pe_get_alert_email_config": handle_pe_get_alert_email_config,
    "pe_get_nfs_whitelists": handle_pe_get_nfs_whitelists,
    "pe_get_licensing_info": handle_pe_get_licensing_info,
    # Issue #17: Data Protection
    "pe_get_protection_domain": handle_pe_get_protection_domain,
    "pe_list_remote_sites": handle_pe_list_remote_sites,
    "pe_get_replication_status": handle_pe_get_replication_status,
    "pe_list_unprotected_vms": handle_pe_list_unprotected_vms,
    # Issue #18: Host Details
    "pe_get_host_disks": handle_pe_get_host_disks,
    "pe_get_host_nics": handle_pe_get_host_nics,
    "pe_list_cvms": handle_pe_list_cvms,
    # Issue #19: Volume Groups
    "pe_list_volume_groups": handle_pe_list_volume_groups,
    "pe_get_volume_group": handle_pe_get_volume_group,
    # Issue #20: Health Checks
    "pe_get_cluster_health": handle_pe_get_cluster_health,
    "pe_list_health_checks": handle_pe_list_health_checks,
    # AsBuiltReport parity
    "pe_list_images": handle_pe_list_images,
    "pe_list_networks": handle_pe_list_networks,
    "pe_get_metro_witness": handle_pe_get_metro_witness,
    "pe_list_dr_snapshots": handle_pe_list_dr_snapshots,
    "pe_list_pd_replications": handle_pe_list_pd_replications,
    # Cluster services (write)
    "pe_set_smtp_config": handle_pe_set_smtp_config,
    # Data protection (write)
    "pe_create_protection_domain": handle_pe_create_protection_domain,
    "pe_protect_vms": handle_pe_protect_vms,
    "pe_create_pd_snapshot": handle_pe_create_pd_snapshot,
    "pe_delete_protection_domain": handle_pe_delete_protection_domain,
    "pe_list_pd_snapshots": handle_pe_list_pd_snapshots,
    "pe_delete_pd_snapshot": handle_pe_delete_pd_snapshot,
}
