#!/usr/bin/env python3
"""Reset data-plane Linux hosts on Arista Cert's MASTER-ucn.clab.yml.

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
    "H3": ("eth1", "eth2"),
    "EXT1": ("eth1",),
}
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
    commands, virtual = plan(links, physical)
    # Avoid flushing ambiguous source-based routing rules; report custom rules.
    for family in ("-4", "-6"):
        rules = read_json(host, family, "rule", "show")
        custom = [r for r in rules if r.get("priority") not in (0, 32766, 32767)
                  and not (r.get("l3mdev") and any(kind(x) == "vrf" and x["ifname"] in virtual for x in links))]
        if custom:
            raise RuntimeError(f"Custom {family} policy rules found; inspect manually: {custom!r}")
    return commands, virtual, management_snapshot(host)


def verify(host, physical, virtual, original_mgmt):
    links = {x["ifname"]: x for x in read_json(host, "addr", "show")}
    if virtual & links.keys():
        raise RuntimeError(f"Virtual interfaces remaining: {virtual & links.keys()}")
    for name in physical:
        if name not in links or "UP" in links[name].get("flags", []) or links[name].get("addr_info"):
            raise RuntimeError(f"{name} is missing, still admin-UP, or still addressed.")
        for family in ("-4", "-6"):
            if read_json(host, family, "route", "show", "table", "all", "dev", name):
                raise RuntimeError(f"Routes still exist on {name} ({family}).")
    if management_snapshot(host) != original_mgmt:
        raise RuntimeError("eth0 management snapshot changed; inspect actual state.")
    print(docker_ip(host, "-br", "addr", "show").rstrip())
    print("[OK] Data ports clean and down; eth0 unchanged.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true",
                    help="Actually reset; otherwise just show planned docker exec commands.")
    ap.add_argument("hosts", nargs="*", metavar="HOST", help="Optional subset: H1 H2 H3 EXT1")
    opts = ap.parse_args()
    selected = list(dict.fromkeys(opts.hosts or HOSTS))
    if any(h not in HOSTS for h in selected):
        ap.error("valid hosts: " + ", ".join(HOSTS))
    # Preflight all requested hosts first; no mutations if a host is unsupported.
    plans = {}
    for host in selected:
        try:
            plans[host] = preflight(host, HOSTS[host])
        except (RuntimeError, OSError, ValueError, IndexError) as exc:
            print(f"[BLOCKED] {host}: {exc}", file=sys.stderr)
            return 1
    for host, (commands, virtual, snapshot) in plans.items():
        print(f"\n=== {host} | {', '.join(HOSTS[host])} | virtual: {', '.join(sorted(virtual)) or 'none'} ===", flush=True)
        try:
            for command in commands:
                print("+ " + shlex.join(("docker", "exec", "-u", "0", host, "ip", *command)), flush=True)
                if opts.apply:
                    docker_ip(host, *command)
            if opts.apply:
                verify(host, HOSTS[host], virtual, snapshot)
        except (RuntimeError, OSError, ValueError, IndexError) as exc:
            print(f"[ERROR] {host}: {exc}; reset may be partial. Remaining hosts not changed.", file=sys.stderr)
            return 1
    if not opts.apply:
        print("\nDry-run only. Run again with --apply to perform the reset.")
    else:
        print("\nAll requested hosts reset successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
