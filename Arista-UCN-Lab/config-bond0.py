#!/usr/bin/env python3
"""Configure untagged H1/H2/H3/EXT1 data ports on Arista Cert's MASTER-ucn.clab.yml.

Run on the Kubuntu Docker host (Python 3 + docker CLI). Dry-run by default.
Only intended for these disposable Containerlab hosts. No restart/redeploy.
"""
import argparse
import json
import shlex
import subprocess
import sys

HOSTS = {
    "H1": ("eth1", "eth2"),
    "H2": ("eth1",),
    "EXT1": ("eth1",),
    "H3": ("eth1", "eth2"),
}
HOST_IDS = {"H1": 11, "H2": 12, "H3": 13, "EXT1": 14}
KEEP = {"lo", "eth0"}
# Recognized virtual devices inside disposable lab containers.
VIRTUAL = {"vlan", "bond", "bridge", "vrf", "dummy", "macvlan", "ipvlan"}
LOWER_TYPES = {"vlan", "macvlan", "ipvlan"}


def run(*args):
    r = subprocess.run(args, text=True, capture_output=True)
    if r.returncode:
        raise RuntimeError(f"{shlex.join(args)}: {r.stderr.strip() or 'exit ' + str(r.returncode)}")
    return r.stdout


def docker_ip(host, *args):
    return run("docker", "exec", "-u", "0", host, "ip", *args)


def read_json(host, *args):
    return json.loads(docker_ip(host, "-j", *args) or "[]")


def kind(link):
    return link.get("linkinfo", {}).get("info_kind", "")


def plan(links, physical):
    """Return scoped commands without ever deleting the physical veths."""
    items = {x["ifname"]: x for x in links}
    required = KEEP | set(physical)
    if missing := required - items.keys():
        raise RuntimeError(f"Expected interfaces missing: {', '.join(sorted(missing))}. "
                           "Check namespace or topology; refusing reset.")
    by_index = {x["ifindex"]: x["ifname"] for x in links}
    graph = {name: set() for name in items}
    parents = {}

    def name_of(value):
        return by_index.get(value) if isinstance(value, int) else value

    def attach(a, b):
        if b in graph and a != b:
            graph[a].add(b)
            graph[b].add(a)

    for name, item in items.items():
        master = name_of(item.get("master"))
        attach(name, master)
        # Do not treat a physical veth's remote ifindex as a local parent.
        if kind(item) in LOWER_TYPES and "link_netnsid" not in item:
            lower = name_of(item.get("link", item.get("link_index")))
            if lower not in items:
                raise RuntimeError(f"Cannot resolve lower interface of {name}; refusing reset.")
            parents[name] = lower
            attach(name, lower)

    def closure(seeds):
        visited, pending = set(seeds), list(seeds)
        while pending:
            for neighbor in graph[pending.pop()] - visited:
                visited.add(neighbor)
                pending.append(neighbor)
        return visited

    protected = closure(KEEP)
    if set(physical) & protected:
        raise RuntimeError("A data port shares a bond/bridge/VRF/VLAN with management. "
                           "Refusing reset to protect eth0/lo.")

    # Include both attached and detached recognized data-only virtual devices.
    virtual = {name for name, x in items.items()
               if name not in required and name not in protected and kind(x) in VIRTUAL}
    targets = set(physical) | virtual
    unknown = closure(targets) - targets
    if unknown:
        raise RuntimeError(f"Unsupported device connected to data-plane: {', '.join(sorted(unknown))}. "
                           "Inspect manually; refusing reset.")

    # A VLAN on top of bond0 must be removed before bond0 itself.
    def depth(name):
        seen = set()
        while name in parents:
            if name in seen:
                raise RuntimeError("Interface dependency cycle")
            seen.add(name)
            name = parents[name]
        return len(seen)

    order = sorted(virtual, key=lambda name: (-depth(name), name))
    commands = []
    # Deactivate both physical and virtual interfaces before removing state.
    for name in list(physical) + order:
        commands.append(("link", "set", "dev", name, "down"))
    for name in order + list(physical):
        commands += [
            ("-4", "route", "flush", "table", "all", "dev", name),
            ("-6", "route", "flush", "table", "all", "dev", name),
            ("addr", "flush", "dev", name),
            ("neigh", "flush", "dev", name),
        ]
    for name in list(physical) + order:
        if name_of(items[name].get("master")) in targets:
            commands.append(("link", "set", "dev", name, "nomaster"))
    for name in order:
        commands.append(("link", "delete", "dev", name))

    ignored = set(items) - protected - targets
    if ignored:
        raise RuntimeError(f"Unrecognized extra interfaces: {', '.join(sorted(ignored))}. "
                           "Inspect manually; refusing reset.")
    return commands, virtual


