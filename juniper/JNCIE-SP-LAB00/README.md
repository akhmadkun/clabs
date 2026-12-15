# JNCIE-SP LAB00 — Platform qualification and Compact Expert Lab

Roadmap v1.1 • Week 01 • Environment A 7 h / Environment B 4 h • JNCIP-SP to JNCIE-SP.

## Start here

Open `tasks.html` in a browser; `solution-guide.html` is the offline solution (keep its blind section closed until after the attempt). `topology.svg` and `addressing.md` describe the fixed Compact topology. The three A drills match roadmap rows 5–7 (`A-W01-01`, `A-W01-02`, `A-W01-03`). `B-W01` is the full-scale resource benchmark, not the original SSB lab.

### Requirements and preflight

- Existing image `vrnetlab/juniper_vjunos-router:25.4R1.12`, bare-metal AMD-V/KVM and working Containerlab/Docker. Linux helper image `nicolaka/netshoot:v0.13` is a proposed additional dependency; pull if absent. Python venv/PyEZ is only needed to generate full checkpoints; manual fallback below.
- `prefix: ""` gives literal node names. Run only one training topology at a time. Check name and subnet conflicts before deploying. Proposed Docker subnets: A `172.29.90.0/24`, B `172.29.91.0/24`. If changed, also change the compiler's `host` mapping, examples and management addresses in the YAML.
- Do not deploy on a production-connected environment. The wrapper HTTP listener serves lab configurations (including authentication hashes) on port 81. Restrict it to the isolated lab, do not publish port 81 or share generated checkpoint files. Default image credentials are lab-only; use your actual lab credentials.

```bash
bash scripts/preflight.sh
docker pull nicolaka/netshoot:v0.13
```

### Stage the deployment

Follow `solution-guide.html` for 2 → 4 → 6 router resource tests. Destroy only the stage just deployed before the next stage. Optional `--max-workers 2` limits parallel boot work; omit if unsupported by your version. On the full A profile:

```bash
sudo containerlab deploy -t compact.clab.yml --max-workers 2
sudo containerlab inspect -t compact.clab.yml
bash scripts/benchmark.sh jncie-compact
ssh admin@172.29.90.11
```

Image startup can take several minutes. Wait until the guest CLI and NETCONF work, not merely the Docker container is running. R1–R6 have Docker management IPs .11–.16; h1/h2/S1 are .101/.102/.110. The guest may use a different internal management IP. `10.0.0.2:81` is the per-router launcher address already used in your workflow; verify it via the test load. No hardcoded guest management settings in the supplied seed configuration.

### Generate full checkpoints once

