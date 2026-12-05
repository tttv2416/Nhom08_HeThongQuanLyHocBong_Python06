"""Module ui/tien_ich.py - hàm dùng chung cho các trang giao diện."""

import os
import tkinter as tk
from tkinter import messagebox, ttk

from services.luu_minh_chung import mo_tep_minh_chung
from services.luu_tru_json import LoiFileError

LOI_NGHIEP_VU = (ValueError, PermissionError, LoiFileError)  # PermissionError gồm LoiPhanQuyen


def thuc_hien(parent, ham, *args, **kwargs):
    """Gọi ham; lỗi nghiệp vụ/quyền/file được báo bằng hộp thoại. Trả về (thanh_cong, ket_qua)."""
    try:
        return True, ham(*args, **kwargs)
    except LOI_NGHIEP_VU as e:
        messagebox.showwarning("Không thực hiện được", str(e), parent=parent)
        return False, None


def tao_bang(khung, cot, chieu_cao=10):
    """Tạo Treeview + thanh cuộn trong `khung`. cot: ((khóa, nhãn, độ rộng), ...)."""
    khung.columnconfigure(0, weight=1)
    khung.rowconfigure(0, weight=1)
    bang = ttk.Treeview(khung, columns=[c[0] for c in cot], show="headings",
                        height=chieu_cao, selectmode="browse")
    for khoa, nhan, rong in cot:
        bang.heading(khoa, text=nhan)
        bang.column(khoa, width=rong, minwidth=40, anchor="w")
    thanh_cuon = ttk.Scrollbar(khung, orient="vertical", command=bang.yview)
    bang.configure(yscrollcommand=thanh_cuon.set)
    bang.grid(row=0, column=0, sticky="nsew")
    thanh_cuon.grid(row=0, column=1, sticky="ns")
    return bang


def tao_danh_sach_tep(parent, tep_minh_chung, bg, fg, fg_phu, font, font_nho):
    """Khung liệt kê tệp/hình minh chứng đã đính kèm, mỗi tệp có nút Mở (pack vào parent)."""
    khung = tk.Frame(parent, bg=bg)
    khung.pack(fill="x", pady=6)
    tk.Label(khung, text="Tệp / hình ảnh đính kèm", bg=bg, fg=fg_phu, font=font_nho,
             anchor="w").pack(fill="x", pady=(0, 5))
    if not tep_minh_chung:
        tk.Label(khung, text="Không có tệp đính kèm.", bg=bg, fg=fg, font=font,
                 anchor="w").pack(fill="x")
        return khung

    def mo(duong_dan):
        thuc_hien(khung, mo_tep_minh_chung, duong_dan)

    for duong_dan in tep_minh_chung:
        dong = tk.Frame(khung, bg=bg)
        dong.pack(fill="x", pady=1)
        tk.Label(dong, text=os.path.basename(duong_dan), bg=bg, fg=fg, font=font,
                 anchor="w").pack(side="left", fill="x", expand=True)
        ttk.Button(dong, text="Mở",
                   command=lambda d=duong_dan: mo(d)).pack(side="right")
    return khung


def dong_dang_chon(bang):
    chon = bang.selection()
    return chon[0] if chon else None


def so_thuc(chuoi, ten):
    try:
        return float(str(chuoi).strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"{ten} phải là một số.") from None