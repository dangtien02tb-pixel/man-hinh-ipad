#!/usr/bin/env python3
"""Vẽ ảnh dashboard xám cho iPad Pro 11 inch thế hệ 2 (1668 x 2388, dọc).

Bố cục (theo ảnh tham chiếu Sếp gửi): mức dùng Claude → dòng tiền online (Shopee + TikTok)
→ lịch hôm nay → việc cần làm. Phông SF Pro (có sẵn trên macOS, máy chạy GitHub Actions là macOS).

Cách dùng:
  python render.py --mau                 # vẽ bằng du-lieu-mau.json (xem thử bố cục)
  python render.py                       # đọc JSON từ Apps Script (biến môi trường APPS_SCRIPT_URL, APPS_SCRIPT_TOKEN)
  python render.py --vao file.json       # vẽ từ một file JSON có sẵn
Ảnh ra: out/dashboard.png (đổi bằng --ra). --luc để giả lập giờ hiện tại.

Không có token hay link nào nằm trong file này: tất cả lấy từ biến môi trường (GitHub Secrets).
"""
import argparse
import json
import os
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone

from PIL import Image, ImageDraw, ImageFont

W, H = 1668, 2388
M = 104                      # lề trái/phải
CW = W - 2 * M
VN = timezone(timedelta(hours=7))
DEN, XAM_DAM, XAM, XAM_NHAT, TRANG = 0, 85, 140, 200, 255
THU = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]
THU_DAY_DU = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]