def management_snapshot(host):
    link = read_json(host, "addr", "show", "dev", "eth0")[0]
    # Ignore dynamic counters and lease lifetimes.
    addresses = sorted((a.get("family", ""), a.get("local", ""), a.get("prefixlen", 0))
                       for a in link.get("addr_info", []))
    routes = []
    for family in ("-4", "-6"):
        for route in read_json(host, family, "route", "show", "table", "all", "dev", "eth0"):
            routes.append(json.dumps({k: v for k, v in route.items()
                                      if k not in {"expires", "cache", "used"}}, sort_keys=True))
    return (link.get("address"), link.get("mtu"), "UP" in link.get("flags", []),
            addresses, sorted(routes))


def preflight(host, physical):
    image = run("docker", "inspect", "--format", "{{.State.Running}} {{.Config.Image}}", host).strip()
    if not image.startswith("true ") or "netshoot" not in image.split(" ", 1)[1]:
        raise RuntimeError(f"{host} must be a running netshoot lab container (found {image!r}).")
    namespaces = docker_ip(host, "netns", "list").strip()
    if namespaces:
        raise RuntimeError("Named network namespaces found; inspect/remove or move data ports "
                           f"back first: {namespaces!r}. No automatic namespace deletion.")
    links = read_json(host, "-d", "link", "show")
    for item in links:
        name = item["ifname"]
        if name in KEEP or name in physical:
            continue
        if name == "bond0" and kind(item) == "bond":
            continue
        if kind(item) == "vlan" and name in {f"{dev}.{vid}" for dev in (*physical, "bond0") for vid in (110, 120)}:
            continue
        raise RuntimeError(f"Unexpected interface {name}. Inspect before reconfiguring.")
    commands, virtual = plan(links, physical)
    if any(item["ifname"] not in KEEP | set(physical) | virtual for item in links):
        raise RuntimeError("A lab interface is linked to management.")
    # Avoid flushing ambiguous source-based routing rules; report custom rules.
    for family in ("-4", "-6"):
        rules = read_json(host, family, "rule", "show")
        custom = [r for r in rules if r.get("priority") not in (0, 32766, 32767)
                  and not (r.get("l3mdev") and any(kind(x) == "vrf" and x["ifname"] in virtual for x in links))]
        if custom:
            raise RuntimeError(f"Custom {family} policy rules found; inspect manually: {custom!r}")
    return commands, virtual, management_snapshot(host)


def address(host, vlan):
    return f"10.{vlan}.0.{HOST_IDS[host]}/24"


def configure(host, mode, vlan):
    if mode == "reset":
        return []
    cmds = []
    for port in HOSTS[host]:
        cmds.append(("link", "set", "dev", port, "mtu", "1500"))
    target = "eth1"
    if mode != "single":
        target = "bond0"
        options = ("802.3ad", "miimon", "100", "lacp_rate", "fast") if mode == "lacp" else (
            "active-backup", "miimon", "100")
        cmds.append(("link", "add", "bond0", "type", "bond", "mode", *options))
        cmds.append(("link", "set", "dev", "bond0", "mtu", "1500"))
        for port in HOSTS[host]:
            cmds.append(("link", "set", "dev", port, "master", "bond0"))
        if mode == "backup":
            cmds.append(("link", "set", "dev", "bond0", "type", "bond", "primary", "eth1"))
        for port in HOSTS[host]:
            cmds.append(("link", "set", "dev", port, "up"))
    cmds.append(("link", "set", "dev", target, "up"))
    cmds.append(("addr", "add", address(host, vlan), "dev", target))
    return cmds


def status(host, stage="CURRENT"):
    print(f"\n=== {host} | {stage} CONFIG ===")
    print("Interfaces / MAC")
    print(docker_ip(host, "-br", "link", "show").rstrip())
    print("Addresses")
    print(docker_ip(host, "-br", "addr", "show").rstrip())
    print("IPv4 routes")
    print(docker_ip(host, "-4", "route", "show").strip() or "(none)")
    links = read_json(host, "-d", "link", "show")
    for x in links:
        if kind(x) == "vlan":
            print("Tagged VLAN:", x["ifname"], x["linkinfo"].get("info_data", {}).get("id", "?"))
    if any(kind(x) == "bond" and x["ifname"] == "bond0" for x in links):
        print(run("docker", "exec", "-u", "0", host, "cat", "/proc/net/bonding/bond0").rstrip())


