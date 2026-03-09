# Magic Hand Arena

Prototype game gesture interaktif berbasis webcam dengan Python, OpenCV, dan MediaPipe.

## Run

```bash
pip install -r requirements.txt
python main.py
```

Catatan: pada run pertama, jika `mediapipe` Anda adalah build berbasis Tasks (tanpa `mp.solutions`), model `hand_landmarker.task` akan otomatis diunduh ke `assets/models/`.

## Controls

- `S`: mulai game
- `P`: pause/resume
- `R`: restart saat game over
- `Q` atau `Esc`: keluar

Gesture utama:

- `open_palm`: aiming
- `fist`: charge
- `fist -> open_palm + flick`: throw
- `swipe_left / swipe_right`: area attack
- `dua open palm`: shield
