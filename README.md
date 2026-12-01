# Download video by LucTrung

Ứng dụng desktop Windows chạy ngầm siêu nhẹ viết bằng **Python + PySide6**, tự động bắt link **YouTube**, **TikTok (Video & Ảnh Slideshow)** và **Facebook (Video & Reels)** từ Clipboard, tải **MP4**, **MP3 (320kbps)** hoặc **trọn bộ ảnh không watermark** hoàn toàn không hiện cửa sổ CMD và sẵn sàng đóng gói thành file `.exe` độc lập.

Tác giả: **[luctrung0808](https://github.com/luctrung0808)**

---

## Tính năng nổi bật

- **Giao diện Dark Mode hiện đại (PySide6 / Qt6):** Hỗ trợ High-DPI sắc nét trên Windows 10/11, bo góc, tông màu đen - xám - đỏ đồng bộ.
- **Chạy ngầm ở Khay hệ thống (System Tray):** Bấm nút `×` chỉ ẩn xuống góc phải thanh tác vụ. Menu chuột phải đầy đủ:
  - Mở giao diện chính
  - Tự động bắt link Clipboard (Bật/Tắt)
  - Mở thư mục lưu file
  - Khởi động cùng Windows (`HKCU\Software\Microsoft\Windows\CurrentVersion\Run`)
  - Thoát hoàn toàn
- **Chống mở trùng ứng dụng (Single Instance):** Sử dụng `QLocalServer` / `QLocalSocket` — mở lại app khi đang chạy ngầm sẽ tự bật cửa sổ chính lên thay vì chạy 2 tiến trình.
- **Tự động bắt link Clipboard & Bảng nổi thông minh (Floating Popup):**
  - Lắng nghe sự kiện `QClipboard.dataChanged` (không dùng polling gây tốn CPU).
  - Nhận diện chính xác 4 nhóm nguồn:
    - **YouTube:** `youtube.com/watch`, `youtu.be/`, `youtube.com/shorts/`
    - **TikTok Video & TikTok Ảnh (Photo Mode):** `tiktok.com/@.../video/...`, `tiktok.com/@.../photo/...` và giải mã link rút gọn `vt.tiktok.com/...`, `vm.tiktok.com/...`
    - **Facebook Video & Reels:** `facebook.com/.../videos/...`, `facebook.com/reel/...`, `facebook.com/watch/...`, `facebook.com/share/v/...`, `facebook.com/share/r/...`, `fb.watch/...`
  - Tự chuyển đổi nút bấm theo loại nội dung: **Tải Video (MP4)** / **Tải Nhạc (MP3)** cho video, hoặc **Tải Bộ Ảnh + Nhạc** / **Chỉ Tải Bộ Ảnh** / **Chỉ Tải Nhạc MP3** cho TikTok Photo Mode.
  - Tự ẩn sau 10 giây nếu không tương tác (dừng đếm ngược khi di chuột vào hoặc đang tải), tải xong có nút **Mở thư mục** bôi đen file vừa tải hoặc mở thẳng thư mục album ảnh.
- **Tải TikTok Photo Mode (Slideshow) không watermark:**
  - Bóc tách ảnh gốc chất lượng cao từ bài đăng ảnh TikTok, tạo thư mục con riêng theo tiêu đề bài đăng và tải song song đánh số `01.jpg`, `02.jpg`, `03.jpg`... kèm tùy chọn lưu `audio.mp3`.
- **Hỗ trợ Facebook Reels/Watch & tệp `cookies.txt` tùy chọn:**
  - Tự động ghép luồng MP4 chất lượng cao bằng `FFmpeg` từ `imageio-ffmpeg`.
  - Hỗ trợ nạp tệp `cookies.txt` (Netscape format) ngay trên giao diện chính để tải video trong nhóm kín Facebook khi cần (không đọc cookie trực tiếp từ trình duyệt).
- **Thư mục lưu thông minh:**
  - Nếu máy có ổ `D:\`, mặc định lưu vào `D:\Download`.
  - Nếu chỉ có ổ `C:\`, tự động lưu vào `C:\Users\<User>\Downloads\Download video by LucTrung`.
  - Lưu cấu hình tại `%APPDATA%\DownloadVideoByLucTrung\config.json`.

---

## Cấu trúc dự án

```text
DownloadVideoByLucTrung/
├── app/
│   ├── __init__.py
│   ├── config.py           # Cấu hình %APPDATA%, cookies.txt, thư mục mặc định, Startup Registry
│   ├── constants.py        # Hằng số ứng dụng & định dạng ưu tiên
│   ├── controller.py       # Điều phối Clipboard, Popup, Tray, Main Window & Workers
│   ├── downloader.py       # QThread giải mã link, lấy thông tin & tải media
│   ├── ffmpeg_helper.py    # Tìm FFmpeg & ẩn cửa sổ CMD cho subprocess Windows
│   ├── floating_popup.py   # Bảng nổi thông minh góc dưới phải màn hình
│   ├── main_window.py      # Cửa sổ chính + lịch sử tải trong phiên
│   ├── styles.py           # Giao diện Dark Mode Qt6
│   ├── tiktok_photo.py     # Bộ bóc tách & tải song song album ảnh TikTok Photo Mode
│   ├── tray_manager.py     # Khay hệ thống (System Tray)
│   └── url_detector.py     # Regex nhận diện YouTube, TikTok (Video/Ảnh) & Facebook + giải mã link rút gọn
├── assets/
│   ├── app_icon.png
│   └── app_icon.ico
├── generate_icon.py        # Script tạo bộ icon PNG & ICO bằng Pillow
├── main.py                 # Entry point + Single Instance + High-DPI
├── requirements.txt
├── build_exe.bat           # Script đóng gói file .exe độc lập
├── installer.iss           # Script tạo bộ cài đặt Inno Setup
└── .gitignore
```

---

## Hướng dẫn chạy từ mã nguồn

```bat
python -m pip install -r requirements.txt
python generate_icon.py
python main.py
```

Muốn khởi động ẩn thẳng xuống khay hệ thống:

```bat
python main.py --minimized
```

---

## Hướng dẫn đóng gói thành file `.exe` độc lập

1. Chạy trực tiếp file **`build_exe.bat`** (nháy đúp hoặc chạy trong Command Prompt).
2. Script sẽ tự động:
   - Cài các gói trong `requirements.txt`
   - Tạo icon `assets\app_icon.png` và `assets\app_icon.ico`
   - Trích xuất `ffmpeg.exe` từ `imageio-ffmpeg` vào `build\ffmpeg_stage\ffmpeg.exe`
   - Dùng PyInstaller (`--onefile --windowed --noconsole`) xuất ra **`dist\Download video by LucTrung.exe`**
3. File `.exe` trong `dist\` có thể gửi trực tiếp sang máy Windows khác chạy ngay mà không cần cài Python hay FFmpeg.

### Tạo bộ cài đặt chuyên nghiệp (tùy chọn với Inno Setup)

1. Sau khi đã có `dist\Download video by LucTrung.exe`, cài đặt [Inno Setup](https://jrsoftware.org/isinfo.php).
2. Mở file `installer.iss` bằng Inno Setup Compiler và nhấn **Compile**.
3. Bộ cài đặt **`dist\installer\Setup_Download_video_by_LucTrung.exe`** sẽ được tạo kèm tùy chọn lối tắt Desktop, Start Menu và khởi động cùng Windows.