def verify(host, mode, vlan, snapshot):
    if management_snapshot(host) != snapshot:
        raise RuntimeError("eth0 management state changed")
    links = {x["ifname"]: x for x in read_json(host, "addr", "show")}
    bonded = mode in ("lacp", "backup")
    target = "bond0" if bonded else "eth1"
    if set(links) != KEEP | set(HOSTS[host]) | ({"bond0"} if bonded else set()):
        raise RuntimeError("Unexpected interface inventory")
    for name in links.keys() - KEEP:
        item = links[name]
        up = mode != "reset" and (bonded or name == "eth1")
        if ("UP" in item["flags"]) != up or (up and item["mtu"] != 1500):
            raise RuntimeError(f"Unexpected admin state or MTU on {name}")
        if name in HOSTS[host] and item.get("master") != ("bond0" if bonded else None):
            raise RuntimeError(f"Unexpected master on {name}")
        ips = [f"{a['local']}/{a['prefixlen']}" for a in item.get("addr_info", []) if a["family"] == "inet"]
        if ips != ([address(host, vlan)] if name == target and up else []):
            raise RuntimeError(f"Unexpected IPv4 addresses on {name}: {ips}")
    if bonded:
        info = read_json(host, "-d", "link", "show", "dev", "bond0")[0]["linkinfo"]["info_data"]
        if info["mode"] != ("802.3ad" if mode == "lacp" else "active-backup"):
            raise RuntimeError("Wrong bonding mode")
    print("[OK] Local configuration verified. eth0 unchanged.")
    if mode == "lacp":
        print("Check --mode status after convergence for two ports in the active aggregator and a nonzero partner MAC.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, epilog=(
        "Default: H1 LACP, VLAN 110. Lab04 H3 uses --mode single. LACP requires one logical "
        "partner. Backup requires the same L2 domain. Apply interrupts traffic and removes "
        "old lab VLANs, addresses and routes. No gateway or switch changes."))
    ap.add_argument("--apply", action="store_true", help="Execute the plan. Default is dry-run.")
    ap.add_argument("--mode", choices=("lacp", "backup", "single", "reset", "status"), default="lacp",
                    help="backup prefers eth1. single uses eth1 only. reset leaves data ports down. status is read-only.")
    ap.add_argument("--vlan", choices=(110, 120), type=int, help="Untagged subnet selector only (default 110).")
    ap.add_argument("hosts", nargs="*", metavar="HOST", help="H1 H2 H3 EXT1 (default H1). Only H1/H3 support lacp and backup.")
    opts = ap.parse_args()
    hosts = list(dict.fromkeys(opts.hosts or ["H1"]))
    if any(h not in HOSTS for h in hosts):
        ap.error("valid hosts: H1 H2 H3 EXT1")
    if opts.mode in ("lacp", "backup"):
        unsupported = [h for h in hosts if len(HOSTS[h]) < 2]
        if unsupported:
            ap.error(f"{', '.join(unsupported)} only have eth1 for data. Use --mode single, reset or status.")
    if opts.vlan and opts.mode in ("reset", "status"):
        ap.error("--vlan requires lacp, backup or single")
    vlan = opts.vlan or 110
    errors = (RuntimeError, OSError, ValueError, IndexError, KeyError)
    plans = {}
    for host in hosts:
        try:
            if opts.mode == "status":
                status(host)
                continue
            status(host)
            commands, _, snapshot = preflight(host, HOSTS[host])
            plans[host] = commands + configure(host, opts.mode, vlan), snapshot
        except errors as exc:
            print(f"[BLOCKED] {host}: {exc}", file=sys.stderr)
            return 1
    for host, (commands, snapshot) in plans.items():
        print(f"\n=== {host} | {', '.join(HOSTS[host])} | {opts.mode} ===")
        try:
            for command in commands:
                print("+ " + shlex.join(("docker", "exec", "-u", "0", host, "ip", *command)), flush=True)
                if opts.apply:
                    docker_ip(host, *command)
            if opts.apply:
                verify(host, opts.mode, vlan, snapshot)
                status(host, "AFTER APPLY")
        except errors as exc:
            print(f"[ERROR] {host}: {exc}. Configuration may be partial. Remaining hosts unchanged.", file=sys.stderr)
            return 1
    if plans and not opts.apply:
        print("\nDry-run only. Run again with --apply to execute.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
