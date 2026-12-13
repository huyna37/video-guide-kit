# Video Guide Kit

Dựng hướng dẫn bằng tiếng Việt trên Windows từ nhiều đoạn quay màn hình hoặc điện thoại. Kết quả gồm MP4 H.264 1920 × 1080, 30 fps, AAC 48 kHz, phụ đề trong hình, SRT rời và chương tua nhanh. Một câu ứng với một cảnh. Phần mềm thay âm thanh nguồn bằng giọng đọc cục bộ.

## Cài đặt

Dùng Python 3.12, phông Segoe UI và FFmpeg có libass, libx264. Đặt ffmpeg.exe và ffprobe.exe trong tools/ffmpeg. Mở PowerShell tại gốc repo.

~~~powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
New-Item -ItemType Directory -Force source/demo,output
Copy-Item example output/demo -Recurse
~~~

## Làm video đầu tiên

Đặt hai clip thử vào source/demo. Ví dụ cần screen.mp4 ngang dài từ 11 giây và phone.mp4 dọc dài từ 6 giây. Thay nội dung mẫu để khớp thao tác thật.

~~~powershell
.venv/Scripts/python.exe inventory.py source/demo output/inventory
.venv/Scripts/python.exe -X utf8 narrate.py output/demo --setup
.venv/Scripts/python.exe -X utf8 render.py output/demo
~~~

Lần đầu cần mạng để tải model VieNeu vào tools/voice-tts/model-cache. Các lần sau bỏ --setup để chạy ngoại tuyến. Đọc điều kiện sử dụng của model và giọng trước khi phân phối. File xuất nằm tại output/demo-full-hd.mp4 và output/demo-full-hd.srt.

## Đổi nguồn

- project.json khai báo source tính từ gốc repo, pattern chứa {id}, slug là tên file đầu ra, voice là tên giọng có sẵn trong VieNeu. pronunciation thay chữ theo cách đọc chỉ trong audio.
- timeline.txt dùng dòng #Tên chương và các dòng mã_clip giây_đầu giây_cuối|Lời đọc. Mốc cuối tính từ đầu file. Dùng 0 0 0 cho thẻ đầu và cuối. Mỗi dòng nên dưới 100 ký tự lời đọc. Video đầu vào ngang 16:9 hoặc dọc 9:16. Đổi định dạng khác về đúng tỉ lệ trước khi dựng.
- Khai báo từng mã dọc trong portrait với tiêu đề và dòng chỉ dẫn. cards tùy chọn ánh xạ số thứ tự cảnh tính từ 0 sang ba dòng chữ như opening.
- breaks.json tùy chọn, ví dụ {"1":"biểu mẫu"} xuống dòng ngay sau cụm này trong phụ đề thứ hai. Giữ cụm có nghĩa và tối đa hai dòng.
- Cảnh co giãn theo độ dài lời. Chỉnh mốc để lời trùng thao tác trước khi xuất chính thức. Nếu thay video cùng tên, dùng thư mục dựng mới để tránh dùng nhầm cảnh lưu tạm.
- Mã chỉ dựng trên máy, không cần tài khoản CapCut. Repo không chứa bản ghi, trọng số, môi trường Python hay dữ liệu dự án riêng.
