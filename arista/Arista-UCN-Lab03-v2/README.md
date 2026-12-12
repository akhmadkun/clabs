# Arista UCN — Lab 03 v2.0 (native CLI)

Open `Arista-Lab03-Solution-Guide.html`. No generator or apply script is required.

## Deploy once
If an older UCN lab is running, back up all six running-configs and Linux state first. Stop the old containers using their original YAML before deploying this YAML. Do not delete old lab directories before backup. A bind mount cannot be added to an already-running container without recreating it.

```sh
sudo containerlab deploy -t ucn.clab.yml
docker exec -it LF1 Cli
```

On each of SP1, SP2, LF1–LF4:

```text
enable
dir flash:/labs/
configure replace flash:/labs/lab03.cfg
```

`lab00.cfg` is the bootstrap; `lab03.cfg` is the initial healthy eBGP underlay. These configs use the prior Lab 03 sample address scheme (actual Lab 02 files unavailable), with all non-fabric data links shutdown. Local Docker Cli is the intended access method; management address is not hardcoded. Admin/admin is lab-only. Keep management network isolated. Do not assume management SSH works after replace. If using your actual Lab02 configs, adjust guide ASN/IP/NET references to match. Save a known-good checkpoint with `copy running-config flash:lab03-ebgp-good.cfg`.

## Add other labs
Copy full, device-specific configs into each `configs/<node>/` directory, e.g. `configs/LF1/lab02.cfg`. Files appear in `flash:/labs/` without another deployment once the bind mounts exist. Do not put credentials from production into this lab. Master config directory is read-only inside EOS; use regular writable flash for your results. Keep the existing YAML path and directories in place.

## Study
Follow guide Tasks 01–11. All BGP removal, OSPF and IS-IS configuration, failure and cleanup are explicit native CLI. Configuration replace is only used to load/reset the lab, not as a substitute for learning. Hosts are intentionally inactive; manual data interface cleanup is included. No scripts included.

## Validation
Static checks only. cEOS 4.35.0F runtime not available. The `/mnt/flash/labs` nested mount follows cEOS flash path conventions but must be tested locally. Use `dir flash:/labs/` before load. If unavailable, inspect Docker binds. If changing existing deployment, backup and recreate once. The final eBGP baseline is intended for Lab04; match the actual Lab02 addressing if different.
