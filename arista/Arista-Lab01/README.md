# Lab 01 — Arista MLAG, LACP dan gateway redundancy

Tujuan akhir: H1 mengirim traffic lewat satu Linux bond ke dua leaf independen. Kamu membuktikan L2 bridging, routing via virtual gateway, dan recovery saat satu leaf berhenti merespons. Simpan output untuk tiga checkpoint di tracker: **Bangun, Verifikasi, Break/fix**.

## 1. Topologi dan addressing

Satu YAML untuk fabric roadmap. Enam cEOS dan empat container Linux terdeploy. SP1, LF4, H3 dan EXT1 dicadangkan. EXT1 memakai netshoot sebagai placeholder untuk lab ini. Semua port data cEOS mulai dalam keadaan shutdown. Nama interface YAML `eth3` pada cEOS menjadi `Ethernet3` di CLI. Linux memakai nama `eth3` langsung.

| Sisi A | Sisi B | Peran aktif Lab 01 |
|---|---|---|
| LF1 Et3, Et4 | LF2 Et3, Et4 | Dua member LACP lokal Po1000, MLAG peer-link |
| H1 eth1 / eth2 | LF1 Et5 / LF2 Et5 | Linux bond0, Po10 dengan MLAG ID 10 |
| LF2 Et2 | SP2 Et2 | Trunk VLAN 110/120 |
| SP2 Et3 | LF3 Et2 | Trunk VLAN 110/120 |
| LF3 Et3 | H2 eth1 | Access VLAN 110 pada uji L2, lalu VLAN 120 pada uji L3 |

SP2 dan LF3 hanya menjadi transit L2 di sini. Jalur H2 sengaja lewat LF2 agar **LF1** bisa dimatikan tanpa ikut memutus H2. Seluruh kabel lain sudah tercantum di YAML untuk fase selanjutnya.

| Segment | LF1 | LF2 | Host / VIP |
|---|---|---|---|
| Peer SVI VLAN 4094 | 10.255.255.1/30 | 10.255.255.2/30 | Hanya di peer-link |
| Users VLAN 110 | 10.110.0.2/24 | 10.110.0.3/24 | VIP .1, H1 .11, H2 .12 saat uji L2 |
| Servers VLAN 120 | 10.120.0.2/24 | 10.120.0.3/24 | VIP .1, H2 .12 saat uji L3 |

## 2. Deploy dari Kubuntu

Masuk ke direktori hasil ekstrak. Pastikan nama SP1, SP2, LF1–LF4, H1–H3 dan EXT1 tersedia karena prefix kosong membuat nama ini global pada Docker host. Bandingkan dengan daftar container yang ada. Dari terminal host:

```bash
docker ps -a --format '{{.Names}}'
docker image inspect ceos:4.35.0F --format '{{.RepoTags}}'
sudo modprobe bonding
sudo containerlab deploy -t ucn.clab.yml
sudo containerlab inspect -t ucn.clab.yml
docker exec -it LF1 Cli
```

Jika image lokal belum ada, impor tar cEOS-lab 4.35.0F yang kamu unduh dari Arista menggunakan `docker import /path/ke/cEOS-lab-4.35.0F.tar.xz ceos:4.35.0F` (sesuaikan nama arsip). Image host adalah `nicolaka/netshoot:v0.13`. Containerlab dapat menariknya saat deploy. Tunggu sampai CLI responsif. Gunakan `sudo docker` jika akun belum punya akses Docker.

Di EOS jalankan `enable`, `show version`, dan `show interfaces status`. Pastikan versi 4.35.0F. Buka terminal terpisah untuk LF2, SP2, LF3 dengan mengganti nama pada perintah docker exec. Setiap blok berlabel nama switch bisa ditempel langsung dari prompt EXEC. `configure terminal` mengubah running-config, `end` kembali ke EXEC, dan `write memory` menyimpan ke startup-config. Jalankan blok Linux/Docker dari terminal Kubuntu.

## 3. Bangun peer-link terlebih dahulu

Po1000 adalah port-channel biasa antara dua leaf. VLAN 4094 menyediakan konektivitas IP untuk MLAG control traffic. Trunk group membatasi VLAN ini ke peer-link. VLAN user tetap perlu lewat peer-link agar frame dari LF1 bisa mencapai trunk H2 di LF2. Nomor domain dan MLAG ID harus cocok pada kedua peer. Alamat peer SVI harus unik.

**LF1**

```text
enable
configure terminal
vlan 110
   name USERS
vlan 120
   name SERVERS
vlan 4094
   name MLAG_PEER
   trunk group MLAG-PEER
no spanning-tree vlan-id 4094
interface Port-Channel1000
   description MLAG peer-link
   switchport mode trunk
   switchport trunk group MLAG-PEER
interface Ethernet3-4
   channel-group 1000 mode active
   no shutdown
interface Vlan4094
   no autostate
   ip address 10.255.255.1/30
mlag configuration
   domain-id RACK-A
   local-interface Vlan4094
   peer-address 10.255.255.2
   peer-link Port-Channel1000
end
```

