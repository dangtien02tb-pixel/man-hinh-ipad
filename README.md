# Màn hình iPad để bàn

GitHub Actions đọc số liệu từ Google Apps Script, vẽ ảnh xám 1668×2388 (iPad Pro 11 inch thế hệ 2)
bằng `render.py`, rồi đăng lên GitHub Pages ở một đường dẫn bí mật.

- `render.py`: vẽ ảnh. Thử ở máy: `python render.py --mau` (dùng `du-lieu-mau.json`, dữ liệu giả).
- `.github/workflows/ve-anh.yml`: lịch chạy (19h–0h 30 phút/lần, 0h–2h 1 tiếng/lần, giờ Việt Nam).
- `trang/index.html`: trang iPad mở, tự tải ảnh mới mỗi 5 phút.

Repo public: **không có link, token hay đường dẫn bí mật nào trong code**. Tất cả nằm trong
Settings → Secrets and variables → Actions: `APPS_SCRIPT_URL`, `APPS_SCRIPT_TOKEN`, `DUONG_DAN_BI_MAT`.
