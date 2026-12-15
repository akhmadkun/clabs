# JNCIE-SP LAB01 — System Features & RE Protection (Environment A)

**Start with tasks.html**; keep solution-guide.html closed for blind practice. Both are standalone English HTML, using the approved Arista Lab03 v2.1 CSS/JS and embedded master topology. Week 02 / three compact drills / 7 h allocated. No redeployment, PyEZ, or NETCONF.

## Install into your running lab

From your existing `compact.clab.yml` directory, extract the ZIP elsewhere and merge only the new files:

```sh
unzip JNCIE-SP-LAB01-v1.0.zip -d /tmp/jncie-lab01
cp -a /tmp/jncie-lab01/JNCIE-SP-LAB01-v1.0/configs_compact/. ./configs_compact/
docker exec r1 ls -l /labconfigs/lab01-start.set
```

Do NOT deploy the reference YAML or remove the current containerlab. The `lab01-start.set` files are device-specific LAB00 smoke baseline fragments, not complete wrapper configurations. If smoke is known-good and unchanged, save it directly. Otherwise restore the verified `/var/tmp/lab00-base.cfg` and use `load set http://10.0.0.2:81/lab01-start.set routing-instance mgmt_junos` on each device. Review, commit check, commit confirmed, verify independent login, confirm. Full checkpoints are saved locally as instructed; do not override from a partial set file. No assumptions about root password/fxp0.

Linux service files are used only for service exercises on existing H1. Install optional service daemons manually; repository access is required. No custom scripts for infrastructure. The three native SLAX files are deliberately exam-topic examples, not scripts for deployment. All secrets are lab-only. Do not reuse outside this isolated lab.

## Scope

- A-W02-01 AAA and services; A-W02-02 RE protection; A-W02-03 interfaces and scripts.
- Original SSB Chapter 1 tasks 1–5 are mapped inside both guides. Environment B is not implemented here; original SSB F1/management server, SNMP traps/3DES, original two AE and dual-VLAN VRRP, DNS/FTP/boot-server and legacy authentication remain separate. Do not mark SSB Task Tracker complete solely from compact practice.
- VRRP uses a temporary H1 Linux bridge; no cabling changes. Restore it and router checkpoints before moving to the next lab.
- Static validation only. Live commit, service installation, operational features and scripts are not executed on vJunos by the author. Record failures/limitations and retest.
