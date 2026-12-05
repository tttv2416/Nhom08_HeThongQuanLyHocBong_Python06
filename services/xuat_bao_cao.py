"""Module services/xuat_bao_cao.py
Xuất báo cáo thống kê xét duyệt học bổng ra Excel (.xlsx) và PDF.

- Excel dùng openpyxl: nhiều sheet, có công thức tổng/tỷ lệ, biểu đồ gốc của Excel.
- PDF dùng reportlab: khổ A4 ngang, font Unicode để hiển thị đủ tiếng Việt.

Thư viện cần cài:  pip install openpyxl reportlab
Quyền: nếu truyền tai_khoan thì kiểm tra quyền "xuat_ket_qua" ngay tại service.
"""

import os
import tempfile
from datetime import datetime

from models.ho_so_hoc_bong import HoSoHocBong as HS
from services.phan_quyen import yeu_cau_quyen

MAU_CHINH = "4F46E5"      # indigo, cùng tông với giao diện
MAU_NHAT = "E0E7FF"
MAU_DONG_LE = "F8FAFC"
MAU_VIEN = "CBD5E1"
# Màu theo trạng thái hồ sơ (dùng cho biểu đồ)
MAU_TRANG_THAI = {
    HS.CHO_XET: "94A3B8", HS.KHONG_DAT: "E11D48", HS.DE_XUAT: "4F46E5",
    HS.DU_BI: "D97706", HS.DA_DUYET: "059669", HS.TU_CHOI: "7C2D12",
}


class LoiXuatBaoCao(Exception):
    """Lỗi khi xuất báo cáo (thiếu thư viện, không ghi được file...)."""


def _nguoi_lap(tai_khoan):
    if tai_khoan is None:
        return ""
    return getattr(tai_khoan, "ho_ten", "") or getattr(tai_khoan, "ten_dang_nhap", "")


def _chuan_bi(duong_dan, duoi, tai_khoan):
    if tai_khoan is not None:
        yeu_cau_quyen(tai_khoan, "xuat_ket_qua")
    duong_dan = str(duong_dan or "").strip()
    if not duong_dan:
        raise LoiXuatBaoCao("Chưa chọn nơi lưu file.")
    if not duong_dan.lower().endswith(duoi):
        duong_dan += duoi
    thu_muc = os.path.dirname(os.path.abspath(duong_dan))
    if not os.path.isdir(thu_muc):
        raise LoiXuatBaoCao(f"Thư mục không tồn tại: {thu_muc}")
    return duong_dan


def _ghi_an_toan(duong_dan, ghi_vao_file_tam):
    """Ghi ra file tạm cùng thư mục rồi đổi tên, để lỗi giữa chừng không làm hỏng file cũ."""
    thu_muc = os.path.dirname(os.path.abspath(duong_dan))
    try:
        fd, tam = tempfile.mkstemp(suffix=".tmp", dir=thu_muc)
        os.close(fd)
    except OSError as e:
        raise LoiXuatBaoCao(f"Không có quyền ghi vào thư mục: {e}") from e
    try:
        ghi_vao_file_tam(tam)
        os.replace(tam, duong_dan)
    except PermissionError as e:
        raise LoiXuatBaoCao(
            "Không ghi được file. Nếu file đang mở bằng Excel/PDF reader, hãy đóng lại rồi thử lại."
        ) from e
    except OSError as e:
        raise LoiXuatBaoCao(f"Lỗi ghi file: {e}") from e
    finally:
        if os.path.exists(tam):
            try:
                os.remove(tam)
            except OSError:
                pass


def _ghi_nhat_ky(nhat_ky, tai_khoan, hanh_dong, duong_dan):
    if nhat_ky is not None and tai_khoan is not None:
        nhat_ky.ghi(tai_khoan.ten_dang_nhap, hanh_dong, "-", os.path.basename(duong_dan))


def _tien(x):
    return f"{x:,.0f}"


def _so(x, n=2):
    return "" if x is None else f"{x:.{n}f}"


# ======================================================================
#                               EXCEL
# ======================================================================
def xuat_excel(bc, duong_dan, tai_khoan=None, nhat_ky=None):
    """Xuất báo cáo ra file .xlsx. Trả về đường dẫn đã ghi."""
    try:
        from openpyxl import Workbook
    except ImportError as e:
        raise LoiXuatBaoCao("Chưa cài openpyxl. Chạy: pip install openpyxl") from e
    duong_dan = _chuan_bi(duong_dan, ".xlsx", tai_khoan)
    wb = Workbook()
    nguoi = _nguoi_lap(tai_khoan)
    _sheet_tong_quan(wb.active, bc, nguoi)
    _sheet_theo_hoc_bong(wb.create_sheet("Theo học bổng"), bc)
    _sheet_danh_sach(wb.create_sheet("Trúng tuyển"), bc, bc.trung_tuyen,
                     "DANH SÁCH SINH VIÊN TRÚNG TUYỂN (Hội đồng đã duyệt)", co_trang_thai=False)
    _sheet_danh_sach(wb.create_sheet("Chờ hội đồng duyệt"), bc, bc.cho_duyet,
                     "HỒ SƠ ĐANG CHỜ HỘI ĐỒNG (Đề xuất / Dự bị)", co_trang_thai=True)
    _sheet_ho_so(wb.create_sheet("Hồ sơ chi tiết"), bc)
    _sheet_phan_tich(wb.create_sheet("Phân tích"), bc)
    _ghi_an_toan(duong_dan, wb.save)
    _ghi_nhat_ky(nhat_ky, tai_khoan, "XUAT_EXCEL", duong_dan)
    return duong_dan