This package deliberately supplies *merge-only* `.set` seeds rather than fabricated full Junos configurations that might wipe out `fxp0`, `mgmt_junos`, authentication, or wrapper SSH. The compiler snapshots the actual committed configuration of each fresh VM and creates complete hierarchical `.cfg` checkpoints by using the candidate database and `commit check`. It never commits. It rejects a dirty candidate and restores rollback 0 before unlocking. Run against the lab only. Do not concurrently edit a router while compiling. The default saved baseline is reused on subsequent runs; do not delete/recreate it from a modified lab.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install junos-eznc
python scripts/prepare-checkpoints.py --with-broken
```

Enter your actual NETCONF credentials when prompted. Use `--nodes r1 r2` to limit generation. Use `--profiles smoke broken` or `--profiles ospf` to isolate a failing qualification profile. Each full checkpoint appears in `configs_compact/<node>/` (bind-mounted into `/labconfigs`). The broken profile contains intentional defects; do not read it or `solution/fault-seeds/` during the blind attempt.

```junos
configure
load override http://10.0.0.2:81/lab00-smoke.cfg routing-instance mgmt_junos
show | compare
commit check
commit confirmed 5
```

Open a second SSH session and verify management access, then issue `commit` in the configuration session to confirm. Use the same per-router URL on R1–R6; the bind directory is unique per node. To change the scenario use `lab00-ospf.cfg`, `lab00-broken.cfg`, or `lab00-base.cfg`. Once all six are deployed, changing scenarios does not require redeployment. Restore all six routers to a consistent profile before testing protocols.

### Manual fallback (no PyEZ)

If the compiler or NETCONF is unavailable, create complete checkpoints with Junos itself. On a fresh node enter `configure exclusive`; first verify `show | compare` is empty (do not discard someone else's candidate). `save /var/tmp/lab00-base.cfg` saves the clean full candidate. Paste the contents of the corresponding `seeds/<node>/smoke.set` into `load set terminal` and finish with Ctrl-D, then `commit check`, then `save /var/tmp/lab00-smoke.cfg`. `rollback 0` restores the clean committed config. Repeat using `ospf.set` for the OSPF profile. For the blind profile, ask a lab partner to merge the smoke seed and matching `solution/fault-seeds/<node>.set` into the clean candidate and save `lab00-broken.cfg` without revealing its contents. `rollback 0` and exit configuration mode without commit. Transfer each saved file from the router to the corresponding host bind directory using SCP (if enabled; for R1 example `scp -O admin@172.29.90.11:/var/tmp/lab00-smoke.cfg configs_compact/r1/`). Otherwise use a secure local export method available in your wrapper. Protect generated files; no real credentials in shared lab artifacts. If `commit check` rejects a seed, retain the error as capability evidence; do not mark the feature passed.

### Environment B

`ssb-core-benchmark.clab.yml` boots 8 core routers, RR, one Linux bridge and two external placeholders plus S1. It is a benchmark only. SSB original page 117 shows dedicated ge-0/0/1 and ge-0/0/2 aggregated links R1–R2 and R5–R6; other core logical links are VLAN units on ge-0/0/4. The benchmark uses a shared tagged-capable Linux bridge and corresponding physical ports, not a completed SSB logical network. RR link and peer placeholders are provisional. S1 is only a management Linux container; RADIUS, NTP, DNS, SNMP, FTP, telemetry and CE services are **not yet configured**. Final SSB wiring, addressing, and task checkpoints are LAB01+ work. Do not mark B forwarding qualified solely from benchmark results.

### Results and next milestone

- `evidence/lab00-results.csv`: drill outcomes, elapsed time and evidence.
- `evidence/capability-results.csv`: CP and DP status separately. `Pass`, `Fail`, `Partial`, `Untested`, `N/A` (explain N/A). Advanced features not exercised remain Untested; detailed tests are assigned to LAB01–09/11.
- `rubric.yml`: 100-point internal assessment, not Juniper passing score. Management recovery, basic routing and host forwarding are critical gates.
- `scripts/benchmark.sh`: non-invasive CPU, memory, swap and Docker stats snapshot. Run at each stage and during representative commits. Record boot and commit timing manually; a sample is not a capacity guarantee.

Share command output and CSV results, especially any commit-check failures, actual label-capture evidence, CPU/RAM measurements and recovery behavior. Transfer verified statuses to the master workbook, then proceed to LAB01.

### Source / scope

- `JNCIE-SP-Master-Roadmap-v1.1.xlsx`: Lab Curriculum row 5; 26 Week Plan row 5; Compact Lab Tasks rows 5–7; Capability Matrix rows 5–21; Lab Architecture rows 7–29.
- `SSB-02-Topology-Diagrams.pdf`, original printed page 117: B benchmark physical ingredients. A is an original design with its own addressing, not SSB topology.
- Containerlab vJunos-router: https://containerlab.dev/manual/kinds/vr-vjunosrouter/ (interface mapping, management and startup).
- Containerlab node filter: https://containerlab.dev/manual/node-filtering/
- Junos PyEZ retrieval and commit-check: https://www.juniper.net/documentation/us/en/software/junos-pyez/junos-pyez-developer/topics/topic-map/junos-pyez-program-configuration-retrieving.html and https://www.juniper.net/documentation/us/en/software/junos-pyez/junos-pyez-developer/topics/task/junos-pyez-program-configuration-committing.html

**Validation boundary:** YAML and generated seed/link/address consistency checked offline. No Docker, KVM or Junos image runtime is available in this authoring environment. Actual boot, CLI acceptance, NETCONF, HTTP access, convergence and traffic tests must be performed on your workstation; no feature claimed as qualified in advance.
