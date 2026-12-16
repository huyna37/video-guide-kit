---
name: vi-video-audio
description: Thêm nhạc nền tự giảm âm lượng theo giọng đọc (auto-ducking), hiệu ứng âm thanh (SFX) và giữ âm thanh gốc theo từng cảnh trong Video Guide Kit.
---

# Trộn âm thanh hậu kỳ

Đọc `project.json`, `timeline.txt` và `cues.json` (nếu có) để biết các điểm chuyển cảnh, điểm chạm `motion` và vùng sáng `spotlights`. Giữ nguyên `narration.wav` để `check.py` đối chiếu giọng đọc thuần.

Thêm hoặc gộp khóa `audio` vào `project.json`:

~~~json
{
  "audio": {
    "bgm": {
      "path": "assets/bgm.mp3",
      "volume": 0.14,
      "duck_db": -10,
      "fade_in": 0.6,
      "fade_out": 1.2
    },
    "sfx": {
      "tap": "auto",
      "transition": "auto",
      "spotlight": "auto",
      "volume": 0.35
    },
    "keep_source": {
      "1": 0.15
    }
  }
}
~~~

- **bgm**: nhạc nền lặp hoặc cắt vừa tổng thời lượng video, tự nhỏ xuống theo `duck_db` (mặc định `-10` dB, từ `-30` đến `0`) mỗi khi có giọng đọc. `path` tính từ thư mục dự án hoặc gốc repo.
- **sfx**:
  - `"auto"` tự tạo âm thanh UI sạch bằng tổng hợp số (không cần file ngoài), hoặc truyền đường dẫn file âm thanh riêng (WAV/MP3).
  - `tap` phát đúng lúc `motion.at` (`pulse`/`focus`) và đầu mỗi `callout`.
  - `transition` phát tại đầu cảnh có `edit.transition`.
  - `spotlight` phát tại `start` của mỗi `spotlights`.
- **keep_source**: ánh xạ chỉ số cảnh (từ `0`) sang mức âm lượng (`0` đến `1`) để giữ lại một phần âm thanh gốc của clip nguồn, tự co giãn tốc độ theo `atempo` cho khớp thời lượng cảnh.

Từ gốc repo chạy `render.py` rồi `check.py` theo `README.md`. Nếu chỉ sửa `audio` mà không đổi hình hay lời đọc, `render.py` dùng lại các file `part*.mp4` đã dựng và tạo `soundtrack.wav` mới.
