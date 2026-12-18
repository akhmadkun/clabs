# Lab03 — OSPF & IS-IS Underlay (v3.0)

**Target:** ACE Data Center Professional — Engineering; roadmap Lab03.

- Satu deployment menggunakan MASTER-ucn.clab.yml, prefix kosong, ceos:4.35.0F.
- Enam file `configs/NODE/lab03.cfg` adalah prerequisite eBGP sehat, bukan jawaban OSPF/IS-IS.
- 4 phases, 14 tasks termasuk 2 optional tasks. Semua CLI eksplisit per device di HTML.

## Install / reset

1. Ekstrak paket ke direktori sementara. Copy masing-masing file `configs/NODE/lab03.cfg` ke folder `configs/NODE/` yang sudah dibind oleh deployment master. Jangan overwrite lab00.cfg, lab02.cfg atau YAML.
2. Buka `Arista-Lab03-Solution-Guide.html` di browser; ikuti Task 01. Gunakan `docker exec -it NODE Cli` dengan nama switch aktual. Pastikan file terlihat pada `/mnt/flash/labs/lab03.cfg`.
3. Backup running-config sebelum replace. Baseline menggunakan local admin/admin (isolated lab) dan tidak mengarang IP Management0. Jika SSH/eAPI diperlukan, salin stanza management/AAA/username aktual dari config perangkat masing-masing ke file lab03.cfg di host sebelum apply. Akses local CLI tidak memerlukan SSH. Pastikan model multi-agent sudah aktif. Full replace dapat mengubah konfigurasi management switch; Linux eth0 tidak diubah.
4. Pada keenam switch, jalankan `enable` lalu `configure replace flash:/labs/lab03.cfg`. Cek error. Ikuti cleanup Linux di Task 02. Tidak ada redeploy.
5. Ikuti Task 03–14 secara berurutan; optional tasks boleh di-skip. Untuk mengulang gunakan replace awal dan cleanup host lagi.

## Addressing / scope

LF1–LF4 Lo0 10.255.0.1–4/32, ASN 65101–65104; SP1/SP2 Lo0 .101/.102, ASN 65000. SP1 link 10.0.1.0/31, .2/31, .4/31, .6/31; SP2 10.0.2.0/31, .2/31, .4/31, .6/31. Spine even, leaf odd. MTU 1600. MLAG dan host links tidak aktif untuk isolasi underlay; semua kabel dipertahankan. Tidak ada OSPF atau IS-IS pada file awal.

## Deliverables

- `Arista-Lab03-Solution-Guide.html` — standalone offline; master CSS/JS, sticky sidebar, copy CLI, dark/light, progress, notes, print.
- `Arista-Lab03-Topology.svg` — 1920x1080, master geometry/Consolas/16 links.
- `configs/SP1/lab03.cfg`, `configs/SP2/lab03.cfg`, `configs/LF1/lab03.cfg`, `configs/LF2/lab03.cfg`, `configs/LF3/lab03.cfg`, `configs/LF4/lab03.cfg`.
- `README.md`, `VALIDATION.txt`.

Tidak ada YAML atau automation scripts baru. Official references ada di guide. Static validation bukan runtime test; cEOS 4.35.0F belum dieksekusi. Nilai timer, loss dan format output harus dicatat dari lab aktual.