def _kieu():
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    canh = Side(style="thin", color=MAU_VIEN)
    return {
        "tieu_de": Font(name="Arial", size=16, bold=True, color=MAU_CHINH),
        "phu": Font(name="Arial", size=10, color="475569"),
        "dau_cot": Font(name="Arial", size=10, bold=True, color="FFFFFF"),
        "nen_dau": PatternFill("solid", fgColor=MAU_CHINH),
        "chu": Font(name="Arial", size=10),
        "dam": Font(name="Arial", size=10, bold=True),
        "nen_tong": PatternFill("solid", fgColor=MAU_NHAT),
        "nen_le": PatternFill("solid", fgColor=MAU_DONG_LE),
        "vien": Border(left=canh, right=canh, top=canh, bottom=canh),
        "giua": Alignment(horizontal="center", vertical="center", wrap_text=True),
        "trai": Alignment(horizontal="left", vertical="center", wrap_text=True),
        "phai": Alignment(horizontal="right", vertical="center"),
        "muc": Font(name="Arial", size=12, bold=True, color="0F172A"),
    }


def _dau_trang(ws, bc, tieu_de, so_cot, nguoi=""):
    k = _kieu()
    ws["A1"] = tieu_de
    ws["A1"].font = k["tieu_de"]
    ws["A2"] = f"Phạm vi: {bc.pham_vi}"
    ws["A3"] = f"Ngày lập: {bc.thoi_diem_lap()}" + (f"  |  Người lập: {nguoi}" if nguoi else "")
    for o in ("A2", "A3"):
        ws[o].font = k["phu"]
    ws.sheet_view.showGridLines = False
    return 5   # dòng bắt đầu nội dung


def _bang(ws, hang, cot0, tieu_de_cot, dong, dinh_dang=None, canh=None, tong=None):
    """Vẽ bảng có tiêu đề, kẻ viền, dòng xen kẽ. dong: list[list]; tong: list (dòng tổng, có thể là công thức).
    dinh_dang / canh: dict {chỉ số cột: định dạng / 'giua'|'trai'|'phai'}. Trả về dòng kế tiếp sau bảng."""
    k = _kieu()
    dinh_dang = dinh_dang or {}
    canh = canh or {}
    for j, ten in enumerate(tieu_de_cot):
        c = ws.cell(row=hang, column=cot0 + j, value=ten)
        c.font, c.fill, c.alignment, c.border = k["dau_cot"], k["nen_dau"], k["giua"], k["vien"]
    ws.row_dimensions[hang].height = 32
    r = hang + 1
    if not dong:
        c = ws.cell(row=r, column=cot0, value="Chưa có dữ liệu")
        c.font = k["phu"]
        return r + 2
    for i, d in enumerate(dong):
        for j, v in enumerate(d):
            c = ws.cell(row=r, column=cot0 + j, value=v)
            c.font, c.border = k["chu"], k["vien"]
            if i % 2 == 1:
                c.fill = k["nen_le"]
            if j in dinh_dang:
                c.number_format = dinh_dang[j]
            c.alignment = k[canh.get(j, "trai")]
        r += 1
    if tong:
        for j, v in enumerate(tong):
            c = ws.cell(row=r, column=cot0 + j, value=v)
            c.font, c.fill, c.border = k["dam"], k["nen_tong"], k["vien"]
            if j in dinh_dang:
                c.number_format = dinh_dang[j]
            c.alignment = k[canh.get(j, "trai")]
        r += 1
    return r + 1


