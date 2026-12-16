---
name: vi-video-guide
description: Dựng video hướng dẫn từ nhiều cảnh quay, có giọng Việt cục bộ, phụ đề và chương MP4 trên Windows.
---

# Quy trình

1. Từ gốc repo, theo README để lập bảng nguồn và ảnh xem nhanh. Đọc các mốc trong video, kiểm tra đủ đầu và cuối từng thao tác. Ghi nhận cảnh thiếu, video dọc, cảnh quay lại và các phương thức khác nhau. Giữ file nguồn nguyên vẹn.
2. Lập danh sách thao tác theo trình tự công việc. Giới thiệu phạm vi bằng cảnh thật, sau đó chia chương theo mục tiêu. Mỗi dòng timeline là một hành động và kết quả nhìn thấy. Không suy đoán trạng thái giao dịch từ màn hình đang chờ. Nếu thiếu hình minh họa, dùng thẻ chữ và báo rõ.
3. Mặc định dùng giọng **Hải Đăng** của VieNeu v3 Turbo (nam miền Bắc) cho video mới. Khi người dùng chỉ định giọng khác, dùng giọng họ chọn. Giữ giọng đã chọn khi sửa dự án cũ, trừ khi có yêu cầu đổi giọng. Sao chép example vào thư mục mới. Chỉnh project.json, timeline.txt. Thêm các từ khó đọc vào pronunciation, giữ chính tả chuẩn trên phụ đề. Nếu có cảnh dọc, khai báo portrait. Không tự làm mờ hoặc cắt mất nút bấm.
4. Chạy narrate.py. Nghe các từ viết tắt và tên riêng. Cắt lại mốc nếu lời và thao tác lệch. Kiểm tra phụ đề bằng mắt, sửa breaks.json để giữ cụm nghĩa liền nhau.
5. Chạy render.py. Xem mở đầu, chuyển chương, cảnh dọc, các bước quan trọng và kết thúc. So thời lượng MP4 với SRT, rà tiếng đầu cuối từng câu. Giao MP4, SRT và danh sách chương. Nêu rõ giới hạn của nguồn.
6. Khi máy đang dùng cho game, chạy từng công đoạn nối tiếp ở ưu tiên thấp và tránh bộ mã hóa GPU.
7. Khi người dùng muốn thêm một bản giọng khác, dùng variant.py với thư mục mới. Giữ nguyên bản đã duyệt. Chọn giọng theo yêu cầu gần nhất và giữ tên chính xác trong project.json.
8. Dùng cảnh ngang tràn khung, tên chương phía trên, phụ đề tối đa hai dòng phía dưới. Chỉ gắn logo do người dùng chọn. Tránh để logo trùng trên thẻ mở đầu và kết thúc.
9. Dùng timing để người xem thấy đúng màn hình trước lời đọc. Chú ý thao tác xác nhận, đổi thiết bị và các lựa chọn thanh toán. Chạy check.py cho từng bản, nghe lại âm đầu, từ viết tắt và câu kết, đối chiếu với video thực tế.
