# Download video by LucTrung

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/PySide6-Qt6-41CD52?logo=qt&logoColor=white)
![yt-dlp](https://img.shields.io/badge/yt--dlp-Powered-E53935)
![FFmpeg](https://img.shields.io/badge/FFmpeg-Integrated-007808?logo=ffmpeg&logoColor=white)
![Windows](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D6?logo=windows&logoColor=white)
![License](https://img.shields.io/badge/License-GPLv3-blue)

Ứng dụng desktop Windows chạy ngầm siêu nhẹ viết bằng **Python + PySide6**, tự động bắt link từ Clipboard và tải nhanh **YouTube**, **Facebook (Video & Reels)**, cùng **TikTok (Video & Photo Mode Slideshow không logo)** với chất lượng cao, hoàn toàn không hiện cửa sổ dòng lệnh (CMD).

- **Tác giả:** Lục Bảo Trung ([luctrung0808](https://github.com/luctrung0808))
- **Mã nguồn & Phát hành:** [github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung](https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung)
- **Giấy phép:** GNU General Public License v3.0 (GPLv3)

---

## Tính năng nổi bật

- **Tự động bắt link Clipboard & Bảng nổi thông minh (Floating Popup):**
  - Lắng nghe sự kiện `QClipboard.dataChanged` (tiết kiệm CPU, không polling).
  - Bật bảng nổi gọn đẹp ở góc dưới bên phải màn hình, tự đọc tiêu đề bài đăng và tự ẩn sau 10 giây nếu không thao tác (tạm dừng đếm ngược khi di chuột vào hoặc khi đang tải).
  - Tự động chuyển đổi nút tải phù hợp theo nội dung: **Tải Video (MP4)** / **Tải Nhạc (MP3)** cho video, hoặc **Tải Bộ Ảnh + Nhạc** / **Chỉ Tải Bộ Ảnh** / **Chỉ Tải Nhạc MP3** cho TikTok Photo Mode.
- **Tải YouTube & Facebook chất lượng cao (MP4 / MP3):**
  - Hỗ trợ `youtube.com/watch`, `youtu.be/`, `youtube.com/shorts/` và Facebook Video, Reels, Watch, `share/v`, `share/r`, `fb.watch`.
  - Ghép luồng MP4 chuẩn tương thích cao và trích xuất MP3 (lên tới 320kbps) qua **FFmpeg** tích hợp sẵn từ `imageio-ffmpeg`.
  - Hỗ trợ nạp tệp `cookies.txt` (do người dùng tự chọn thủ công) để tải video trong nhóm kín Facebook — ứng dụng **tuyệt đối không** truy cập hay đọc dữ liệu cookie từ trình duyệt Chrome/Edge trên máy.
- **Tải TikTok Video & Photo Mode (Slideshow) không watermark:**
  - Tự động giải mã link rút gọn (`vt.tiktok.com`, `vm.tiktok.com`) để phân biệt bài đăng Video và bài đăng Ảnh.
  - Bóc tách trọn bộ ảnh gốc chất lượng cao theo cơ chế dự phòng 3 tầng, tạo thư mục con riêng theo tiêu đề bài viết, đánh số `01.jpg`, `02.jpg`... kèm tùy chọn lưu nhạc nền `audio.mp3`.
- **Chạy ngầm khay hệ thống & Khởi động cùng Windows:**
  - Bấm `×` chỉ ẩn xuống góc phải thanh tác vụ (`QSystemTrayIcon`), chống mở trùng ứng dụng (`QLocalServer` / `QLocalSocket`).
  - Hỗ trợ bật/tắt tự khởi động cùng Windows từ menu chuột phải khay hệ thống.
- **Lưu trữ thông minh & Tùy biến linh hoạt:**
  - Mặc định tự động nhận diện thư mục `Downloads` chuẩn của Windows (qua Windows Known Folder `FOLDERID_Downloads`) và lưu tệp gọn gàng tại đó; người dùng có thể đổi sang bất kỳ thư mục nào khác ngay trong giao diện chính.

---

## Tải nhanh bản `.exe` (Dành cho người dùng Windows)

Không cần cài Python hay FFmpeg — tải trực tiếp tệp thực thi độc lập hoặc bộ cài đặt tại trang phát hành chính thức:

👉 **[Tải bản mới nhất tại Releases](https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung/releases/latest)**

---

## Hướng dẫn chạy từ mã nguồn & Đóng gói

### 1. Chạy trực tiếp bằng Python

```bat
git clone https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung.git
cd File-Exe-DownloadVideoByLucTrung
python -m pip install -r requirements.txt
python generate_icon.py
python main.py
```

Khởi động ẩn thẳng xuống khay hệ thống:

```bat
python main.py --minimized
```

### 2. Tự đóng gói thành file `.exe` độc lập & Bộ cài đặt

- Chạy **`build_exe.bat`** để tạo file đơn **`dist\Download video by LucTrung.exe`** (đã nhúng icon, FFmpeg và thông tin bản quyền từ `version_info.txt`).
- (Tùy chọn) Mở **`installer.iss`** bằng [Inno Setup](https://jrsoftware.org/isinfo.php) và nhấn **Compile** để tạo bộ cài đặt chuyên nghiệp **`dist\installer\Setup_Download_video_by_LucTrung.exe`**.

---

## Bản quyền (License)

Dự án được phát hành dưới giấy phép **[GNU General Public License v3.0 (GPLv3)](LICENSE)**.

Copyright (c) 2026 **Lục Bảo Trung (`luctrung0808` / `LucTrung`)**.  
Bạn được phép sử dụng, nghiên cứu, sửa đổi và phân phối lại mã nguồn theo đúng các điều khoản của giấy phép GPLv3 (giữ nguyên thông báo bản quyền và phát hành các bản sửa đổi dưới cùng giấy phép GPLv3).

---

## Tuyên bố miễn trừ trách nhiệm (Disclaimer)

Phần mềm **Download video by LucTrung** được phát triển nhằm mục đích **học tập, nghiên cứu kỹ thuật Python/PySide6 và lưu trữ nội dung cá nhân hợp pháp**. Người dùng chịu hoàn toàn trách nhiệm về việc tuân thủ các điều khoản dịch vụ của nền tảng (YouTube, TikTok, Facebook) cũng như quy định pháp luật về bản quyền đối với các nội dung tải về. Tác giả không chịu trách nhiệm đối với bất kỳ hành vi sử dụng sai mục đích hoặc vi phạm bản quyền nào từ phía người dùng.
