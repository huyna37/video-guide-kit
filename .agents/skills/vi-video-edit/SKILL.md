---
name: vi-video-edit
description: Thêm chuyển cảnh, chữ động, callout mũi tên, banner chú thích, ảnh nổi PiP, làm nổi vùng thao tác và chỉnh màu theo từng cảnh trong Video Guide Kit trên khung ngang hoặc dọc.
---

# Dựng hậu kỳ theo từng cảnh

Đọc `timeline.txt`, `project.json` và `cues.json` (nếu đã dựng cơ sở) để biết chỉ số cảnh, khoảng trống trước/sau phụ đề và thời lượng từng cảnh. Có thể kết hợp đồng thời `edit`, `motion` và `audio` trên cùng một cảnh.

Thêm hoặc gộp khóa `edit` vào `project.json`. Giữ nguyên các cảnh đã cấu hình ngoài phạm vi sửa.

~~~json
{
  "edit": {
    "0": {"caption": "rise"},
    "1": {
      "transition": "wipe",
      "caption": "karaoke",
      "grade": "vivid",
      "spotlights": [
        {"x": 0.60, "y": 0.31, "w": 0.20, "h": 0.18, "start": 0.55, "end": 1.65}
      ],
      "callouts": [
        {"x": 0.70, "y": 0.40, "text": "Bấm Lưu", "start": 0.60, "end": 1.70}
      ],
      "banners": [
        {"title": "Bước 1", "subtitle": "Lưu biểu mẫu", "start": 0.30, "end": 1.90, "position": "bottom-left"}
      ]
    }
  }
}
~~~

- Đếm chỉ số từ `0` theo các dòng có dấu `|` trong `timeline.txt`, kể cả thẻ `0 0 0`. Bỏ khóa của cảnh để tắt.
- **transition**: `"wipe"` (quét chéo), `"shutter"` (cửa chớp ngang), `"slide"` (trượt ngang), `"dissolve"` (mờ qua nền tối) hoặc `"zoom"` (thu phóng khung che). Khai báo ở cảnh vào; hệ thống tự ghép phần chuyển ra ở cuối cảnh trước mà không đổi tổng thời lượng video. Cần tối thiểu `0.1` giây (3–10 khung hình) không có phụ đề ở mỗi bên điểm cắt; nếu thiếu, tăng `lead` hoặc `tail` trong `timing`. Khi đặt trên cảnh đầu, hiệu ứng thay thế `fade in` mặc định.
- **caption**: `"pop"` (nảy nhẹ), `"rise"` (trượt lên), `"sweep"` (tô màu đều cả câu), `"karaoke"` (tô màu từng từ theo nhịp ước lượng độ dài từ) hoặc `"glow"` (viền phát sáng nhẹ khi hiện).
- **grade**: `"natural"`, `"vivid"`, `"soft"`, `"warm"` (ấm nhẹ), `"cool"` (lạnh sắc nét) hoặc `"mono"` (đen trắng).
- **spotlights**: danh sách `{x, y, w, h, start, end}` theo thứ tự thời gian, không chồng lấn, dài tối thiểu `0.2` giây trong thời lượng cảnh, chỉ dùng trên cảnh video thật. Tọa độ chuẩn hóa `[0, 1]`; với cảnh dọc tính riêng trong khung điện thoại (`1312..1920`) và giữ nguyên độ sáng bảng chữ bên trái.
- **callouts**: danh sách `{x, y, text, start, end}` (tùy chọn `"dir"`: `"up"`, `"down"`, `"left"`, `"right"`). Vẽ mũi tên chỉ vào `(x, y)` kèm nhãn chữ, chỉ dùng trên cảnh video thật.
- **banners**: danh sách `{title, start, end}` (tùy chọn `subtitle`, `position`: `"bottom-left"`, `"top-left"`, `"top-right"`). Hiển thị thẻ tiêu đề phụ nổi an toàn phía trên vùng phụ đề.
- **overlays**: danh sách `{path, x, y, w, start, end}` để chèn ảnh/minh họa Picture-in-Picture trên khung `1920x1080` trong khoảng `[start, end]`.
- Khi dùng `spotlights` hoặc `callouts` chung với `motion.effect = "focus"` (zoom), tọa độ bám theo khung hình đầu ra nên hãy chừa lề hộp sáng rộng hơn nút một chút hoặc dùng `pulse` nếu zoom làm lệch vùng cần đọc.

Từ gốc repo chạy `render.py` rồi `check.py` với cùng thư mục dự án theo `README.md`.