def _do_rong(ws, rong):
    from openpyxl.utils import get_column_letter
    for i, w in enumerate(rong, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def _in_ngang(ws):
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


# ---------------- Sheet 1: Tổng quan ----------------
def _sheet_tong_quan(ws, bc, nguoi):
    from openpyxl.chart import PieChart, Reference
    from openpyxl.chart.series import DataPoint
    ws.title = "Tổng quan"
    k = _kieu()
    r = _dau_trang(ws, bc, "BÁO CÁO THỐNG KÊ XÉT DUYỆT HỌC BỔNG", 6, nguoi)
    t = bc.tong_quan

    ws.cell(row=r, column=1, value="1. Chỉ số chính").font = k["muc"]
    kpi = [
        ("Số học bổng trong phạm vi", t["so_hoc_bong"]),
        ("Tổng số suất", t["tong_suat"]),
        ("Tổng số hồ sơ", t["tong_ho_so"]),
        ("Số sinh viên đã nộp hồ sơ", t["so_sinh_vien_nop"]),
        ("Số suất đã cấp (Đã duyệt)", t[HS.DA_DUYET]),
        ("Số suất còn lại", t["suat_con_lai"]),
        ("Tỷ lệ lấp đầy suất", t["ty_le_lap_day"]),
        ("Kinh phí tối đa (VNĐ)", t["kinh_phi_toi_da"]),
        ("Kinh phí đã duyệt (VNĐ)", t["kinh_phi_da_duyet"]),
        ("Điểm xét trung bình (/100)", t["diem_tb"] if t["diem_tb"] is not None else "Chưa có"),
    ]
    dd = {1: "#,##0"}
    hang_kpi = r + 1
    r = _bang(ws, hang_kpi, 1, ["Chỉ số", "Giá trị"], [list(x) for x in kpi], dd,
              {0: "trai", 1: "phai"})
    ws.cell(row=hang_kpi + 7, column=2).number_format = "0.0%"      # tỷ lệ lấp đầy
    ws.cell(row=hang_kpi + 10, column=2).number_format = "0.00"     # điểm TB

    ws.cell(row=r, column=1, value="2. Tiến độ theo 5 bước của quy trình xét duyệt").font = k["muc"]
    dong = []
    for so, ten, nguoi_pt, so_lieu, ghi in bc.cac_buoc:
        (n1, v1), (n2, v2) = list(so_lieu.items())
        dong.append([f"Bước {so}", ten, nguoi_pt, f"{n1}: {v1}", f"{n2}: {v2}", ghi])
    r = _bang(ws, r + 1, 1, ["Bước", "Nội dung", "Người phụ trách", "Số liệu 1", "Số liệu 2", "Ghi chú"],
              dong, canh={0: "giua"})

    ws.cell(row=r, column=1, value="3. Hồ sơ theo trạng thái").font = k["muc"]
    hang_tt = r + 1
    dong_tt = [[tt, t[tt]] for tt in HS.CAC_TRANG_THAI]
    n = len(dong_tt)
    for i in range(n):   # tỷ lệ = công thức
        dong_tt[i].append(f"=IF($B${hang_tt + n + 1}=0,0,B{hang_tt + 1 + i}/$B${hang_tt + n + 1})")
    tong = ["Tổng", f"=SUM(B{hang_tt + 1}:B{hang_tt + n})", f"=SUM(C{hang_tt + 1}:C{hang_tt + n})"]
    r = _bang(ws, hang_tt, 1, ["Trạng thái", "Số hồ sơ", "Tỷ lệ"], dong_tt,
              {1: "#,##0", 2: "0.0%"}, {1: "phai", 2: "phai"}, tong)

    if t["tong_ho_so"] > 0:
        pie = PieChart()
        pie.title = "Hồ sơ theo trạng thái"
        pie.add_data(Reference(ws, min_col=2, min_row=hang_tt, max_row=hang_tt + n), titles_from_data=True)
        pie.set_categories(Reference(ws, min_col=1, min_row=hang_tt + 1, max_row=hang_tt + n))
        for i, tt in enumerate(HS.CAC_TRANG_THAI):
            pt = DataPoint(idx=i)
            pt.graphicalProperties.solidFill = MAU_TRANG_THAI[tt]
            pie.series[0].dPt.append(pt)
        pie.height, pie.width = 8.5, 12
        ws.add_chart(pie, "E5")

    ws.cell(row=r, column=1,
            value="Ghi chú: 'Đạt điều kiện' = hồ sơ đã qua bước 2 (Đề xuất, Dự bị, Đã duyệt, Từ chối).").font = k["phu"]
    _do_rong(ws, [34, 24, 22, 18, 18, 34])
    _in_ngang(ws)


# ---------------- Sheet 2: Theo học bổng ----------------
def _sheet_theo_hoc_bong(ws, bc):
    from openpyxl.chart import BarChart, Reference
    k = _kieu()
    r0 = _dau_trang(ws, bc, "THỐNG KÊ THEO TỪNG HỌC BỔNG", 22)
    cot = ["Mã HB", "Tên học bổng", "Thời gian nhận hồ sơ", "Trạng thái", "Số suất", "Giá trị/suất (VNĐ)",
           "Tổng hồ sơ", *HS.CAC_TRANG_THAI, "Suất còn lại", "Tỷ lệ lấp đầy", "Kinh phí tối đa (VNĐ)",
           "Kinh phí đã duyệt (VNĐ)", "Điểm xét TB", "Cao nhất", "Thấp nhất",
           "Đang ở bước", "Việc cần làm tiếp"]
    dong = []
    for i, h in enumerate(bc.theo_hoc_bong):
        r = r0 + 1 + i
        dong.append([
            h["ma_hb"], h["ten_hb"], h["thoi_gian"], h["trang_thai_xet"], h["so_suat"], h["gia_tri"],
            f"=SUM(H{r}:M{r})",
            *[h[tt] for tt in HS.CAC_TRANG_THAI],
            f"=MAX(E{r}-L{r},0)", f"=IF(E{r}=0,0,L{r}/E{r})", f"=E{r}*F{r}",
            h["kinh_phi_da_duyet"], h["diem_tb"], h["diem_cao_nhat"], h["diem_thap_nhat"],
            h["buoc_hien_tai"], h["viec_can_lam"],
        ])
    n = len(dong)
    a, b = r0 + 1, r0 + n
    tong = None
    if n:
        rt = r0 + n + 1
        tong = ["Tổng", "", "", "", f"=SUM(E{a}:E{b})", "", f"=SUM(G{a}:G{b})",
                *[f"=SUM({c}{a}:{c}{b})" for c in "HIJKLM"],
                f"=SUM(N{a}:N{b})", f"=IF(E{rt}=0,0,L{rt}/E{rt})", f"=SUM(P{a}:P{b})",
                f"=SUM(Q{a}:Q{b})",
                bc.tong_quan["diem_tb"], "", "", "", ""]
    dd = {4: "#,##0", 5: "#,##0", 6: "#,##0", 14: "0.0%", 15: "#,##0", 16: "#,##0",
          17: "0.00", 18: "0.00", 19: "0.00"}
    for j in range(7, 14):
        dd[j] = "#,##0"
    canh = {0: "giua", 3: "giua", **{j: "phai" for j in list(range(4, 20))}}
    r = _bang(ws, r0, 1, cot, dong, dd, canh, tong)
    ws.freeze_panes = ws.cell(row=r0 + 1, column=3)

    if n:
        ch = BarChart()
        ch.type, ch.grouping, ch.overlap = "col", "stacked", 100
        ch.title = "Hồ sơ theo trạng thái của từng học bổng"
        ch.add_data(Reference(ws, min_col=8, max_col=13, min_row=r0, max_row=b), titles_from_data=True)
        ch.set_categories(Reference(ws, min_col=1, min_row=a, max_row=b))
        for s, tt in zip(ch.series, HS.CAC_TRANG_THAI):
            s.graphicalProperties.solidFill = MAU_TRANG_THAI[tt]
        ch.y_axis.title = "Số hồ sơ"
        ch.y_axis.delete = False
        ch.x_axis.delete = False
        ch.height, ch.width = 9, 20
        ws.add_chart(ch, f"B{r + 1}")
        ws.cell(row=r, column=1, value="Biểu đồ:").font = k["dam"]
    _do_rong(ws, [8, 32, 24, 14, 9, 16, 11, 9, 10, 9, 9, 10, 10, 11, 12, 18, 18, 11, 10, 10, 28, 52])
    _in_ngang(ws)


# ---------------- Sheet 3/4: danh sách ----------------
def _sheet_danh_sach(ws, bc, ds, tieu_de, co_trang_thai):
    r0 = _dau_trang(ws, bc, tieu_de, 14)
    cot = ["STT", "Mã hồ sơ", "Mã SV", "Họ và tên", "Lớp", "Học bổng", "GPA", "ĐRL", "Điểm môn thấp nhất",
           "Điểm xét (/100)", "Hạng"]
    if co_trang_thai:
        cot.append("Trạng thái")
    cot += ["Số tiền (VNĐ)", "Người đề xuất", "Người duyệt", "Minh chứng"]
    dong = []
    for i, d in enumerate(ds, start=1):
        row = [i, d["ma_ho_so"], d["ma_sv"], d["ho_ten"], d["lop"], d["ten_hb"], d["gpa"], d["drl"],
               d["diem_mon"], d["diem_xet"], d["hang"]]
        if co_trang_thai:
            row.append(d["trang_thai"])
        row += [d["gia_tri"], d["nguoi_de_xuat"], d["nguoi_duyet"], d["minh_chung"]]
        dong.append(row)
    cot_tien = 11 + (1 if co_trang_thai else 0)
    dd = {6: "0.00", 7: "0.0", 8: "0.0", 9: "0.00", cot_tien: "#,##0"}
    canh = {0: "giua", 1: "giua", 2: "giua", 4: "giua", 6: "phai", 7: "phai", 8: "phai", 9: "phai",
            10: "giua", cot_tien: "phai"}
    tong = None
    if dong and not co_trang_thai:
        from openpyxl.utils import get_column_letter
        cl = get_column_letter(cot_tien + 1)
        tong = ["Tổng", f"{len(dong)} sinh viên"] + [""] * (cot_tien - 2) + \
               [f"=SUM({cl}{r0 + 1}:{cl}{r0 + len(dong)})", "", "", ""]
        tong = tong[:len(cot)]
    _bang(ws, r0, 1, cot, dong, dd, canh, tong)
    ws.freeze_panes = ws.cell(row=r0 + 1, column=5)
    rong = [6, 11, 13, 26, 11, 30, 7, 7, 12, 12, 7] + ([12] if co_trang_thai else []) + [15, 16, 16, 22]
    _do_rong(ws, rong)
    _in_ngang(ws)


# ---------------- Sheet 5: Hồ sơ chi tiết ----------------
def _sheet_ho_so(ws, bc):
    r0 = _dau_trang(ws, bc, "TOÀN BỘ HỒ SƠ TRONG PHẠM VI BÁO CÁO", 18)
    cot = ["Mã hồ sơ", "Mã SV", "Họ và tên", "Lớp", "Mã HB", "Học bổng", "GPA", "ĐRL", "Điểm môn thấp nhất",
           "Điểm GPA (quy đổi)", "Điểm ĐRL (quy đổi)", "Điểm môn (quy đổi)", "Điểm xét (/100)", "Hạng",
           "Trạng thái", "Người đề xuất", "Người duyệt", "Ghi chú / lý do"]
    dong = [[d["ma_ho_so"], d["ma_sv"], d["ho_ten"], d["lop"], d["ma_hb"], d["ten_hb"], d["gpa"], d["drl"],
             d["diem_mon"], d["d_gpa"], d["d_drl"], d["d_mon"], d["diem_xet"], d["hang"],
             d["trang_thai"], d["nguoi_de_xuat"], d["nguoi_duyet"], d["ghi_chu"]] for d in bc.ho_so]
    dd = {6: "0.00", 7: "0.0", 8: "0.0", 9: "0.00", 10: "0.00", 11: "0.00", 12: "0.00"}
    canh = {0: "giua", 1: "giua", 3: "giua", 4: "giua", 13: "giua", 14: "giua",
            **{j: "phai" for j in range(6, 13)}}
    r = _bang(ws, r0, 1, cot, dong, dd, canh)
    if dong:
        from openpyxl.utils import get_column_letter
        ws.auto_filter.ref = f"A{r0}:{get_column_letter(len(cot))}{r0 + len(dong)}"
    ws.freeze_panes = ws.cell(row=r0 + 1, column=4)
    _do_rong(ws, [11, 13, 26, 11, 8, 30, 7, 7, 12, 11, 11, 11, 12, 7, 12, 16, 16, 70])
    _in_ngang(ws)


# ---------------- Sheet 6: Phân tích ----------------
def _sheet_phan_tich(ws, bc):
    from openpyxl.chart import BarChart, Reference
    k = _kieu()
    r = _dau_trang(ws, bc, "PHÂN TÍCH BỔ SUNG", 4)
    ws.cell(row=r, column=1, value="1. Lý do hồ sơ không đạt điều kiện").font = k["muc"]
    hang = r + 1
    dong = [[ly, n] for ly, n in bc.ly_do_khong_dat]
    r = _bang(ws, hang, 1, ["Lý do", "Số hồ sơ"], dong, {1: "#,##0"}, {1: "phai"},
              [ "Tổng", f"=SUM(B{hang + 1}:B{hang + len(dong)})"] if dong else None)

    ws.cell(row=r, column=1, value="2. Hồ sơ và trúng tuyển theo lớp").font = k["muc"]
    hang_lop = r + 1
    dong = []
    for i, (lop, a, b) in enumerate(bc.theo_lop):
        rr = hang_lop + 1 + i
        dong.append([lop, a, b, f"=IF(B{rr}=0,0,C{rr}/B{rr})"])
    r = _bang(ws, hang_lop, 1, ["Lớp", "Số hồ sơ", "Trúng tuyển", "Tỷ lệ trúng tuyển"], dong,
              {1: "#,##0", 2: "#,##0", 3: "0.0%"}, {1: "phai", 2: "phai", 3: "phai"})
    if dong:
        ch = BarChart()
        ch.type, ch.title = "col", "Hồ sơ và trúng tuyển theo lớp"
        ch.add_data(Reference(ws, min_col=2, max_col=3, min_row=hang_lop,
                              max_row=hang_lop + len(dong)), titles_from_data=True)
        ch.set_categories(Reference(ws, min_col=1, min_row=hang_lop + 1, max_row=hang_lop + len(dong)))
        ch.series[0].graphicalProperties.solidFill = "A5B4FC"
        ch.series[1].graphicalProperties.solidFill = MAU_TRANG_THAI[HS.DA_DUYET]
        ch.y_axis.delete = False
        ch.x_axis.delete = False
        ch.height, ch.width = 7.5, 14
        ws.add_chart(ch, "F5")

    ws.cell(row=r, column=1, value="3. Hồ sơ và trúng tuyển theo học lực").font = k["muc"]
    hang_hl = r + 1
    dong = []
    for i, (hl, a, b) in enumerate(bc.theo_hoc_luc):
        rr = hang_hl + 1 + i
        dong.append([hl, a, b, f"=IF(B{rr}=0,0,C{rr}/B{rr})"])
    _bang(ws, hang_hl, 1, ["Học lực (theo GPA)", "Số hồ sơ", "Trúng tuyển", "Tỷ lệ trúng tuyển"], dong,
          {1: "#,##0", 2: "#,##0", 3: "0.0%"}, {1: "phai", 2: "phai", 3: "phai"})
    _do_rong(ws, [44, 12, 14, 18])
    _in_ngang(ws)


# ======================================================================
#                                PDF
# ======================================================================
_FONT_DANG_KY = {}


def _dang_ky_font():
    """Đăng ký font Unicode (có tiếng Việt). Ưu tiên DejaVu đi kèm matplotlib, sau đó font hệ thống."""
    if _FONT_DANG_KY:
        return _FONT_DANG_KY["thuong"], _FONT_DANG_KY["dam"]
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    ung_vien = []
    try:
        import matplotlib
        d = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
        ung_vien.append((os.path.join(d, "DejaVuSans.ttf"), os.path.join(d, "DejaVuSans-Bold.ttf")))
    except ImportError:
        pass
    win = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    ung_vien += [
        (os.path.join(win, "arial.ttf"), os.path.join(win, "arialbd.ttf")),
        (os.path.join(win, "tahoma.ttf"), os.path.join(win, "tahomabd.ttf")),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf"),
    ]
    for thuong, dam in ung_vien:
        if os.path.isfile(thuong) and os.path.isfile(dam):
            pdfmetrics.registerFont(TTFont("VN", thuong))
            pdfmetrics.registerFont(TTFont("VN-Bold", dam))
            pdfmetrics.registerFontFamily("VN", normal="VN", bold="VN-Bold", italic="VN", boldItalic="VN-Bold")
            _FONT_DANG_KY.update(thuong="VN", dam="VN-Bold")
            return "VN", "VN-Bold"
    raise LoiXuatBaoCao("Không tìm thấy font Unicode để xuất PDF tiếng Việt. "
                        "Hãy cài matplotlib (pip install matplotlib) hoặc font Arial/DejaVu Sans.")


def xuat_pdf(bc, duong_dan, tai_khoan=None, nhat_ky=None):
    """Xuất báo cáo ra file PDF (A4 ngang). Trả về đường dẫn đã ghi."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer,
                                        Table, TableStyle)
    except ImportError as e:
        raise LoiXuatBaoCao("Chưa cài reportlab. Chạy: pip install reportlab") from e
    duong_dan = _chuan_bi(duong_dan, ".pdf", tai_khoan)
    f, fb = _dang_ky_font()
    nguoi = _nguoi_lap(tai_khoan)

    chinh = colors.HexColor("#" + MAU_CHINH)
    nhat = colors.HexColor("#" + MAU_NHAT)
    le = colors.HexColor("#" + MAU_DONG_LE)
    vien = colors.HexColor("#" + MAU_VIEN)
    st_tieu_de = ParagraphStyle("td", fontName=fb, fontSize=17, leading=22, textColor=chinh, spaceAfter=2)
    st_muc = ParagraphStyle("m", fontName=fb, fontSize=12, leading=16, spaceBefore=10, spaceAfter=5,
                            textColor=colors.HexColor("#0F172A"))
    st_chu = ParagraphStyle("c", fontName=f, fontSize=9, leading=12)
    st_nho = ParagraphStyle("n", fontName=f, fontSize=8, leading=10.5, textColor=colors.HexColor("#475569"))
    st_o = ParagraphStyle("o", fontName=f, fontSize=7.8, leading=10)
    st_dau = ParagraphStyle("d", fontName=fb, fontSize=7.8, leading=10, textColor=colors.white,
                            alignment=1)
    st_phai = ParagraphStyle("p", parent=st_o, alignment=2)
    st_giua = ParagraphStyle("g", parent=st_o, alignment=1)
    rong_trang = landscape(A4)[0] - 24 * mm

    def p(x, st=st_o):
        return Paragraph(str(x).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), st)

    def bang(cot, dong, rong, canh=None, dong_tong=None):
        """cot: tiêu đề; dong: list list; rong: tỷ lệ độ rộng; canh: {chỉ số: 'p'|'g'}."""
        canh = canh or {}
        tong_rong = sum(rong)
        w = [rong_trang * r / tong_rong for r in rong]
        du_lieu = [[p(c, st_dau) for c in cot]]
        for d in dong:
            du_lieu.append([p(v, st_phai if canh.get(j) == "p" else st_giua if canh.get(j) == "g" else st_o)
                            for j, v in enumerate(d)])
        if dong_tong:
            du_lieu.append([Paragraph(f"<font name='{fb}'>{x}</font>", st_phai if canh.get(j) == "p" else st_o)
                            for j, x in enumerate(dong_tong)])
        t = Table(du_lieu, colWidths=w, repeatRows=1)
        stl = [("BACKGROUND", (0, 0), (-1, 0), chinh), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
               ("GRID", (0, 0), (-1, -1), 0.4, vien),
               ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
        for i in range(2, len(dong) + 1, 2):
            stl.append(("BACKGROUND", (0, i), (-1, i), le))
        if dong_tong:
            stl.append(("BACKGROUND", (0, -1), (-1, -1), nhat))
        t.setStyle(TableStyle(stl))
        return t

    def trang_tri(canvas, doc):
        canvas.saveState()
        canvas.setFont(f, 8)
        canvas.setFillColor(colors.HexColor("#64748B"))
        w, h = landscape(A4)
        canvas.drawString(12 * mm, 8 * mm, "Hệ thống quản lý học bổng sinh viên - Báo cáo thống kê xét duyệt")
        canvas.drawRightString(w - 12 * mm, 8 * mm, f"Trang {doc.page}")
        canvas.setStrokeColor(chinh)
        canvas.setLineWidth(1.2)
        canvas.line(12 * mm, h - 10 * mm, w - 12 * mm, h - 10 * mm)
        canvas.restoreState()

    t = bc.tong_quan
    ct = []
    ct.append(p("BÁO CÁO THỐNG KÊ XÉT DUYỆT HỌC BỔNG", st_tieu_de))
    ct.append(p(f"Phạm vi: {bc.pham_vi}   |   Ngày lập: {bc.thoi_diem_lap()}"
                + (f"   |   Người lập: {nguoi}" if nguoi else ""), st_nho))
    ct.append(Spacer(1, 6))

    # --- 1. Chỉ số chính ---
    ct.append(p("1. Chỉ số chính", st_muc))
    dq = f"{t['diem_tb']:.2f}" if t["diem_tb"] is not None else "Chưa có"
    kpi = [
        ["Tổng số suất", t["tong_suat"], "Tổng số hồ sơ", t["tong_ho_so"],
         "Sinh viên đã nộp", t["so_sinh_vien_nop"]],
        ["Suất đã cấp", t[HS.DA_DUYET], "Suất còn lại", t["suat_con_lai"],
         "Tỷ lệ lấp đầy", f"{t['ty_le_lap_day'] * 100:.1f}%"],
        ["Kinh phí tối đa", _tien(t["kinh_phi_toi_da"]) + " VNĐ", "Kinh phí đã duyệt",
         _tien(t["kinh_phi_da_duyet"]) + " VNĐ", "Điểm xét TB (/100)", dq],
    ]
    tk = Table([[p(x, ParagraphStyle("k", parent=st_o, fontName=fb if j % 2 == 0 else f, fontSize=9))
                 for j, x in enumerate(r)] for r in kpi], colWidths=[rong_trang / 6] * 6)
    tk.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, vien),
                            ("BACKGROUND", (0, 0), (0, -1), nhat), ("BACKGROUND", (2, 0), (2, -1), nhat),
                            ("BACKGROUND", (4, 0), (4, -1), nhat), ("TOPPADDING", (0, 0), (-1, -1), 5),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 5), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    ct.append(tk)

    # --- 2. Quy trình ---
    ct.append(p("2. Tiến độ theo 5 bước của quy trình xét duyệt", st_muc))
    dong = []
    for so, ten, nguoi_pt, so_lieu, ghi in bc.cac_buoc:
        (n1, v1), (n2, v2) = list(so_lieu.items())
        dong.append([f"Bước {so}", ten, nguoi_pt, f"{n1}: {v1}", f"{n2}: {v2}", ghi])
    ct.append(bang(["Bước", "Nội dung", "Người phụ trách", "Số liệu 1", "Số liệu 2", "Ghi chú"],
                   dong, [8, 20, 20, 16, 16, 28], {0: "g"}))
    ct.append(p("'Đạt điều kiện' gồm các hồ sơ đã qua bước 2: Đề xuất, Dự bị, Đã duyệt, Từ chối.", st_nho))

    # --- 3. Theo học bổng ---
    ct.append(PageBreak())
    ct.append(p("3. Thống kê theo từng học bổng", st_muc))
    dong, s = [], {k: 0 for k in ("so_suat", "tong_ho_so", *HS.CAC_TRANG_THAI, "kinh_phi_da_duyet")}
    for h in bc.theo_hoc_bong:
        for key in s:
            s[key] += h[key]
        dong.append([h["ma_hb"], h["ten_hb"], h["trang_thai_xet"], h["so_suat"], h["tong_ho_so"],
                     *[h[tt] for tt in HS.CAC_TRANG_THAI], h["suat_con_lai"],
                     f"{h['ty_le_lap_day'] * 100:.0f}%", _tien(h["kinh_phi_da_duyet"]),
                     _so(h["diem_tb"]), h["buoc_hien_tai"]])
    tong = ["Tổng", "", "", s["so_suat"], s["tong_ho_so"], *[s[tt] for tt in HS.CAC_TRANG_THAI],
            t["suat_con_lai"], f"{t['ty_le_lap_day'] * 100:.0f}%", _tien(s["kinh_phi_da_duyet"]),
            _so(t["diem_tb"]), ""] if dong else None
    ct.append(bang(["Mã", "Tên học bổng", "Trạng thái", "Suất", "Hồ sơ", *HS.CAC_TRANG_THAI, "Còn lại",
                    "Lấp đầy", "Kinh phí đã duyệt", "Điểm TB", "Đang ở bước"],
                   dong or [["Chưa có dữ liệu"] + [""] * 15], [5, 15, 8, 5.5, 6, 6, 8, 6.5, 6, 6.5, 6, 6.5,
                                                               7, 12, 7.5, 13],
                   {j: "p" for j in range(3, 14)}, tong))
    if bc.theo_hoc_bong and bc.co_du_lieu():
        ct.append(Spacer(1, 6))
        ct.append(_bieu_do_cot_chong(bc, f, fb, rong_trang))

    # --- 4. Trúng tuyển ---
    ct.append(PageBreak())
    ct.append(p("4. Danh sách sinh viên trúng tuyển (Hội đồng đã duyệt)", st_muc))
    if bc.trung_tuyen:
        dong = [[i, d["ma_sv"], d["ho_ten"], d["lop"], d["ten_hb"], _so(d["gpa"]), _so(d["drl"], 0),
                 _so(d["diem_xet"]), d["hang"] or "", _tien(d["gia_tri"]), d["nguoi_duyet"]]
                for i, d in enumerate(bc.trung_tuyen, start=1)]
        ct.append(bang(["STT", "Mã SV", "Họ và tên", "Lớp", "Học bổng", "GPA", "ĐRL", "Điểm xét", "Hạng",
                        "Số tiền (VNĐ)", "Người duyệt"], dong, [5, 10, 18, 9, 22, 5, 5, 7, 5, 11, 11],
                       {0: "g", 5: "p", 6: "p", 7: "p", 8: "g", 9: "p"},
                       ["Tổng", f"{len(dong)} sinh viên", "", "", "", "", "", "", "",
                        _tien(sum(d["gia_tri"] for d in bc.trung_tuyen)), ""]))
    else:
        ct.append(p("Chưa có hồ sơ nào được Hội đồng phê duyệt.", st_chu))

    # --- 5. Chờ hội đồng ---
    ct.append(p("5. Hồ sơ đang chờ Hội đồng quyết định (Đề xuất / Dự bị)", st_muc))
    if bc.cho_duyet:
        dong = [[i, d["ma_sv"], d["ho_ten"], d["ten_hb"], d["trang_thai"], d["hang"] or "",
                 _so(d["diem_xet"]), d["nguoi_de_xuat"]] for i, d in enumerate(bc.cho_duyet, start=1)]
        ct.append(bang(["STT", "Mã SV", "Họ và tên", "Học bổng", "Trạng thái", "Hạng", "Điểm xét",
                        "Người đề xuất"], dong, [4, 11, 20, 26, 9, 5, 8, 14], {0: "g", 4: "g", 5: "g", 6: "p"}))
    else:
        ct.append(p("Không có hồ sơ nào đang chờ Hội đồng.", st_chu))

    # --- 6. Phân tích ---
    ct.append(PageBreak())
    ct.append(p("6. Lý do hồ sơ không đạt điều kiện", st_muc))
    if bc.ly_do_khong_dat:
        ct.append(bang(["Lý do", "Số hồ sơ"], [[ly, n] for ly, n in bc.ly_do_khong_dat], [80, 12], {1: "p"},
                       ["Tổng", sum(n for _, n in bc.ly_do_khong_dat)]))
    else:
        ct.append(p("Không có hồ sơ nào bị loại ở bước kiểm tra điều kiện.", st_chu))
    ct.append(p("7. Hồ sơ và trúng tuyển theo lớp", st_muc))
    if bc.theo_lop:
        ct.append(bang(["Lớp", "Số hồ sơ", "Trúng tuyển", "Tỷ lệ"],
                       [[lop, a, b, f"{(b / a * 100 if a else 0):.1f}%"] for lop, a, b in bc.theo_lop],
                       [30, 14, 14, 14], {1: "p", 2: "p", 3: "p"}))
    else:
        ct.append(p("Chưa có dữ liệu.", st_chu))
    ct.append(p("8. Hồ sơ và trúng tuyển theo học lực", st_muc))
    if bc.theo_hoc_luc:
        ct.append(bang(["Học lực (theo GPA)", "Số hồ sơ", "Trúng tuyển", "Tỷ lệ"],
                       [[hl, a, b, f"{(b / a * 100 if a else 0):.1f}%"] for hl, a, b in bc.theo_hoc_luc],
                       [30, 14, 14, 14], {1: "p", 2: "p", 3: "p"}))
    else:
        ct.append(p("Chưa có dữ liệu.", st_chu))

    # --- Phụ lục + chữ ký ---
    if bc.ho_so:
        ct.append(PageBreak())
        ct.append(p("Phụ lục. Toàn bộ hồ sơ trong phạm vi báo cáo", st_muc))
        dong = [[d["ma_ho_so"], d["ma_sv"], d["ho_ten"], d["lop"], d["ma_hb"], _so(d["gpa"]),
                 _so(d["drl"], 0), _so(d["diem_mon"], 1), _so(d["diem_xet"]), d["hang"] or "", d["trang_thai"]]
                for d in bc.ho_so]
        ct.append(bang(["Mã HS", "Mã SV", "Họ và tên", "Lớp", "Mã HB", "GPA", "ĐRL", "Môn thấp nhất",
                        "Điểm xét", "Hạng", "Trạng thái"], dong, [8, 10, 20, 9, 6, 5, 5, 8, 7, 5, 10],
                       {5: "p", 6: "p", 7: "p", 8: "p", 9: "g"}))
    homnay = datetime.now()
    chu_ky = Table([
        [p(f"Ngày {homnay.day} tháng {homnay.month} năm {homnay.year}", st_giua), ""],
        [p("NGƯỜI LẬP BÁO CÁO", ParagraphStyle("cb", parent=st_giua, fontName=fb)),
         p("HỘI ĐỒNG XÉT DUYỆT", ParagraphStyle("cb2", parent=st_giua, fontName=fb))],
        [p("(Ký, ghi rõ họ tên)", st_giua), p("(Ký, ghi rõ họ tên)", st_giua)],
        [p(nguoi, st_giua), ""],
    ], colWidths=[rong_trang / 2] * 2, rowHeights=[None, None, None, 60])
    ct.append(Spacer(1, 14))
    ct.append(KeepTogether(chu_ky))

    def ghi(tam):
        doc = SimpleDocTemplate(tam, pagesize=landscape(A4), leftMargin=12 * mm, rightMargin=12 * mm,
                                topMargin=15 * mm, bottomMargin=14 * mm,
                                title="Báo cáo thống kê xét duyệt học bổng", author=nguoi or "")
        doc.build(ct, onFirstPage=trang_tri, onLaterPages=trang_tri)

    _ghi_an_toan(duong_dan, ghi)
    _ghi_nhat_ky(nhat_ky, tai_khoan, "XUAT_PDF", duong_dan)
    return duong_dan


def _bieu_do_cot_chong(bc, f, fb, rong_trang):
    """Biểu đồ cột chồng: số hồ sơ theo trạng thái của từng học bổng (vẽ bằng reportlab.graphics)."""
    from reportlab.graphics.charts.barcharts import VerticalBarChart
    from reportlab.graphics.shapes import Drawing, Rect, String
    from reportlab.lib import colors
    cao = 190
    d = Drawing(rong_trang, cao)
    d.add(String(0, cao - 10, "Hồ sơ theo trạng thái của từng học bổng", fontName=fb, fontSize=10))
    ch = VerticalBarChart()
    ch.x, ch.y, ch.width, ch.height = 40, 30, rong_trang - 200, cao - 55
    ch.data = [[h[tt] for h in bc.theo_hoc_bong] for tt in HS.CAC_TRANG_THAI]
    ch.categoryAxis.categoryNames = [h["ma_hb"] for h in bc.theo_hoc_bong]
    ch.categoryAxis.style = "stacked"
    ch.categoryAxis.labels.fontName = f
    ch.categoryAxis.labels.fontSize = 8
    ch.valueAxis.labels.fontName = f
    ch.valueAxis.labels.fontSize = 8
    ch.valueAxis.valueMin = 0
    top = max((sum(col[i] for col in ch.data) for i in range(len(bc.theo_hoc_bong))), default=1)
    ch.valueAxis.valueMax = max(top, 1) + 1
    ch.valueAxis.valueStep = max(1, (max(top, 1) + 1) // 6)
    ch.barWidth = 18
    for i, tt in enumerate(HS.CAC_TRANG_THAI):
        ch.bars[i].fillColor = colors.HexColor("#" + MAU_TRANG_THAI[tt])
        ch.bars[i].strokeColor = None
    d.add(ch)
    x0 = rong_trang - 140
    for i, tt in enumerate(HS.CAC_TRANG_THAI):
        y = cao - 40 - i * 18
        d.add(Rect(x0, y, 10, 10, fillColor=colors.HexColor("#" + MAU_TRANG_THAI[tt]), strokeColor=None))
        d.add(String(x0 + 16, y + 1, tt, fontName=f, fontSize=8.5))
    return d