# ---------- Phông chữ: SF Pro (biến thể), dự phòng Noto/DejaVu trên Linux ----------
SF = "/System/Library/Fonts/SFNS.ttf"
NANG = {"regular": 400, "medium": 510, "semibold": 590, "bold": 700}
DU_PHONG = {
    False: ["/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"],
    True: ["/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
}
_bo_nho = {}


def phong(kieu, co):
    k = (kieu, co)
    if k not in _bo_nho:
        inter = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Inter.ttf")
        if os.path.exists(SF) and not os.environ.get("DUNG_INTER"):
            f = ImageFont.truetype(SF, co)
            # trục: Width, Optical Size, GRAD, Weight
            f.set_variation_by_axes([100, max(17, min(96, co / 1.5)), 400, NANG[kieu]])
        elif os.path.exists(inter):
            # Máy Ubuntu của GitHub không có SF Pro → dùng Inter (giấy phép OFL, fonts/OFL.txt)
            f = ImageFont.truetype(inter, co)
            f.set_variation_by_axes([max(14, min(32, co / 3)), NANG[kieu]])  # trục: Optical size, Weight
        else:
            dam = kieu in ("semibold", "bold")
            f = ImageFont.truetype(next(p for p in DU_PHONG[dam] if os.path.exists(p)), co)
        _bo_nho[k] = f
    return _bo_nho[k]


# ---------- Tiện ích ----------
def doc_gio(s):
    if not s:
        return None
    s = s.replace("Z", "+00:00")
    if len(s) >= 5 and s[-5] in "+-" and s[-3] != ":":   # +0700 -> +07:00
        s = s[:-2] + ":" + s[-2:]
    return datetime.fromisoformat(s).astimezone(VN)


def rong(d, chu, f):
    return d.textlength(chu, font=f)


def viet_phai(d, x_phai, y, chu, f, mau=DEN):
    d.text((x_phai - rong(d, chu, f), y), chu, font=f, fill=mau)


def cat_chu(d, chu, f, toi_da):
    if rong(d, chu, f) <= toi_da:
        return chu
    while chu and rong(d, chu + "…", f) > toi_da:
        chu = chu[:-1]
    return chu.rstrip() + "…"


def so_phan_tram(x):
    return "—" if x is None else f"{round(x):d}%"


def tien(v):
    """723K, 3,66tr, 14,5tr, 120tr (giống ảnh tham chiếu)."""
    if v is None:
        return "—"
    v = round(v)
    if abs(v) < 1_000_000:
        return f"{round(v / 1000):d}K"
    tr = v / 1_000_000
    s = f"{tr:.2f}" if tr < 10 else f"{tr:.1f}" if tr < 100 else f"{tr:.0f}"
    return s.replace(".", ",") + "tr"


def con_lai(td):
    phut = max(0, int(td.total_seconds() // 60))
    ngay, phut = divmod(phut, 1440)
    gio, phut = divmod(phut, 60)
    if ngay:
        return f"{ngay} ngày {gio} giờ"
    if gio:
        return f"{gio} giờ" + (f" {phut} phút" if phut else "")
    return f"{phut} phút"


def thanh(d, x, y, w, h, ti_le, ti_le_xam=None, vien=5):
    """Thanh bo tròn viền đen: phần xám (thời gian đã trôi), phần đen (đã dùng)."""
    r = h // 2
    d.rounded_rectangle([x, y, x + w, y + h], r, fill=TRANG)
    if ti_le_xam:
        d.rounded_rectangle([x, y, x + max(h, int(w * min(1, ti_le_xam))), y + h], r, fill=XAM_NHAT + 25)
    if ti_le:
        d.rounded_rectangle([x, y, x + max(h, int(w * min(1, ti_le))), y + h], r, fill=DEN)
    d.rounded_rectangle([x, y, x + w, y + h], r, outline=DEN, width=vien)


def tieu_de_muc(d, y, trai, phai=""):
    d.text((M, y), trai, font=phong("bold", 50), fill=DEN)
    if phai:
        viet_phai(d, W - M, y + 6, phai, phong("regular", 42), XAM_DAM)
    d.rectangle([M, y + 72, W - M, y + 76], fill=DEN)
    return y + 98


# ---------- Khối 1: đầu trang ----------
def khoi_dau(d, claude_luc):
    d.rounded_rectangle([M, 74, M + 74, 148], 16, fill=DEN)
    cx, cy = M + 37, 111
    for dx, dy in [(0, 1), (1, 0), (0.71, 0.71), (0.71, -0.71)]:
        d.line([cx - 23 * dx, cy - 23 * dy, cx + 23 * dx, cy + 23 * dy], fill=TRANG, width=5)
    d.text((M + 104, 66), "Claude's Tiến Bry", font=phong("bold", 72), fill=DEN)
    phai = "số liệu lúc " + (claude_luc.strftime("%H:%M") if claude_luc else "—")
    viet_phai(d, W - M, 86, phai, phong("regular", 44), XAM_DAM)
    d.rectangle([M, 176, W - M, 182], fill=DEN)


# ---------- Khối 2: mức dùng tuần ----------
def khoi_tuan(d, now, tt):
    y0 = 186
    tuan = tt.get("tuan")
    dat_lai = doc_gio(tt.get("tuan_dat_lai"))
    d.text((M - 8, y0 - 22), so_phan_tram(tuan), font=phong("bold", 290), fill=DEN)

    bat_dau = dat_lai - timedelta(days=7) if dat_lai else None
    troi = ((now - bat_dau) / timedelta(days=7)) if bat_dau else None
    if tuan is None or troi is None:
        trang_thai = "Chưa có số"
    elif tuan >= 90:
        trang_thai = "Sắp hết"
    elif tuan > troi * 100 + 10:
        trang_thai = "Đang nhanh"
    elif tuan < troi * 100 - 10:
        trang_thai = "Thoải mái"
    else:
        trang_thai = "Vừa phải"
    x = 1010
    d.text((x, y0 + 30), "TUẦN NÀY", font=phong("bold", 58), fill=DEN)
    d.text((x, y0 + 102), trang_thai, font=phong("semibold", 56), fill=XAM_DAM)
    if dat_lai:
        d.text((x, y0 + 170), f"đặt lại {THU[dat_lai.weekday()]} {dat_lai:%H:%M}", font=phong("regular", 48), fill=DEN)
        d.text((x, y0 + 226), "còn " + con_lai(dat_lai - now), font=phong("regular", 48), fill=DEN)

    yb, hb = 496, 80
    thanh(d, M, yb, CW, hb, (tuan or 0) / 100, troi, vien=7)
    yl = yb + hb + 10
    if bat_dau:
        for i in range(1, 7):
            xv = M + CW * i / 7
            mau = TRANG if (tuan or 0) / 100 > i / 7 + 0.01 else XAM
            d.line([xv, yb + 24, xv, yb + hb - 24], fill=mau, width=4)
        f, fb = phong("regular", 40), phong("semibold", 42)
        for i in range(7):
            ngay = (bat_dau + timedelta(days=i)).date()
            nhan = THU[ngay.weekday()]
            xc = M + CW * (i + 0.5) / 7
            if ngay == now.date():
                nhan = "▲ " + nhan
                d.text((xc - rong(d, nhan, fb) / 2, yl), nhan, font=fb, fill=DEN)
            else:
                d.text((xc - rong(d, nhan, f) / 2, yl + 2), nhan, font=f, fill=XAM_DAM)
        if tuan is not None and dat_lai:
            ngay_con = max((dat_lai - now) / timedelta(days=1), 0.01)
            dong = f"Còn {100 - round(tuan)}% · {con_lai(dat_lai - now)}"
            dong += f" → ~{round((100 - tuan) / ngay_con)}%/ngày" if ngay_con >= 1 else " nữa là đặt lại"
            d.text((M, yl + 66), dong, font=phong("regular", 44), fill=DEN)
            viet_phai(d, W - M, yl + 74, "xám = thời gian đã trôi", phong("regular", 36), XAM)
    return yl + 136


# ---------- Khối 3: thanh nhỏ ----------
def khoi_phu(d, y, now, tt, job=None):
    """Trái: phiên 5 giờ. Phải: job brand chưa trả (từ Sheet Booking qua Apps Script)."""
    khe = 70
    w = (CW - khe) / 2
    # --- Phiên 5 giờ ---
    x = M
    pt, dl = tt.get("phien_5h"), doc_gio(tt.get("phien_5h_dat_lai"))
    d.text((x, y + 8), "Phiên 5 giờ", font=phong("medium", 48), fill=DEN)
    viet_phai(d, x + w, y - 12, so_phan_tram(pt), phong("bold", 76), DEN)
    thanh(d, x, y + 84, w, 38, (pt or 0) / 100, vien=5)
    if pt is None:
        ghi = "chưa có số"
    elif dl:
        ghi = f"đặt lại {dl:%H:%M}" if dl.date() == now.date() else f"đặt lại {THU[dl.weekday()]} {dl:%H:%M}"
    else:
        ghi = ""
    d.text((x, y + 136), ghi, font=phong("regular", 36), fill=XAM)
    # --- Job brand ---
    x = M + w + khe
    d.text((x, y + 8), "Job brand", font=phong("medium", 48), fill=DEN)
    if not job:
        viet_phai(d, x + w, y - 12, "—", phong("bold", 76), DEN)
        thanh(d, x, y + 84, w, 38, 0, vien=5)
        d.text((x, y + 136), "chưa đọc được Sheet Booking", font=phong("regular", 36), fill=XAM)
    else:
        con = job.get("chua_tra") or 0
        so = phong("bold", 76)
        nho = phong("regular", 36)
        chu_con = "chưa trả"
        rs = rong(d, str(con), so)
        viet_phai(d, x + w, y - 12, str(con), so, DEN)
        viet_phai(d, x + w - rs - 14, y + 26, chu_con, nho, XAM_DAM)
        tong, xong = job.get("tong_thang") or 0, job.get("da_tra_thang") or 0
        thanh(d, x, y + 84, w, 38, xong / tong if tong else 0, vien=5)
        g = job.get("gan_nhat")
        if g:
            han = date.fromisoformat(g["han"])
            tre = (now.date() - han).days
            ten = g.get("san_pham") or g.get("brand") or "job"
            if tre > 0:
                dau, f, mau = f"QUÁ HẠN {tre} ngày · ", phong("bold", 36), DEN
            elif tre == 0:
                dau, f, mau = "HẠN HÔM NAY · ", phong("bold", 36), DEN
            else:
                dau, f, mau = f"hạn {THU[han.weekday()]} {han:%d/%m} · ", nho, XAM_DAM
            # cắt tên sản phẩm cho vừa ô
            while ten and rong(d, dau + ten, f) > w:
                ten = ten[:-2].rstrip() + "…" if len(ten) > 2 else ""
                ten = ten.replace("……", "…")
            d.text((x, y + 136), dau + ten, font=f, fill=mau)
        else:
            d.text((x, y + 136), f"tháng này đã trả {xong}/{tong}", font=nho, fill=XAM)
    y += 186
    d.rectangle([M, y, W - M, y + 2], fill=XAM_NHAT)
    return y + 26


# ---------- Khối 4: dòng tiền online ----------
def khoi_dong_tien(d, y, dt_):
    den = dt_.get("den_ngay") if dt_ else None
    phai = f"tới {den[8:10]}/{den[5:7]}" if den else "chưa có số"
    y = tieu_de_muc(d, y, "DÒNG TIỀN ONLINE", phai)
    if not dt_:
        d.text((M, y), "Chưa có số liệu hoa hồng.", font=phong("regular", 44), fill=XAM_DAM)
        return y + 80
    cot = [("hom_qua", f"Hôm qua {den[8:10]}/{den[5:7]}"), ("bay_ngay", "7 ngày"), ("thang_nay", "Tháng này")]
    khe = 56
    w = (CW - 2 * khe) / 3
    for i, (k, nhan) in enumerate(cot):
        v = dt_.get(k) or {}
        x = M + i * (w + khe)
        if i:
            d.line([x - khe / 2, y + 6, x - khe / 2, y + 380], fill=XAM_NHAT, width=2)
        d.text((x, y), nhan, font=phong("regular", 42), fill=XAM_DAM)
        d.text((x - 4, y + 44), tien(v.get("tong")), font=phong("bold", 100), fill=DEN)
        tr, nay = v.get("ky_truoc"), v.get("tong")
        if tr:
            pt = round((nay - tr) / tr * 100)
            d.text((x, y + 162), f"{'▲' if pt >= 0 else '▼'} {abs(pt)}% so kỳ trước", font=phong("semibold", 38), fill=DEN)
        else:
            d.text((x, y + 162), "kỳ trước chưa có số", font=phong("regular", 38), fill=XAM)
        # thanh chồng: đen Shopee, xám TikTok
        yb, hb = y + 220, 28
        tong = (v.get("shopee") or 0) + (v.get("tiktok") or 0)
        d.rounded_rectangle([x, yb, x + w, yb + hb], hb // 2, fill=XAM_NHAT if tong else 235)
        if tong and v.get("shopee"):
            d.rounded_rectangle([x, yb, x + max(hb, w * v["shopee"] / tong), yb + hb], hb // 2, fill=DEN)
        for j, (ten, gt, mau) in enumerate([("Shopee", v.get("shopee"), DEN), ("TikTok", v.get("tiktok"), XAM_NHAT)]):
            yy = y + 266 + j * 58
            d.rounded_rectangle([x, yy + 13, x + 28, yy + 41], 6, fill=mau, outline=DEN, width=2)
            d.text((x + 44, yy), ten, font=phong("regular", 44), fill=DEN)
            viet_phai(d, x + w, yy - 2, tien(gt), phong("bold", 46), DEN)
    y += 392
    tt_den = dt_.get("tiktok_den_ngay")
    if tt_den and tt_den < den:
        d.text((M, y - 6), f"TikTok mới có số đến {tt_den[8:10]}/{tt_den[5:7]} (cập nhật khi Sếp gửi file đơn)",
               font=phong("regular", 34), fill=XAM)
        y += 44
    return y + 20


# ---------- Khối 5: lịch ----------
def dong_su_kien(d, y, ev, noi_bat):
    hop_w, hop_h = 300, 70
    gio = ev.get("gio") or ""
    f_gio = phong("semibold", 40)
    if noi_bat:
        d.rounded_rectangle([M, y, M + hop_w, y + hop_h], 35, fill=DEN)
    else:
        d.rounded_rectangle([M, y, M + hop_w, y + hop_h], 35, outline=DEN, width=4)
    d.text((M + (hop_w - rong(d, gio, f_gio)) / 2, y + 12), gio, font=f_gio, fill=TRANG if noi_bat else DEN)
    xt = M + hop_w + 32
    ft = phong("semibold" if noi_bat else "regular", 46)
    d.text((xt, y + 8), cat_chu(d, ev.get("tieu_de", ""), ft, W - M - xt), font=ft, fill=DEN)
    return y + hop_h + 22


def khoi_lich(d, y, now, lich, y_toi_da):
    y = tieu_de_muc(d, y, "LỊCH HÔM NAY", f"{THU_DAY_DU[now.weekday()]} {now:%d/%m}")
    ds = (lich or {}).get("hom_nay") or []
    con = [e for e in ds if e.get("ca_ngay") or doc_gio(e["ket_thuc"]) > now]
    da_xong = len(ds) - len(con)
    if not ds:
        d.text((M, y), "Không có lịch. Ngày rảnh.", font=phong("regular", 44), fill=XAM_DAM)
        y += 80
    elif not con:
        d.text((M, y), f"Đã xong cả {len(ds)} lịch hôm nay.", font=phong("regular", 44), fill=XAM_DAM)
        y += 80
    else:
        da_to = False
        for i, e in enumerate(con):
            if y + 92 + (60 if i < len(con) - 1 else 0) > y_toi_da:
                d.text((M, y), f"+ {len(con) - i} lịch nữa", font=phong("regular", 40), fill=XAM_DAM)
                y += 64
                break
            nb = not da_to and not e.get("ca_ngay")
            da_to = da_to or nb
            y = dong_su_kien(d, y, e, nb)
    mai = (lich or {}).get("ngay_mai") or []
    trai = "Ngày mai"
    fm = phong("semibold", 42)
    d.text((M, y + 4), trai, font=fm, fill=DEN)
    xt = M + rong(d, trai, fm) + 30
    if mai:
        tom = " · ".join(("Cả ngày" if e.get("ca_ngay") else e["gio"].split("–")[0]) + " " + e["tieu_de"] for e in mai)
    else:
        tom = "chưa có lịch"
    toi_da = W - M - xt
    if da_xong:
        fp = phong("regular", 38)
        ghi = f"đã xong {da_xong}"
        viet_phai(d, W - M, y + 8, ghi, fp, XAM)
        toi_da -= rong(d, ghi, fp) + 30
    d.text((xt, y + 6), cat_chu(d, tom, phong("regular", 42), toi_da), font=phong("regular", 42), fill=XAM_DAM)
    return y + 84


# ---------- Khối 6: việc ----------
def khoi_viec(d, y, now, viec, y_toi_da):
    viec = [v for v in (viec or []) if not v.get("la_viec_con")]
    y = tieu_de_muc(d, y, "VIỆC CẦN LÀM", f"{len(viec)} việc chưa xong" if viec else "")
    if not viec:
        d.text((M, y), "Không còn việc nào. Tuyệt!", font=phong("regular", 44), fill=XAM_DAM)
        return y + 80
    hom = now.date()
    for i, v in enumerate(viec):
        con_nua = i < len(viec) - 1
        if y + 64 + (60 if con_nua else 0) > y_toi_da:
            d.text((M, y), f"+ {len(viec) - i} việc nữa", font=phong("regular", 40), fill=XAM_DAM)
            return y + 64
        han_txt, gap = "", False
        if v.get("han"):
            lech = (date.fromisoformat(v["han"]) - hom).days
            if lech < 0:
                han_txt, gap = f"quá hạn {-lech} ngày", True
            elif lech == 0:
                han_txt, gap = "hôm nay", True
            elif lech == 1:
                han_txt = "mai"
            else:
                han_txt = f"{v['han'][8:10]}/{v['han'][5:7]}"
        d.rounded_rectangle([M, y + 8, M + 46, y + 54], 8, outline=DEN, width=5)
        xt = M + 76
        fh = phong("semibold", 38)
        w_han = rong(d, han_txt, fh) + 40 if han_txt else 0
        ft = phong("regular", 46)
        d.text((xt, y + 2), cat_chu(d, v["tieu_de"], ft, W - M - xt - w_han - 20), font=ft, fill=DEN)
        if han_txt:
            if gap:
                d.rounded_rectangle([W - M - w_han, y + 2, W - M, y + 60], 29, fill=DEN)
                d.text((W - M - w_han + 20, y + 9), han_txt, font=fh, fill=TRANG)
            else:
                viet_phai(d, W - M, y + 9, han_txt, fh, XAM_DAM)
        y += 76
    return y


def khoi_cuoi(d, now, claude_luc):
    y = H - 104
    d.rectangle([M, y - 26, W - M, y - 24], fill=XAM_NHAT)
    d.text((M, y), f"{THU_DAY_DU[now.weekday()]} {now:%d/%m} · Cập nhật {now:%H:%M}", font=phong("regular", 40), fill=XAM_DAM)
    if claude_luc and now - claude_luc > timedelta(minutes=90):
        viet_phai(d, W - M, y, f"Số Claude cũ: lúc {claude_luc:%H:%M %d/%m}", phong("semibold", 40), DEN)


# ---------- Vẽ ----------
def ve(du_lieu, now=None):
    now = now or datetime.now(VN)
    img = Image.new("L", (W, H), TRANG)
    d = ImageDraw.Draw(img)
    claude = du_lieu.get("claude") or {}
    tt = claude.get("tom_tat") or {}
    claude_luc = doc_gio(claude.get("luc"))

    khoi_dau(d, claude_luc)
    y = khoi_tuan(d, now, tt)
    y = khoi_phu(d, y, now, tt, du_lieu.get("job"))
    y = khoi_dong_tien(d, y, du_lieu.get("dong_tien"))
    day = H - 140
    y = khoi_lich(d, y, now, du_lieu.get("lich"), y + int((day - y) * 0.52))
    khoi_viec(d, y + 12, now, du_lieu.get("viec"), day)
    khoi_cuoi(d, now, claude_luc)
    return img


def lay_tu_apps_script():
    url, tok = os.environ.get("APPS_SCRIPT_URL"), os.environ.get("APPS_SCRIPT_TOKEN")
    if not url or not tok:
        sys.exit("Thiếu APPS_SCRIPT_URL hoặc APPS_SCRIPT_TOKEN (đặt trong GitHub Secrets)")
    with urllib.request.urlopen(f"{url}?token={tok}", timeout=90) as r:
        d = json.loads(r.read().decode())
    if not d.get("ok"):
        sys.exit("Apps Script báo lỗi: " + str(d.get("loi")))
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mau", action="store_true", help="dùng du-lieu-mau.json")
    ap.add_argument("--vao", help="file JSON đầu vào")
    ap.add_argument("--ra", default="out/dashboard.png")
    ap.add_argument("--luc", help="giả lập giờ hiện tại, ví dụ 2026-12-15T20:46:00+07:00")
    a = ap.parse_args()
    if a.mau or a.vao:
        p = a.vao or os.path.join(os.path.dirname(os.path.abspath(__file__)), "du-lieu-mau.json")
        du_lieu = json.load(open(p, encoding="utf-8"))
    else:
        du_lieu = lay_tu_apps_script()
    img = ve(du_lieu, doc_gio(a.luc) if a.luc else None)
    os.makedirs(os.path.dirname(a.ra) or ".", exist_ok=True)
    img.save(a.ra, optimize=True)
    print("Đã vẽ", a.ra, img.size)


if __name__ == "__main__":
    main()
