# PlantMD — Rencana Implementasi Game Gesture Interaktif

## Judul Konsep

**Magic Hand Arena** — game interaktif berbasis kamera di mana pemain mengendalikan energi, menangkap objek, melempar proyektil, mengaktifkan shield, dan menyelesaikan wave musuh hanya dengan gerakan tangan.

---

# 1. Tujuan Proyek

Membuat game sederhana tetapi terlihat modern, responsif, dan menarik secara visual, yang dikendalikan langsung dengan **kamera webcam** dan **gesture tangan** pemain.

Game harus:

- berjalan real-time
- membaca posisi tangan dari kamera
- mengenali beberapa gesture dasar
- mengubah gesture menjadi aksi di game
- memiliki feedback visual yang jelas
- terasa “ajaib”, halus, dan memuaskan saat dimainkan

---

# 2. Konsep Inti Game

Pemain berdiri atau duduk di depan kamera.

Tangan pemain menjadi “controller virtual”:

- **telapak terbuka** = idle / aim / arahkan energi
- **genggam** = ambil / charge power
- **dorong ke depan / flick** = lempar projectile
- **dua tangan terbuka** = aktifkan shield
- **gerakan swipe kanan/kiri** = dash / pindah target / serangan area

Objek-objek game muncul di layar:

- orb energi
- target musuh
- partikel sihir
- shield
- combo indicator
- skor
- timer
- health bar

---

# 3. Hasil Akhir yang Ingin Dicapai

Output akhir harus terlihat seperti ini:

- kamera aktif dan menampilkan feed pemain
- sistem mendeteksi tangan dan menampilkan tracking landmark
- ada overlay visual yang cantik di atas video
- pemain bisa melakukan gesture untuk memunculkan energi
- energi bisa dilempar ke target
- target bereaksi ketika terkena
- skor bertambah
- ada efek partikel, glow, pulse, hit effect
- game loop berjalan stabil
- UI jelas dan mudah dibaca
- interaksi terasa cepat dan tidak membingungkan

---

# 4. Stack Teknologi yang Disarankan

## Opsi Stack Paling Praktis

- **Python**
- **OpenCV** untuk kamera dan rendering frame dasar
- **MediaPipe Hands** untuk tracking tangan dan landmark
- **NumPy** untuk perhitungan posisi / smoothing / collision sederhana
- **Pygame** atau rendering langsung di OpenCV untuk logika game 2D

## Opsi Lebih Advance

- **Python + OpenCV + MediaPipe + Pygame**
- atau
- **JavaScript + TensorFlow.js / MediaPipe Tasks + Canvas/WebGL**
- atau
- **Unity + MediaPipe bridge** bila ingin lebih visual dan scalable

## Rekomendasi Implementasi Awal

Untuk versi pertama:

- gunakan **Python + OpenCV + MediaPipe**
- render langsung ke frame video
- fokus ke gameplay prototype dulu
- setelah gameplay enak, baru poles UI/UX dan efek visual

---

# 5. Struktur Modul Aplikasi

Pisahkan sistem menjadi beberapa modul agar generator kode mudah memetakan implementasi.

## 5.1 Camera Module

Tugas:

- inisialisasi webcam
- membaca frame per loop
- mirror frame agar natural seperti cermin
- resize frame agar performa stabil
- mengirim frame ke detector dan renderer

Tanggung jawab:

- start camera
- validate webcam available
- get latest frame
- release resource saat app ditutup

## 5.2 Hand Tracking Module

Tugas:

- memproses frame kamera
- mendeteksi tangan
- mengambil landmark jari dan telapak
- mengidentifikasi tangan kiri / kanan
- menyimpan posisi penting seperti:
  - wrist
  - thumb tip
  - index tip
  - middle tip
  - ring tip
  - pinky tip
  - palm center

Output:

- apakah tangan terdeteksi
- jumlah tangan
- daftar landmark per tangan
- bounding box tangan
- confidence score

## 5.3 Gesture Recognition Module

Tugas:

- membaca data landmark
- menentukan gesture saat ini
- mendeteksi perubahan gesture
- memberi event yang stabil, bukan noise

Gesture minimum:

- open palm
- fist
- pinch
- swipe
- throw
- two-hand shield

Output:

- current gesture
- gesture confidence
- gesture start
- gesture hold
- gesture released
- motion velocity

## 5.4 Game State Module

Tugas:

- mengatur state game
- start menu
- playing
- paused
- game over
- restart

Juga mengatur:

- skor
- health
- combo
- timer
- level / wave
- object spawning

## 5.5 Gameplay Logic Module

Tugas:

- memunculkan orb
- charge attack
- lempar projectile
- spawn target / enemy
- collision detection
- reward dan penalty
- combo system

## 5.6 Visual FX Module

Tugas:

- glow effect
- trail effect
- particle burst
- impact effect
- shield circle
- UI pulse saat action berhasil

## 5.7 Audio Module

Opsional tapi sangat disarankan:

- suara spawn
- suara charge
- suara lempar
- suara hit
- suara shield
- suara game over
- background ambience

---

# 6. Flow Aplikasi

