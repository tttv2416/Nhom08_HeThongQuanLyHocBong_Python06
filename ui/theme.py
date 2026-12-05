"""Module ui/theme.py
Bảng màu, font, khoảng cách và tiện ích dùng chung cho giao diện sinh viên.
Phong cách: pastel tím lavender + hồng phấn, bo tròn, nhìn nhẹ nhàng và dễ thương.
Giữ nguyên tên các hằng số cũ để các module khác không cần sửa.
"""

import tkinter as tk

# ---- Font ----
# Windows: "Segoe UI". macOS: "SF Pro Text" hoặc "Helvetica". Linux: "Ubuntu" hoặc "DejaVu Sans".
FONT_HO = "Segoe UI"
FONT = (FONT_HO, 10)
FONT_DAM = (FONT_HO, 10, "bold")
FONT_NHO = (FONT_HO, 9)
FONT_DAM_NHO = (FONT_HO, 9, "bold")
FONT_NHAN_NHO = (FONT_HO, 8, "bold")        # nhãn viết hoa nhỏ (caption)
FONT_TIEU_DE_THE = (FONT_HO, 12, "bold")    # tiêu đề trong thẻ
FONT_TIEU_DE = (FONT_HO, 18, "bold")        # tiêu đề cửa sổ
FONT_SO_LON = (FONT_HO, 20, "bold")         # số liệu KPI

# ---- Nền và thẻ ----
MAU_NEN = "#FAF7FF"
MAU_THE = "#FFFFFF"
MAU_VIEN = "#E9E1F7"
MAU_DONG_LE = "#FCFAFF"
MAU_CHON = "#EFE6FF"

# ---- Chữ ----
MAU_CHU = "#2E2547"
MAU_CHU_PHU = "#7A7194"

# ---- Điểm nhấn ----
MAU_CHINH = "#7F56E8"
MAU_CHINH_DAM = "#6B41D6"
MAU_CHINH_NHAT = "#CDBBFF"
MAU_NGUY_HIEM = "#F43F5E"
MAU_NGUY_HIEM_DAM = "#DB2B4A"
MAU_THANH_CONG = "#10A37F"
MAU_CANH_BAO = "#E07A1F"

# ---- Header (vẫn tối để chữ sáng đọc rõ) ----
MAU_HEADER = "#4B3F72"
MAU_HEADER_PHU = "#CFC6EA"

# ---- Màu pastel dễ thương (dùng cho thanh bên, đăng nhập, đăng ký) ----
MAU_HONG = "#FF8FB8"
MAU_HONG_NHAT = "#FFE6F0"
MAU_TIM_NHAT = "#F3ECFF"
MAU_BEN_NEN = "#F6F0FF"        # nền thanh bên trái
MAU_BEN_CHU = "#5B4E85"        # chữ menu thanh bên
MAU_BEN_HOVER = "#EADFFF"
MAU_MINT = "#7ADBC0"
MAU_VANG = "#FFD27A"
MAU_XANH_TROI = "#8CC8FF"
MAU_DAO = "#FFB4A2"
# Mỗi mục menu một màu chấm tròn cho vui mắt
MAU_CHAM_MENU = (MAU_HONG, MAU_XANH_TROI, MAU_MINT, MAU_VANG, MAU_DAO, "#B79CFF")

KHOANG = 8

# Màu theo mức học lực (dùng cho huy hiệu, biểu đồ, chú thích)
MAU_HOC_LUC = {
    "Xuất sắc": "#059669",
    "Giỏi": "#2563EB",
    "Khá": "#D97706",
    "Trung bình": "#EA580C",
    "Yếu": "#DC2626",
}


def tao_the(master):
    """Thẻ trắng có viền mảnh, dùng thay cho LabelFrame cũ."""
    return tk.Frame(master, bg=MAU_THE, highlightbackground=MAU_VIEN,
                    highlightthickness=1, bd=0)


def kich_thuoc_canvas(canvas):
    """(rộng, cao) thực tế của Canvas; nếu chưa hiển thị thì dùng kích thước đã cấu hình."""
    rong, cao = canvas.winfo_width(), canvas.winfo_height()
    # cget("width") có thể trả về "10c" (đơn vị cm, mặc định của Canvas) nên không dùng int() trực tiếp;
    # winfo_reqwidth/reqheight luôn trả về số pixel.
    if rong <= 1:
        rong = canvas.winfo_reqwidth()
    if cao <= 1:
        cao = canvas.winfo_reqheight()
    return rong, cao