# Arista UCN · Lab01–03 · Editor v5.1

| Guide | Materi | Phase | Task |
|---|---|---:|---:|
| Lab01 | MLAG, LACP, VARP dan VRRP | 3 | 11 |
| Lab02 | eBGP underlay dan ECMP | 4 | 13 |
| Lab03 | Migrasi eBGP ke OSPF dan IS-IS, lalu kembali ke eBGP | 4 | 14 |

## Mulai dari deployment yang sudah ada

1. Ekstrak ZIP ke direktori sementara. Tiap folder Lab berisi HTML offline, SVG dan README. Buka HTML langsung di browser.
2. Periksa bind mount setiap switch di MASTER-ucn.clab.yml. Salin hanya lab01.cfg, lab02.cfg, dan lab03.cfg dari configs/NODE ke direktori configs/NODE yang sudah terpasang pada switch yang sama. Cadangkan salinan lama bila pernah diedit. Pertahankan lab00.cfg, YAML, dan eth0 management. Tidak perlu redeploy.
3. Mulai lab pilihan dari Task 01. Gunakan CLI lokal. Periksa akses management dan backup sebelum mengganti running-config. Akun admin/admin hanya untuk lab terisolasi. Untuk memulai ulang, ulangi baseline keenam switch dan cleanup Linux di guide terkait.

## Mengedit guide

Exam Mode aktif saat pertama dibuka. Show Solution hanya membuka jawaban task yang dipilih. Learning Mode menampilkan seluruh jawaban. Reset Progress mengembalikan Exam Mode dan menutup solusi tanpa menghapus tema atau catatan.

Editor Mode membuka semua pembahasan. Klik teks untuk mengedit. Add Phase di toolbar menambahkan phase terakhir. Gunakan Add Phase After, Add Task atau Remove Phase di bawah judul phase untuk mengubah bagian tertentu. Remove Phase juga menghapus task di dalamnya. Undo dan Redo berlaku selama sesi edit. Nomor otomatis berlaku pada header dan navigasi. Periksa rujukan nomor dalam paragraf secara manual.

Gunakan Preview untuk meninjau hasil. Save HTML atau Ctrl+S saat editor aktif mengunduh salinan baru. Simpan sebelum menutup halaman. File baru punya progres terpisah tanpa catatan pribadi. Perubahan pada HTML tidak memperbarui CFG atau SVG terpisah. Editor tidak mengubah diagram.

## Validasi

Materi memakai guide v4.0 dan konfigurasi awal Lab01 v3 serta Lab02–03 v3.1. Blok CLI dipertahankan. Sebagian instruksi soal ditulis ulang agar sintaks jawaban tidak muncul di panel Task. Referensi resmi per lab tersedia dalam Learning Mode.

- Pemeriksaan statis mencakup hostname, deskripsi port terhadap 16 link MASTER, geometri diagram, baseline routing dan pencocokan blok CLI dengan guide sebelumnya.
- Chromium lokal menguji Exam Mode, reveal individual, progres, catatan, tema, cetak dengan emulasi print, reset, tambah dan hapus phase, Undo/Redo, tambah task, ekspor dan buka ulang di setiap guide.
- Belum diuji pada runtime cEOS 4.35.0F. Periksa hasil aktual perangkat saat menjalankan lab.