## 6.1 Saat aplikasi dibuka

- tampilkan splash sederhana
- cek kamera tersedia
- load model hand tracking
- load asset visual
- masuk ke halaman start

## 6.2 Saat pemain menekan mulai

- kamera aktif
- sistem mulai tracking tangan
- UI tutorial singkat tampil 3–5 detik
- game masuk ke mode bermain

## 6.3 Saat bermain

Loop utama:

1. ambil frame kamera
2. proses deteksi tangan
3. ekstrak landmark
4. klasifikasi gesture
5. update game state
6. update objek, partikel, skor, timer
7. render frame akhir
8. tampilkan ke layar

## 6.4 Saat game berakhir

- tampilkan skor akhir
- tampilkan akurasi / combo tertinggi
- sediakan tombol restart
- simpan high score lokal

---

# 7. Desain Gesture dan Mapping Aksi

## 7.1 Open Palm

Deteksi:

- sebagian besar jari terbuka
- jarak fingertip terhadap palm cukup besar

Makna:

- mode siap
- arahkan aim cursor
- memilih target
- mempersiapkan magic orb

Aksi:

- orb kecil berputar di sekitar telapak
- muncul efek glow lembut

## 7.2 Fist

Deteksi:

- semua atau mayoritas jari menutup ke telapak

Makna:

- charge energi
- ambil orb
- tahan power

Aksi:

- orb membesar
- warna / intensitas glow meningkat
- charge bar naik
- suara charging diputar

## 7.3 Release / Throw

Deteksi:

- sebelumnya fist/charge
- lalu telapak terbuka cepat
- ditambah motion velocity ke arah tertentu

Makna:

- lempar projectile

Aksi:

- orb ditembakkan ke arah target
- trail effect muncul
- saat kena target ada ledakan kecil
- skor bertambah

## 7.4 Pinch

Deteksi:

- ibu jari dan telunjuk saling mendekat

Makna:

- grab item
- interaksi UI
- pilih menu
- tarik objek

Aksi:

- objek mengikuti tangan
- cocok untuk menu atau mode puzzle

## 7.5 Swipe Left / Right

Deteksi:

- tangan bergerak cepat horizontal
- velocity melewati threshold

Makna:

- serangan area
- pindah target
- dodge / dash

Aksi:

- slash effect
- musuh di area tertentu terdampak
- kamera screen shake ringan

## 7.6 Two-Hand Shield

Deteksi:

- dua tangan terdeteksi
- keduanya open palm
- jarak antar telapak sesuai threshold

Makna:

- aktifkan shield pertahanan

Aksi:

- lingkaran energi muncul di depan pemain
- serangan musuh tertahan
- shield punya durasi terbatas

---

# 8. Aturan Gameplay

## 8.1 Objective

Pemain harus menghancurkan target sebanyak mungkin dalam waktu tertentu.

## 8.2 Mekanik Dasar

- target muncul acak di layar
- pemain charge dengan genggam
- lempar dengan release gesture
- target yang kena memberi poin
- miss shot mengurangi akurasi
- combo naik jika kena berturut-turut
- musuh tertentu menembakkan serangan
- shield bisa dipakai untuk bertahan

## 8.3 Sistem Poin

Contoh:

- hit biasa = 10 poin
- hit cepat = 15 poin
- combo x5 = bonus 25 poin
- perfect wave = bonus 100 poin

## 8.4 Sistem Combo

- setiap hit beruntun tanpa miss menaikkan combo
- combo meningkatkan efek visual
- combo tinggi memberi aura lebih keren
- jika miss atau terlalu lama idle, combo reset

## 8.5 Tingkat Kesulitan

- wave awal lambat
- target besar dan mudah
- semakin lama:
  - target lebih cepat
  - ukuran lebih kecil
  - jumlah lebih banyak
  - ada target bergerak
  - ada target palsu / jebakan

---

# 9. Input dan Output Sistem

## 9.1 Input

Input utama:

- video real-time dari webcam
- posisi tangan
- bentuk gesture
- arah gerakan tangan
- kecepatan gerakan

## 9.2 Output

Output visual:

- feed kamera
- overlay landmark tangan
- UI game
- efek partikel
- orb energi
- shield
- target
- skor
- timer
- combo

Output audio:

- sound effect interaksi
- hit sound
- charge sound
- ambience

Output logika:

- event gesture
- update skor
- collision result
- state transisi

---

# 10. Pipeline Data

## 10.1 Dari Kamera ke Gesture

1. webcam mengambil frame
2. frame di-flip horizontal
3. frame dikonversi ke format yang dibutuhkan model
4. MediaPipe mendeteksi tangan
5. landmark diekstraksi
6. landmark dianalisis
7. gesture ditentukan

## 10.2 Dari Gesture ke Gameplay

1. gesture dibaca
2. event dibuat
3. game engine update state
4. object muncul / bergerak / hilang
5. skor diperbarui
6. render frame final

---

# 11. Detail Deteksi Gesture

## 11.1 Data Landmark yang Digunakan

Gunakan landmark utama:

- wrist
- MCP / PIP / DIP / TIP tiap jari
- center telapak (dihitung dari kombinasi titik)