**LF2**

```text
enable
configure terminal
vlan 110
   name USERS
vlan 120
   name SERVERS
vlan 4094
   name MLAG_PEER
   trunk group MLAG-PEER
no spanning-tree vlan-id 4094
interface Port-Channel1000
   description MLAG peer-link
   switchport mode trunk
   switchport trunk group MLAG-PEER
interface Ethernet3-4
   channel-group 1000 mode active
   no shutdown
interface Vlan4094
   no autostate
   ip address 10.255.255.2/30
mlag configuration
   domain-id RACK-A
   local-interface Vlan4094
   peer-address 10.255.255.1
   peer-link Port-Channel1000
end
```

**Periksa di LF1**, setelah kedua peer selesai:

```text
show port-channel summary
show lldp neighbors
show interfaces trunk
show ip interface brief
ping 10.255.255.2
show mlag
```

Cari dua member Et3/Et4 yang bundled pada Po1000, adjacency LLDP ke LF2, ping peer berhasil, dan field MLAG state **Active**, peer-link **Up**, local interface **Up**. Bila ping peer gagal, periksa Po1000 dan trunk group VLAN 4094 pada kedua sisi. Tahan langkah berikutnya sampai peer sehat.

## 4. Bentuk MLAG downstream dan uji bridging

Po10 adalah port-channel lokal di masing-masing leaf. Perintah **mlag 10** mengaitkan dua port-channel lokal itu sehingga H1 melihat satu LACP partner system ID. Pada EOS tidak ada langkah mengaktifkan feature vPC. Pasang konfigurasi berikut pada empat switch:
**LF1**

```text
enable
configure terminal
interface Port-Channel10
   description H1 bond0
   switchport mode access
   switchport access vlan 110
   spanning-tree portfast
   mlag 10
interface Ethernet5
   channel-group 10 mode active
   no shutdown
end
```

**LF2**

```text
enable
configure terminal
interface Port-Channel10
   description H1 bond0
   switchport mode access
   switchport access vlan 110
   spanning-tree portfast
   mlag 10
interface Ethernet5
   channel-group 10 mode active
   no shutdown
interface Ethernet2
   description LAB01 trunk to SP2
   switchport mode trunk
   switchport trunk allowed vlan 110,120
   no shutdown
end
```

**SP2**

```text
enable
configure terminal
vlan 110
   name USERS
vlan 120
   name SERVERS
interface Ethernet2-3
   switchport mode trunk
   switchport trunk allowed vlan 110,120
   no shutdown
end
```

**LF3**

```text
enable
configure terminal
vlan 110
   name USERS
vlan 120
   name SERVERS
interface Ethernet2
   switchport mode trunk
   switchport trunk allowed vlan 110,120
   no shutdown
interface Ethernet3
   switchport mode access
   switchport access vlan 110
   spanning-tree portfast
   no shutdown
end
```

Di Kubuntu, konfigurasikan host. Kedua script dapat dibaca langsung. H1 membuat bond 802.3ad, memasukkan eth1/eth2, dan memasang alamat IP pada bond. Route spesifik memastikan pengujian memakai data link, sedangkan eth0 tetap untuk management.

```bash
docker exec -i H1 sh -s < hosts/h1.sh
docker exec -i H2 sh -s -- l2 < hosts/h2.sh
docker exec H1 cat /proc/net/bonding/bond0
docker exec H1 ping -I bond0 -c 5 10.110.0.12
```

Pada LF1 lalu LF2:

```text
show mlag
show mlag interfaces
show port-channel summary
show lacp neighbor
show lldp neighbors
show spanning-tree vlan 110
show mac address-table vlan 110
```

**Checkpoint Bangun.** Po10 harus **active-full** setelah negosiasi. Linux menampilkan mode IEEE 802.3ad, dua slave MII up, aggregator ID yang sama, dan dua port pada active aggregator. Simpan kedua output. LLDP memetakan link antarswitch. Untuk H1 gunakan LACP dan port map. Pada LF2 dan SP2 cek port trunk forwarding di STP. Dari H1, ARP untuk H2 menunjukkan MAC host tujuan karena keduanya masih satu subnet.

## 5. Pindah ke routed test dan aktifkan VARP

Pindahkan H2 ke VLAN 120. Dengan begitu suksesnya ping H1–H2 sekarang membuktikan routing lintas subnet. Kedua peer menerima traffic yang ditujukan ke virtual MAC VARP yang sama. IP fisik tiap SVI tetap unik. Terapkan:
**LF1**

