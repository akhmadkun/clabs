# JNCIE-SP LAB01 v1.1 — System Features & RE Protection

Independent startup configuration. No prior lab configuration or checkpoint is required. Same physical compact topology; no redeployment. Use `tasks.html` for blind practice and `solution-guide.html` for answers. The nine tasks, service snippets, SLAX examples and Arista-style design are retained from v1.0.

## Install
From the existing compact lab directory (ZIP accessible there):

```sh
unzip JNCIE-SP-LAB01-v1.1.zip -d /tmp/jncie-lab01
cp -a /tmp/jncie-lab01/JNCIE-SP-LAB01-v1.1/configs_compact/. ./configs_compact/
```

On each of R1–R6 (same command on every router):

```junos
configure
load override http://10.0.0.2:81/lab01-start.cfg routing-instance mgmt_junos
show | compare
commit check
commit confirmed 5
```

Full override replaces the running configuration, including authentication. Lab-only credentials: root / `Lab01Root!`, admin / `admin@123`. Open a second SSH session and verify access with these credentials, then `commit` to confirm. If access fails, allow rollback. Standard NAT wrapper assumed: fxp0 10.0.0.15/24, management-instance, management gateway 10.0.0.2. Inspect current configuration if management differs; do not blindly confirm. Save previous configuration if needed. No Python, PyEZ or NETCONF client needed. NETCONF SSH is enabled only to maintain conventional wrapper management services.

The supplied startup files include the complete management and protocol configuration (dual-stack addresses, IS-IS, iBGP RR and LDP). No requirement to perform LAB00 first. H1/H2 must retain their original YAML addresses and static routes. Reset LAB01 by repeating the same load override. Do not use the old v1.0 .set files for this procedure.

## Scope and validation
Existing LAB01 tasks and SSB mappings unchanged. Native SLAX and optional Linux services are exam exercises, not deployment dependencies. Static configuration and file consistency reviewed; no live Junos commit or forwarding test was performed. Management assumptions are based on standard Containerlab vJunos-router NAT mode, not an inspection of your running device. Reference: https://containerlab.dev/manual/kinds/vr-vjunosrouter/ .
