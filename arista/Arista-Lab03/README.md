# Arista UCN — Lab 03: L3LS OSPF & IS-IS

Open `Arista-Lab03-Solution-Guide.html` in a browser. It works offline; references require internet. The HTML contains the complete procedure, task checklist, verification and recovery.

## Preferred: continue the actual Lab 02

Do not deploy this YAML if Lab 02 is running. From this directory, using an account with Docker access:

```bash
bash scripts/capture.sh checkpoints/source-ebgp
python3 scripts/prepare.py checkpoints/source-ebgp checkpoints/actual
export CP=checkpoints/actual
bash scripts/evidence.sh "$CP" ebgp baseline
```

Review the saved config and verify all 8 unique BGP sessions, two paths from LF3 to LF4, and bidirectional loopback ping. The generator requires Ethernet1–4 on both spines, Ethernet1–2 on each leaf, active routed /31 links, one unique Loopback0 /32 on each node and one BGP process. It preserves the input eBGP config verbatim, generates full OSPF and IS-IS replacements, and retains unrelated configuration. If it rejects your checkpoint, stop and inspect; do not use sample addressing to replace an actual deployment. Captured configs may contain lab credentials; keep them local.

If your original checkpoint is stored offline, use a directory with `SP1.cfg`, `SP2.cfg`, `LF1.cfg`–`LF4.cfg` as input to `prepare.py`; copy those actual files into `startup/` in a separate deployment directory if a fresh deployment of the actual baseline is needed. Do not use the example configs in that case. Preserve any host config belonging to the actual baseline.

## Alternative: fresh standalone sample

Only if the original Lab 02 checkpoint is unavailable and no existing lab uses these node names:

```bash
sudo containerlab deploy -t ucn.clab.yml
bash hosts/underlay-only.sh
export CP=checkpoints/example
bash scripts/evidence.sh "$CP" ebgp baseline
```

The sample uses 10.0.1.0/31–10.0.2.6/31 and 10.255.0.1–6/32, which are NOT confirmed as Lab 02 addressing. Linux data links are intentionally down; management eth0 is unchanged. Verify every result before proceeding. If Containerlab reuses old startup files, inspect its lab directory rather than deleting a previous lab blindly.

## Phases

Follow the HTML guide. Use the same `$CP` in every terminal. `apply.sh` performs full replacement of all six nodes and does NOT save to startup until you explicitly run `write memory`. Protocol changes are disruptive. Run the OSPF and IS-IS faults separately, and restore LF3 Ethernet1 after each. At any point, emergency rollback:

```bash
bash scripts/apply.sh "$CP" ebgp
bash scripts/evidence.sh "$CP" ebgp emergency
```

Only save after verification. The captured actual checkpoint, not the fallback, is the baseline for Lab 04.

## Validation status

Static validation only: unchanged YAML and topology geometry, checkpoint generator exercised on sample and modified addressing fixture, shell syntax and HTML structure checked. No cEOS runtime available; actual EOS behavior, convergence, and commands must be verified by the lab participant. Source references in guide use official Arista documentation (online manual version may differ from 4.35.0F). No `show port-channel summary` command is used for verification.