```text
enable
configure terminal
ip routing
ip virtual-router mac-address 001c.7300.0099
interface Vlan110
   ip address 10.110.0.2/24
   ip virtual-router address 10.110.0.1
interface Vlan120
   ip address 10.120.0.2/24
   ip virtual-router address 10.120.0.1
end
```

**LF2**

```text
enable
configure terminal
ip routing
ip virtual-router mac-address 001c.7300.0099
interface Vlan110
   ip address 10.110.0.3/24
   ip virtual-router address 10.110.0.1
interface Vlan120
   ip address 10.120.0.3/24
   ip virtual-router address 10.120.0.1
end
```

**LF3**

```text
enable
configure terminal
interface Ethernet3
   switchport access vlan 120
end
```

Di Kubuntu:
```bash
docker exec -i H2 sh -s -- l3 < hosts/h2.sh
docker exec H1 ip route get 10.120.0.12
docker exec H1 ping -I bond0 -c 5 10.120.0.12
docker exec H2 ping -I eth1 -c 5 10.110.0.11
docker exec H1 ip neigh show dev bond0
```

Cek kedua leaf dengan `show ip virtual-router`, `show ip interface brief`, `show ip route connected` dan `show ip arp`. H1 harus melihat 10.110.0.1 pada MAC **00:1c:73:00:00:99**. Pada LF1, traffic menuju H2 bisa melintasi peer-link karena trunk ke SP2 berada di LF2. Satu flow biasanya ter-hash ke satu member LACP. Untuk membuktikan kedua jalur, nonaktifkan Et5 satu leaf bergantian, uji traffic, lalu pulihkan sebelum pindah sisi.

Simpan checkpoint VARP di LF1 dan LF2:
```text
copy running-config flash:lab01-varp.cfg
write memory
```
Jalankan `write memory` juga di SP2 dan LF3. Folder solution berisi konfigurasi referensi pada titik ini, dengan LF3 Et3 pada VLAN 120. YAML default tetap memuat baseline kosong untuk latihan pertama.

## 6. Ganti VARP ke VRRP pada VIP yang sama

Lakukan dua fase agar VIP tidak digunakan dua mekanisme bersamaan. **Pertama, pada LF1 dan LF2**, hapus VIP VARP di kedua SVI:
```text
enable
configure terminal
interface Vlan110
   no ip virtual-router address 10.110.0.1
interface Vlan120
   no ip virtual-router address 10.120.0.1
exit
no ip virtual-router mac-address
end
```
**Kedua**, pasang VRRP berikut. LF1 memakai priority 120 dan LF2 100. Untuk tiap VLAN, periksa siapa yang terpilih pada output aktual.
**LF1**

```text
enable
configure terminal
interface Vlan110
   vrrp 110 priority-level 120
   vrrp 110 ipv4 10.110.0.1
interface Vlan120
   vrrp 120 priority-level 120
   vrrp 120 ipv4 10.120.0.1
end
```

**LF2**

```text
enable
configure terminal
interface Vlan110
   vrrp 110 priority-level 100
   vrrp 110 ipv4 10.110.0.1
interface Vlan120
   vrrp 120 priority-level 100
   vrrp 120 ipv4 10.120.0.1
end
```

```text
show vrrp
show mlag interfaces
```
```bash
docker exec H1 ip neigh flush dev bond0
docker exec H2 ip neigh flush dev eth1
docker exec H1 ping -I bond0 -c 5 10.120.0.12
docker exec H1 ip neigh show dev bond0
```
**Checkpoint Verifikasi.** Rekam peran master/backup pada LF1/LF2 serta MAC gateway untuk group 110 (**00:00:5e:00:01:6e**). Bandingkan dengan VARP. Perubahan peran gateway bisa terjadi sementara MLAG tetap active-full. Sesudah pembandingan, gunakan VRRP untuk fault berikut.

## 7. Dua fault, dua hasil yang berbeda

Di satu terminal jalankan `docker exec H1 ping -D -i 0.5 10.120.0.12`. Biarkan berjalan selama satu kasus, akhiri dengan Ctrl-C untuk merekam loss. Mulai sesi ping baru untuk kasus berikutnya.

**A. Satu member host putus.** Di LF1 jalankan:
```text
enable
configure terminal
interface Ethernet5
   shutdown
end
show mlag interfaces
show vrrp
```
Cek bond H1 dan ping. LF2 mengambil traffic H1, peer adjacency tetap aktif dan Po10 kehilangan satu sisi. Cek sendiri apakah master VRRP berubah. Di LF1 pulihkan:
```text
configure terminal
interface Ethernet5
   no shutdown
end
```
Tunggu Po10 active-full dan aggregator Linux kembali dua port.

