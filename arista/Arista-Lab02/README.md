# Arista UCN Lab 02 — L3 Leaf-Spine: eBGP & ECMP

Open `Arista-Lab02-Solution-Guide.html` in your browser. It is fully offline, with embedded topology, copy buttons, theme and progress tracking.

- `ucn.clab.yml`: unchanged original topology, prefix empty, ceos:4.35.0F.
- `startup/`: six management-only configs; all data ports shut.
- `checkpoints/ebgp/`: six **expected**, offline-authored healthy eBGP configs. Actual lab checkpoints are saved by `scripts/save-checkpoint.sh`.
- `hosts/underlay-only.sh`, `scripts/hosts-reset.sh`: data interfaces deliberately disabled; eth0 untouched.
- `scripts/verify.sh`: collect basic control plane evidence and run two sourced pings. Read output; not an automated pass/fail test.
- `Lab02-Topology.svg`: full physical topology.

Stop and archive Lab01 before deploying here (same node names). Start from this folder:

```sh
sudo containerlab deploy -t ucn.clab.yml
sh scripts/hosts-reset.sh
```

Follow the HTML task order. Scripts assume user has Docker access; use sudo sh if necessary. Do not use lab-only passwordless admin configuration in production. No actual cEOS run was possible in the authoring environment; expected outputs are conceptual. Save actual checkpoints after verifying and restoring all faults. Do not overwrite Lab01 files.
