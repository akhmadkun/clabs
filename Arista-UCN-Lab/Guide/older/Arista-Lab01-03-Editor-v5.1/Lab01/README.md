# Lab01 · MLAG, LACP & Gateway Redundancy

Buka Arista-Lab01-Solution-Guide-v5.1.html di browser lokal. Guide memuat 11 task. Diagram terpisah ada di Arista-Lab01-Topology-v5.1.svg.

Gunakan enam file lab01.cfg dari folder configs di root paket. Pertahankan deployment MASTER, lab00.cfg dan eth0 Linux. Backup running-config serta sesuaikan akses management dan AAA sebelum melakukan replace. Akun admin/admin hanya untuk lab terisolasi.

Jalankan pada SP1, SP2, LF1, LF2, LF3, LF4 dari privileged EXEC setelah pengecekan awal pada Task 01.

```eos
configure replace flash:/labs/lab01.cfg
```

Ikuti urutan task untuk membersihkan data-plane Linux dan memverifikasi baseline. Konfigurasi fitur utama dikerjakan selama lab. Konfigurasi dan CLI berasal dari paket awal serta guide v4.0. Pemeriksaan statis tidak menggantikan pengujian runtime cEOS.