**B. Satu peer berhenti memproses paket.** Sebelum uji, pastikan LF1 adalah master VRRP, kedua member sehat dan H2 reachable. Bekukan seluruh proses LF1 dari host:
```bash
docker pause LF1
docker exec LF2 Cli -p 15 -c 'show vrrp'
docker exec LF2 Cli -p 15 -c 'show mlag'
docker exec H1 cat /proc/net/bonding/bond0
```
Ulangi tiga pemeriksaan setelah timer VRRP, MLAG dan LACP berjalan. Targetnya LF2 mengambil peran master, H1 memakai link ke LF2, dan ping ke H2 pulih. Docker pause mempertahankan veth dan carrier. MII bisa tetap up saat LACP sudah mengeluarkan member dari aggregator. Ukur durasi gangguan dari ping, dan catat bila perilaku cEOS berbeda. Pulihkan LF1:
```bash
docker unpause LF1
docker exec LF1 Cli -p 15 -c 'show mlag interfaces'
docker exec LF1 Cli -p 15 -c 'show vrrp'
docker exec H1 cat /proc/net/bonding/bond0
docker exec H1 ping -I bond0 -c 10 10.120.0.12
```
Tunggu adjacency stabil, Po10 active-full, kedua slave di satu aggregator, dan VRRP menyelesaikan pemilihan. Ulangi ping dua arah. Jika recovery tertunda, periksa `show mlag detail` untuk reload-delay serta `show lacp neighbor` untuk negosiasi.

## 8. Simpan bukti dan pulihkan baseline sehat

| Checkpoint tracker | Bukti yang disimpan |
|---|---|
| Bangun | LLDP + STP, Po1000 dengan dua member, Po10 active-full, dua slave dalam satu aggregator, ping L2. |
| Verifikasi | Route host, ping routed dua arah, gateway MAC VARP dan VRRP, peran per peer. |
| Break/fix | Untuk fault A dan B, catat waktu mulai/pulih, loss aktual, status MLAG/LACP/VRRP saat gangguan, dan hasil retest. |

Untuk kembali ke checkpoint VARP, hapus VRRP dulu di **kedua leaf** (`interface Vlan110` lalu `no vrrp 110`, dan `interface Vlan120` lalu `no vrrp 120`). Setelah itu jalankan `configure replace flash:lab01-varp.cfg` dari privileged EXEC pada masing-masing leaf, lalu `write memory`. Flush neighbor H1/H2 seperti langkah 6, ulangi ping routed, dan pastikan virtual MAC VARP kembali. Simpan hasil sebelum menandai ketiga checkpoint Lulus.

### Jika hasil berbeda

| Gejala | Pemeriksaan pertama |
|---|---|
| Peer SVI up tetapi MLAG inactive | Ping alamat peer. Periksa domain-id, peer-address, Po1000, VLAN 4094 dan trunk group di kedua sisi. no autostate bisa membuat SVI tampak up walau jalur L2 belum siap. |
| Peer active tetapi Po10 belum active-full | Cocokkan MLAG ID, VLAN access dan LACP mode active pada Et5. Cek partner MAC dan aggregator ID di H1. |
| H2 reachable saat L2 tetapi gagal setelah migrasi | Cek LF3 Et3 di VLAN 120, IP H2, specific return route, trunk VLAN 120 dan status SVI pada kedua gateway. |
| Bond gagal dibuat dengan operation not supported | Di Kubuntu cek `sudo modprobe bonding`. Pastikan kernel host menyediakan driver bonding dan container Linux memiliki NET_ADMIN. |
| Config lama muncul saat deploy ulang | Containerlab dapat memakai startup-config tersimpan dalam direktori lab. Untuk memulai lagi dari awal, arsipkan hasil yang mau disimpan, lalu gunakan perintah reset di bawah. |

Untuk berhenti sambil mempertahankan file konfigurasi hasil `write memory`:
```bash
sudo containerlab destroy -t ucn.clab.yml
```
Saat deploy kembali, jalankan kembali script H1 dan H2 sesuai fase karena state jaringan Linux bersifat runtime. Untuk **menghapus state lab ini** dan mulai dari baseline, setelah mencadangkan checkpoint yang dibutuhkan:
```bash
sudo containerlab destroy -t ucn.clab.yml --cleanup
sudo containerlab deploy -t ucn.clab.yml
```

### Referensi

- [Arista EOS — Multi-Chassis Link Aggregation](https://www.arista.com/en/um-eos/eos-multi-chassis-link-aggregation)
- [Arista EOS — VRRP and VARP](https://www.arista.com/en/um-eos/eos-vrrp-and-varp)
- [Containerlab — Arista cEOS](https://containerlab.dev/manual/kinds/ceos/)
