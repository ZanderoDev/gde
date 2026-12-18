<p align="center">
  <img src="assets/banner.svg" alt="GDE Banner" width="100%">
</p>

<p align="center">
  <a href="LICENSE"><img alt="AGPL-3.0-only" src="https://img.shields.io/badge/license-AGPL--3.0--only-0e7490?style=flat-square"></a>
  <img alt="Linux and macOS" src="https://img.shields.io/badge/platform-Linux%20%7C%20macOS-334155?style=flat-square">
  <img alt="Python 3" src="https://img.shields.io/badge/Python-3-2563eb?style=flat-square">
  <img alt="MCP stdio" src="https://img.shields.io/badge/MCP-stdio-047857?style=flat-square">
</p>

<p align="center"><strong>Bahasa Indonesia</strong> &nbsp; / &nbsp; <a href="README.en.md">English</a></p>

<p align="center"><a href="#instalasi-lokal">Instalasi</a> &nbsp; · &nbsp; <a href="#uji-pemulihan-tanpa-google">Uji restore</a> &nbsp; · &nbsp; <a href="#kunci-dan-migrasi">Kunci</a> &nbsp; · &nbsp; <a href="#google-drive-opsional">Drive</a> &nbsp; · &nbsp; <a href="#mcp-untuk-agen-opsional">MCP</a> &nbsp; · &nbsp; <a href="#update-dan-diagnosis">Update</a></p>

# Enkripsi di perangkatmu. Simpan lokal atau di Drive.

GDE membuat kunci baru untuk setiap backup dan menyimpannya di vault lokal. Saat kamu memilih Google Drive, GDE mengunggah arsip terenkripsi dengan label acak. Nama asli tetap di perangkatmu.

| Tujuan | Perintah | Hasil |
|---|---|---|
| **Lokal** | `gde --local demo.txt` | `./demo.txt.enc` |
| **Google Drive** | `gde demo.txt` | `gde_<label>.enc` |

> [!IMPORTANT]
> **Sebelum menghapus sumber**, uji pemulihan dan simpan salinan kunci terpisah. Tanpa kunci yang sesuai, file `.enc` saja tidak cukup untuk memulihkan data.

## Instalasi lokal

Siapkan Git, Python 3 dengan `venv` dan pip (contoh diuji dengan Python 3.12). Node.js dan akun Google hanya diperlukan untuk Drive. Jalankan sebagai pengguna biasa.

```bash
git clone https://github.com/ZanderoDev/gde.git
cd gde
bash install.sh --lang=id
export PATH="$HOME/.local/bin:$PATH"
gde --version
```

Installer menjalankan tes sebelum mengganti perintah `gde` dan `egd` di `~/.local/bin`. Python dan dependensi GDE berada di `~/.local/share/gde/venv`. Tambahkan baris `export PATH` ke `~/.bashrc` atau `~/.zshrc` jika terminal baru belum mengenali `gde`.

## Uji pemulihan tanpa Google

```bash
(
  set -e
  cd "$(mktemp -d)"
  printf 'GDE test\n' > demo.txt
  gde --local demo.txt
  mkdir restore
  cd restore
  gde decrypt ../demo.txt.enc
  cmp ../demo.txt demo.txt && echo OK
)
```

![Contoh hasil enkripsi lokal](assets/terminal-id.svg)

`OK` berarti isi identik. Tes ini menambah satu entri vault. Hasil enkripsi dan pemulihan CLI masuk ke **direktori kerja saat ini**. Jalankan dari luar folder sumber agar backup berikutnya tidak menyertakan backup sebelumnya.

## Kunci dan migrasi

- `~/.config/gde/vault.db` menyimpan kunci, nama, lokasi sumber, ukuran dan ID Drive dalam SQLite tanpa enkripsi tambahan. Lindungi akun dan disk lokal.
- `gde export-keys` membuat `~/.config/gde/vault-backup-*.json` (0600). **JSON berisi kunci terbuka.** Pindahkan ke media terenkripsi terpisah setelah setiap backup baru. Jangan masukkan ke Git atau folder sinkronisasi.
- Di mesin baru, jalankan `gde import-keys /path/keys.json` dari sumber tepercaya. Label yang sudah ada dilewati. Gunakan `gde decrypt /path/data.enc` atau login kembali ke Drive dan gunakan `gde download LABEL`.
- Menimpa `.enc` mempertahankan kunci lama di vault. Simpan salinan file lama jika kamu masih memerlukan isinya.

## Google Drive (opsional)

