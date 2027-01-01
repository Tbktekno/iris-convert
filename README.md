# Iris untuk Linux Mint Cinnamon

Prototipe untuk Nemo GTK 3 pada sesi X11. Rust menghitung pilihan, menentukan format, menjalankan konversi lokal dan menyimpan hasil. Iris.py menghubungkan Nemo dengan Rust dan menggambar menu Cairo. Wayland dan pengelola berkas lain belum diuji.

![Menu DOCX](menu.png)

Menu kaca transparan beradius 94 piksel. Irisan aktif membesar hingga 106 piksel. Animasi mengikuti pengaturan GTK. Lepaskan tombol di celah transparan sekitar 5–6 piksel antaririsan untuk membatalkan pilihan.

## Posisi X dan transparansi Liquid Glass

![Pengaturan Iris](settings.png)

Atur **Posisi X dari titik klik** antara 0 dan 96 px lalu tekan **Simpan**. Nilai awal 48 px. Naikkan ke 64–96 px untuk ikon besar. Ikon biru pada pratinjau menandai file. Jika sisi kanan monitor terlalu sempit, menu membuka ke kiri dan Anda juga bisa memulai gestur ke kiri.

Buka **Pengaturan Iris** dari menu aplikasi. Geser dari 0% (pekat) sampai 80% (paling transparan). Tekan **Simpan** untuk menerapkan pilihan saat menu berikutnya muncul. **Atur ulang** mengembalikan pratinjau ke 11% dan 48 px. Tutup tanpa menyimpan untuk membatalkan perubahan.

## Installer Linux Mint Cinnamon 21 atau 22 (amd64, X11)

Unduh [paket .deb](https://github.com/Tbktekno/iris-convert/releases/tag/v0.5.0) lalu buka terminal di folder unduhan. Jika pernah memasang dari kode sumber, jalankan `bash install.sh uninstall` dari folder proyek lebih dulu agar ekstensi tidak ganda.

```sh
sudo apt install ./iris-convert_0.5.0_amd64.deb
```

Setelah semua operasi berkas selesai, jalankan `nemo -q` lalu buka ulang Nemo. Untuk menghapus paket, gunakan `sudo apt remove iris-convert`. Lokasi program di paket adalah `/usr/lib/iris-convert/iris`. Untuk membangun paket sendiri, jalankan `bash build-deb.sh` dengan rustc, build-essential dan dpkg-dev terpasang.

## Alternatif instalasi dari kode sumber

Ekstrak ZIP, buka terminal di folder yang berisi install.sh dan jalankan:

```sh
sudo apt update
sudo apt install cargo build-essential nemo-python python3-gi-cairo libreoffice-writer libreoffice-calc libreoffice-impress imagemagick libnotify-bin
bash install.sh
```

Jika paket nemo-python tidak tersedia, coba nama python3-nemo pada perintah apt di atas. Jalankan install.sh sebagai pengguna biasa. Selesaikan dahulu penyalinan atau pemindahan berkas, kemudian jalankan `nemo -q` dan buka lagi Nemo. Pastikan ekstensi Iris aktif di pengaturan pengaya Nemo.

## Uji dengan salinan berkas

1. Pilih satu DOCX lokal di tengah jendela Nemo. Tahan tombol kiri tanpa bergerak selama setengah detik.
2. Geser mendatar ke kanan sekitar 40 piksel sambil tetap menahan tombol. Arahkan ke irisan PDF di atas sampai hijau lalu lepas. Menu mengikuti posisi awal klik dan bergeser ke dalam layar dekat tepi monitor.
3. Tunggu notifikasi dan buka PDF di folder sumber. Jika nama sudah ada, hasil mendapat akhiran (1), (2), dan seterusnya. Periksa tata letak karena font dan dukungan LibreOffice bisa berbeda dari Word.
4. Ulangi dan tekan Esc untuk membatalkan. Jika pointer keluar dari kotak menu atau menu belum muncul, Nemo dapat melakukan seret biasa. Gunakan Esc sebelum melepas tombol untuk menghindari perpindahan berkas.
5. Seret cepat tanpa menahan untuk menggunakan fungsi biasa Nemo.

## Format

- DOC, DOCX, ODT, RTF, TXT → PDF, DOCX, ODT, RTF
- XLS, XLSX, ODS → PDF, XLSX, ODS
- PPT, PPTX, ODP → PDF, PPTX, ODP
- PNG, JPG, JPEG, WebP, BMP, TIF, TIFF → PNG, JPG, WebP, BMP (hanya bingkai pertama)

Format sumber disembunyikan. Folder harus bisa ditulisi. Gunakan berkas tepercaya. Tidak ada unggahan ke layanan konversi.

## Terminal dan pencopotan

Uji mesin Rust versi instalasi dari kode sumber secara terpisah jika menu tidak muncul:

```sh
~/.local/lib/iris/iris --formats "Contoh.docx"
~/.local/lib/iris/iris "Contoh.docx" pdf
```

Untuk mencopot, jalankan `bash install.sh uninstall` dari folder proyek lalu mulai ulang Nemo. Hasil konversi tetap tersimpan.