## 11.2 Logika Open Palm

Aturan sederhana:

- index tip lebih jauh dari palm daripada index pip
- middle tip lebih jauh dari palm daripada middle pip
- ring tip lebih jauh dari palm daripada ring pip
- pinky tip lebih jauh dari palm daripada pinky pip

Jika 3–4 jari memenuhi threshold:

- state = open palm

## 11.3 Logika Fist

Aturan:

- fingertip dekat ke palm
- semua jari melengkung
- area tangan lebih compact

Jika sebagian besar jari tertutup:

- state = fist

## 11.4 Logika Pinch

Aturan:

- jarak thumb tip ke index tip < threshold
- posisi stabil beberapa frame

Jika stabil:

- state = pinch

## 11.5 Logika Swipe

Aturan:

- centroid tangan bergerak horizontal cepat
- velocity > threshold
- arah kiri/kanan jelas

Jika lolos:

- event swipe triggered

## 11.6 Logika Throw

Aturan:

- sebelumnya charge/fist
- lalu pelepasan cepat ke open palm
- velocity ke depan / diagonal / arah layar cukup tinggi

Catatan:

- untuk kamera 2D, “ke depan” dapat disimulasikan dari perubahan ukuran tangan atau percepatan gerakan frame-to-frame

---

# 12. Smoothing dan Anti-Noise

Agar game tidak terasa bergetar atau salah baca:

## Gunakan:

- moving average untuk posisi tangan
- buffer 5–10 frame untuk gesture confirmation
- debounce event agar swipe tidak terbaca 3 kali
- confidence threshold minimal
- cooldown singkat setelah gesture tertentu

## Tujuan:

- pointer lebih halus
- gesture lebih stabil
- pengalaman bermain lebih enak

---

# 13. Logika Objek Dalam Game

## 13.1 Magic Orb

Properti:

- posisi
- ukuran
- warna / glow intensity
- charge level
- velocity
- alive status

State:

- idle
- charging
- ready
- thrown
- hit
- expired

## 13.2 Target / Enemy

Properti:

- posisi
- ukuran
- health
- movement pattern
- reward point
- alive status

Jenis:

- basic target
- fast target
- armored target
- fake decoy
- boss target

## 13.3 Shield

Properti:

- aktif / tidak
- durasi
- radius
- cooldown
- opacity animasi

---

# 14. UI / UX yang Disarankan

## HUD Utama

Tampilkan:

- skor di kiri atas
- timer di kanan atas
- combo di tengah atas
- health atau energy di bawah
- indikator gesture aktif di pojok
- notifikasi kecil saat aksi berhasil

## Indikator Gesture

Contoh:

- OPEN PALM
- CHARGING
- THROW READY
- SHIELD ACTIVE

## Feedback Penting

- saat charge: lingkaran energi membesar
- saat hit: teks “HIT +10”
- saat combo: “COMBO x5”
- saat shield aktif: aura biru mengelilingi player zone
- saat miss: efek redup singkat

---

# 15. Gaya Visual yang Direkomendasikan

Tema visual:

- futuristik + sihir
- warna dominan ungu, biru, cyan, emas
- glow lembut
- garis energi tipis
- partikel kecil bertebaran
- target bercahaya
- UI minimalis tetapi tajam

Agar terlihat keren walau sederhana:

- gunakan bloom palsu / glow overlay
- trail effect saat orb bergerak
- pulse animation saat hit
- sedikit screen shake saat impact
- animasi spawn target yang halus

---

# 16. Desain Audio yang Direkomendasikan

Audio akan sangat meningkatkan rasa “wah”.

Minimal sound effect:

- camera start
- orb charge
- orb throw
- target hit
- combo up
- shield activate
- game over

Musik:

- ambient sci-fi ringan
- tidak terlalu ramai agar fokus ke gerakan

---

# 17. Performa dan Optimasi

## Target

- 24 sampai 30 FPS minimal
- deteksi tangan stabil
- latensi rendah

## Strategi

- resize frame ke resolusi sedang
- batasi jumlah tangan maksimum 2
- hindari partikel berlebihan
- gunakan collision sederhana berbasis lingkaran
- update visual berat tidak setiap frame bila perlu

## Fallback

Jika performa buruk:

- matikan efek glow berat
- kurangi partikel
- turunkan resolusi kamera
- pakai satu tangan saja untuk mode basic

---

# 18. Struktur Folder yang Disarankan

```text
project/
├── main.py
├── config.py
├── requirements.txt
├── assets/
│   ├── sounds/
│   ├── sprites/
│   ├── fonts/
│   └── effects/
├── core/
│   ├── camera.py
│   ├── tracker.py
│   ├── gestures.py
│   ├── game_state.py
│   ├── renderer.py
│   └── utils.py
├── gameplay/
│   ├── player.py
│   ├── orb.py
│   ├── target.py
│   ├── shield.py
│   ├── wave_manager.py
│   └── collision.py
├── ui/
│   ├── hud.py
│   ├── menus.py
│   └── overlays.py
└── docs/
    └── plantmd.md
```