1. Pasang Node.js LTS (runner mendokumentasikan 18+) dan cek `node -v` serta `npx -v`. Ikuti [panduan runner](https://github.com/piotr-agier/google-drive-mcp/blob/master/docs/setup.md) untuk konfigurasi OAuth dan scope.
2. Di [Google Cloud](https://console.cloud.google.com/), buat proyek dan aktifkan API Drive, Docs, Sheets, Slides dan Calendar sesuai panduan runner. Konfigurasikan layar persetujuan dan tambahkan akun uji jika diperlukan.
3. Buat OAuth client **Desktop app**. Unduh JSON, ganti path contoh di bawah dan selesaikan login di browser.

```bash
mkdir -p "$HOME/.config/google-drive-mcp"
install -m 600 /path/client.json "$HOME/.config/google-drive-mcp/gcp-oauth.keys.json"
npx -y @piotr-agier/google-drive-mcp@2.15.0 auth
```

Uji dengan data contoh. Setelah upload, pilih ID lokal atau label dari `gde list` dan pulihkan di folder kosong.

```bash
printf 'Drive test\n' > drive-test.txt
gde drive-test.txt
gde list
```

`gde download 1` memakai ID vault 1 sebagai contoh. Tanpa ID Drive, CLI mencari salinan lokal berdasarkan nama atau label. Untuk lokasi lain gunakan `gde decrypt` dengan path lengkap.

## Operasi harian

| Perintah | Perilaku |
|---|---|
| `gde --local ~/Documents --time 12h` | Langsung mulai, lalu ulangi selama proses hidup. Ctrl+C untuk berhenti. |
| `gde ~/Documents -t 7d` | Backup berkala ke Drive. Satuan interval tersedia `s m h d y`. |
| `gde set-lang en` | Simpan `en` atau `id` di config.json. `gde --lang id --help` hanya sekali. |
| `--force`, `-f` | Lewati konfirmasi penimpaan. Pulihkan ke folder kosong terlebih dahulu. |

Setiap siklus lokal membuat `nama.YYYYMMDD_HHMMSS.acak.enc`. Tautan `nama.enc` menunjuk ke hasil terakhir yang dianggap sukses. Jika nama itu sudah dipakai file biasa atau tautan dengan pola lain, GDE memperingatkan dan membiarkannya. Bersihkan versi lama secara manual.

## Arsitektur dan batasan

```mermaid
flowchart TD
    A["File atau folder"] --> B["Enkripsi lokal"]
    B -->|"Kunci dan metadata"| V[("vault.db")]
    B -->|"Arsip terenkripsi"| C["GDE1 · .enc"]
    C -->|"--local"| D["Disk lokal"]
    C -->|"MCP"| G["Google Drive"]
```

File tunggal diproses langsung. Folder menjadi ZIP sementara yang menyimpan symlink, direktori kosong dan mode Unix. Installer memasang PyCryptodomex untuk memproses data per blok 1 MiB. Pemulihan memerlukan ruang disk untuk salinan sementara yang belum terenkripsi. GDE memeriksa tag sebelum menulis hasil ke tujuan. Instalasi lama dengan `cryptography` saja masih membaca seluruh data ke RAM.

Setiap hasil memakai ChaCha20-Poly1305 dengan kunci acak 32 byte dan label sebagai AAD. Format berikut memakai ukuran dalam byte. Pembaca juga menerima `EGD1`.

`GDE1 (4) | N (1) | label (N) | nonce (12) | ciphertext | tag (16)`

Label baru berupa `gde_` + 16 digit hex (20 byte). Drive menerima `<label>.enc` melalui `uploadFile` dan mengembalikannya lewat `downloadFile`. Ukuran, waktu dan label tetap terlihat. GDE menjalankan runner npm versi 2.15.0 dengan hak akses pengguna lokal.

## MCP untuk agen (opsional)

Server stdio ini terpisah dari runner Drive. Ganti path absolut sesuai hasil `command -v gde`.

```json
{
  "mcpServers": {
    "gde": {
      "command": "/home/user/.local/bin/gde",
      "args": ["mcp", "--readonly"]
    }
  }
}
```

Mode `--readonly` hanya menyediakan `gde_list` dan `gde_status`. Keduanya dapat menampilkan metadata. Mode biasa juga menyediakan `gde_encrypt`, `gde_decrypt`, `gde_download` dan `gde_import_keys`. Ekspor `gde_export_keys` hanya tersedia di mode biasa jika `GDE_MCP_ALLOW_EXPORT=1`. Batasi path dengan `GDE_ALLOWED_ROOTS` (pemisah `:`) dan gunakan klien tepercaya.

## Update dan diagnosis

Cadangkan kunci dan hentikan jadwal serta server MCP. Jalankan dari repo lalu mulai ulang proses setelah tes lulus.

```bash
git pull --ff-only
bash install.sh
gde test
```

### Jika backup bermasalah

- **Exit 2** · Backup sekali jalan melewati item. Periksa peringatan. `--allow-partial` mengubah status menjadi 0 tanpa memulihkan item yang dilewati.
- **Upload gagal** · CLI mencoba menyimpan `.enc` lokal dan keluar dengan kode 1. Cek file dan Drive sebelum mengulang. Keberadaan `tokens.json` hanya menunjukkan ada file token. `gde test` tidak memverifikasi OAuth.
- **Kunci tidak ditemukan** · Periksa akun pengguna dan impor ekspor terbaru. Dekripsi lokal juga bisa meminta kunci hex 64 karakter secara interaktif.

Copyright © 2026 Zandero · [AGPL-3.0-only](LICENSE)
