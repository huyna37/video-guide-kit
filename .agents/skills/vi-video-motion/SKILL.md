---
name: vi-video-motion
description: Thêm hiệu ứng chuyển động mượt, zoom vào thao tác, vòng sáng điểm chạm và vệt sáng trên thẻ tiêu đề cho video hướng dẫn ngang hoặc dọc trong Video Guide Kit.
---

# Dẫn mắt theo thao tác

Đọc timeline.txt và project.json của bản đang dựng. Xem khung hình trước, trong và sau thao tác. Chọn điểm cần nhấn theo hình thật. Dùng thẻ mở đầu để tạo điểm nhấn, giữ các cảnh đọc bảng và nhập liệu yên nếu chuyển động làm khó đọc.

Thêm hoặc gộp khóa motion vào project.json. Giữ các cảnh đã cấu hình ngoài phạm vi sửa. Ví dụ dưới đây giả định cảnh 0 là thẻ, cảnh 1 và 2 là video. Thay tọa độ và thời điểm theo nguồn.

~~~json
{
  "motion": {
    "0": {"effect": "orbit"},
    "1": {"effect": "focus", "x": 0.70, "y": 0.40, "at": 1.0, "zoom": 1.12},
    "2": {"effect": "pulse", "x": 0.50, "y": 0.68, "at": 1.2}
  }
}
~~~

- Đếm từ 0 theo các dòng có dấu |, kể cả thẻ. Mỗi cảnh dùng một hiệu ứng. Bỏ khóa của cảnh để tắt. Kiểm tra lại chỉ số sau khi sửa timeline.
- **orbit** chạy ba vệt sáng theo cung trên thẻ 0 0 0 hoặc thẻ khai báo trong cards. Xem lại độ tương phản với tiêu đề dài.
- **pulse** tạo vòng sáng rỗng lan ra rồi tan. Dùng cho điểm chạm khi cần giữ nguyên toàn bộ giao diện.
- **focus** kết hợp vòng sáng với zoom vào rồi trả về bằng đường cong cosine. Mặc định 1.12, cho phép từ 1 đến 1.30. Giữ ít nhất 0.2 giây trước và 0.5 giây sau điểm bấm. Nếu vùng cần đọc bị cắt, giảm zoom hoặc dùng pulse.
- Lấy x và y bằng tọa độ tâm nút chia cho chiều rộng và chiều cao ảnh nguồn, tính từ góc trên trái, từ 0 đến 1. Với video dọc chỉ tính phần điện thoại. Nếu đo trên bản Full HD đã dựng chưa zoom, dùng x = (pixel_x - 1312) / 608 và y = pixel_y / 1080 cho điện thoại.
- at là giây tính từ đầu cảnh **sau co giãn**, không cộng lead. Với đoạn nguồn từ a đến b, lấy thời điểm bấm s trong file gốc và tính (s - a) / (b - a) × frames / 30. Lấy frames từ cues.json của bản dựng hiện tại. Nếu chưa có, dựng bản cơ sở trước. Tính lại sau khi đổi lời hoặc timing.

Từ gốc repo chạy render.py rồi check.py với cùng thư mục dự án theo README. Khi chỉ sửa motion, dùng lại âm thanh đã tạo. Xem ở tốc độ thật và dừng đúng lúc chạm để kiểm tra tâm vòng, vùng chữ, phụ đề và khung cuối. Không dùng hiệu ứng để mô phỏng thao tác chưa xuất hiện trong nguồn.
