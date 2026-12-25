# Arista UCN · v8.2 · 12 nodes / 18 links

**In progress on Lab06?** Open Lab06-Resume-v8.2.html first. Keep your original directory. Export your browser data before changing files. Do not load a baseline if you intend to resume an existing fabric. The migration has a planned outage. Save all running configurations externally first.

## Fresh deployment

Extract to a new directory. Use the supplied YAML and configs together. Check that no existing lab owns the same container names. Run from the extracted root on the Docker host with the two required images available locally.

```bash
chmod +x bond0.sh
sudo containerlab deploy -t MASTER-ucn.clab.yml
sudo containerlab inspect -t MASTER-ucn.clab.yml
./bond0.sh ALL status
```

Use the same running lab for subsequent exercises. Each switch boots from its own lab00.cfg. In each of the six switch consoles, enter privileged EXEC and use the matching checkpoint, for example `configure replace flash:/labs/lab06.cfg` for a fresh Lab06. These are isolated lab configurations. Replacement may change management and local credentials. Keep management eth0 intact on Linux and use the specified data interfaces for probes.

## Changes

- Existing links stay in order. LF3 Et5 connects to H4 eth1. LF4 Et5 connects to H5 eth1. Both ports start shut in all checkpoints.
- Lab01–05 keep the new hosts parked. Lab06 separates tagged 110 on H2 and EXT1 from access 120 on H4 and H5. H3 remains the mobility endpoint. The original Task 03 and 04 captures are labeled historical. Task 06 includes a positive ARP control and a cross-VLAN isolation test. Task 09 uses H4 and H5 for the VNI fault.
- Lab07 preserves the original asymmetric and symmetric IRB paths. H4 and H5 join VLAN 120 for additional bridging and routed checks. Task 03 installs specific remote routes. The helper does not install gateways or routes.
- Guides contains editable offline workbooks. Student supports both learning and exam modes. Exam-Only omits the answers. Topology contains the SVGs. Master contains the template and an example routed fabric. The new storage keys start clean. Restore matching JSON through My data.
- The six-host Bash helper accepts ALL or comma-separated host names. Use ./bond0.sh --help. Only H1 and H3 can bond. Tagged additions preserve compatible existing VLANs. Use --replace only when discarding the previous data configuration. ALL auto is a common-subnet preset and does not implement Lab06 or Lab07. No switch changes or automatic rollback.

## Checks

Verified the YAML, endpoint pairs, SVG port labels, 48 checkpoints, routed uplink addressing and MTU, and the Lab06 task IDs. Tested the seven guides and master in Chromium with mode switching, task focus, printing visibility, reset, fullscreen, detached windows and exports. Checked Bash and embedded shell syntax. Simulated host selection and H4/H5 addressing with mocked Docker and ip calls. No live Docker, Containerlab, cEOS, forwarding or migration tests were performed. The package includes no personal journal or live checkpoint.

[Containerlab cEOS](https://containerlab.dev/manual/kinds/ceos/) · [Linux nodes](https://containerlab.dev/manual/kinds/linux/) · [Destroy behavior](https://containerlab.dev/cmd/destroy/) · [EOS session management](https://www.arista.com/en/um-eos/eos-session-management-commands) · [EOS VXLAN](https://www.arista.com/en/um-eos/eos-vxlan-commands)
