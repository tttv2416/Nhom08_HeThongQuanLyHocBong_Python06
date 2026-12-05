"""Module services/bao_cao_hoc_bong.py
Tổng hợp số liệu thống kê theo đúng quy trình xét duyệt học bổng.

Quy trình gồm 5 bước (khớp với nghiệp vụ trong services/xet_duyet.py):
  1. Tiếp nhận hồ sơ        - sinh viên / cán bộ nộp hồ sơ khi học bổng "Đang mở"
  2. Kiểm tra điều kiện     - sau khi hết hạn: đạt hoặc "Không đạt" (GPA, ĐRL, điểm môn, minh chứng)
  3. Xếp hạng & đề xuất     - cán bộ CTSV xếp hạng theo điểm xét, chia "Đề xuất" / "Dự bị" theo số suất
  4. Hội đồng quyết định    - "Đã duyệt" hoặc "Từ chối"
  5. Kết quả                - số suất đã cấp, kinh phí đã duyệt

Module này chỉ tính toán (không phụ thuộc giao diện) để dùng chung cho màn hình thống kê,
xuất Excel, xuất PDF và kiểm thử.
"""

from datetime import date, datetime

from models.ho_so_hoc_bong import HoSoHocBong as HS

# Tên 5 bước và người phụ trách, dùng cho giao diện và báo cáo
CAC_BUOC = (
    ("1", "Tiếp nhận hồ sơ", "Sinh viên / cán bộ nộp"),
    ("2", "Kiểm tra điều kiện", "Hệ thống kiểm tra"),
    ("3", "Xếp hạng & đề xuất", "Cán bộ CTSV"),
    ("4", "Hội đồng quyết định", "Hội đồng duyệt"),
    ("5", "Kết quả", "Danh sách trúng tuyển"),
)

# Trạng thái hồ sơ đã qua vòng điều kiện (từng được xếp hạng)
_DA_QUA_DIEU_KIEN = (HS.DE_XUAT, HS.DU_BI, HS.DA_DUYET, HS.TU_CHOI)

TAT_CA = "Tất cả học bổng"


def _khoa_xep_hang(hs):
    """Cùng quy tắc xếp hạng với XetDuyetHocBong: điểm xét, GPA, ĐRL, điểm môn, mã SV."""
    return (
        -(hs.diem_xet if hs.diem_xet is not None else 0),
        -hs.gpa, -hs.diem_ren_luyen, -hs.diem_mon_thap_nhat, hs.ma_sv,
    )


def tach_ly_do_khong_dat(ghi_chu):
    """Lấy các lý do từ ghi chú dạng 'Không đạt: a; b · Điểm xét ...'. Không có thì trả về []."""
    ghi_chu = str(ghi_chu or "")
    moc = "Không đạt:"
    if moc not in ghi_chu:
        return []
    phan = ghi_chu.split(moc, 1)[1].split("·", 1)[0]
    return [p.strip() for p in phan.split(";") if p.strip()]


def nhom_ly_do(ly_do):
    """Gộp lý do chi tiết ('ĐRL 79 < 80') về nhóm chung để thống kê được số lượng."""
    ld = ly_do.strip()
    for dau, nhom in (("GPA", "GPA thấp hơn mức tối thiểu"),
                      ("ĐRL", "Điểm rèn luyện thấp hơn mức tối thiểu"),
                      ("có môn", "Có môn dưới điểm tối thiểu"),
                      ("chưa cung cấp minh chứng", "Thiếu minh chứng bắt buộc")):
        if ld.startswith(dau):
            return nhom
    return ld


def _tb(ds):
    return sum(ds) / len(ds) if ds else None


class BaoCaoHocBong:
    """Kết quả thống kê tại một thời điểm. Tạo bằng BaoCaoHocBong.tao(...)."""

    def __init__(self):
        self.pham_vi = TAT_CA
        self.ngay_lap = date.today()
        self.tong_quan = {}
        self.cac_buoc = []          # [(so, ten, nguoi, so_lieu, ghi_chu_ngan)]
        self.theo_hoc_bong = []     # [dict mỗi học bổng]
        self.trung_tuyen = []       # [dict] hồ sơ Đã duyệt
        self.cho_duyet = []         # [dict] hồ sơ Đề xuất / Dự bị
        self.ly_do_khong_dat = []   # [(lý do, số hồ sơ)]
        self.theo_lop = []          # [(lớp, số hồ sơ, số trúng tuyển)]
        self.theo_hoc_luc = []      # [(học lực, số hồ sơ, số trúng tuyển)]
        self.ho_so = []             # [dict] toàn bộ hồ sơ trong phạm vi

    # ------------------------------------------------------------------
    @classmethod
    def tao(cls, ql_sv, ql_hb, danh_sach_ho_so, ma_hb=None, hom_nay=None):
        """
        ql_sv, ql_hb     : QuanLySinhVien, QuanLyHocBong
        danh_sach_ho_so  : list HoSoHocBong (thường là xet.danh_sach_ho_so)
        ma_hb            : chỉ thống kê một học bổng; None = tất cả
        hom_nay          : ngày dùng để xác định học bổng đang mở/đã đóng (mặc định hôm nay)
        """
        bc = cls()
        bc.ngay_lap = hom_nay or date.today()
        hoc_bongs = list(ql_hb.danh_sach)
        if ma_hb:
            hoc_bongs = [h for h in hoc_bongs if h.ma_hoc_bong == ma_hb]
            if not hoc_bongs:
                raise ValueError(f"Không tìm thấy học bổng {ma_hb}.")
            bc.pham_vi = f"{hoc_bongs[0].ma_hoc_bong} - {hoc_bongs[0].ten_hoc_bong}"
        ma_trong_pham_vi = {h.ma_hoc_bong for h in hoc_bongs}
        ds = [h for h in danh_sach_ho_so if h.ma_hb in ma_trong_pham_vi]

        sv_theo_ma = {}
        for sv in ql_sv.danh_sach():
            sv_theo_ma[sv.ma_sv] = sv
        ten_hb = {h.ma_hoc_bong: h.ten_hoc_bong for h in hoc_bongs}

        bc._tinh_ho_so(ds, sv_theo_ma, ten_hb)
        bc._tinh_theo_hoc_bong(hoc_bongs, ds, bc.ngay_lap)
        bc._tinh_tong_quan(hoc_bongs, ds)
        bc._tinh_cac_buoc(ds)
        bc._tinh_phan_bo(ds, sv_theo_ma)
        return bc

    # ---------- Danh sách hồ sơ chi tiết ----------
    def _tinh_ho_so(self, ds, sv_theo_ma, ten_hb):
        hang = {}
        for ma in {h.ma_hb for h in ds}:
            dat = sorted((h for h in ds if h.ma_hb == ma and h.trang_thai in _DA_QUA_DIEU_KIEN),
                         key=_khoa_xep_hang)
            for i, h in enumerate(dat, start=1):
                hang[h.ma_ho_so] = i
        for h in sorted(ds, key=lambda x: (x.ma_hb, x.ma_ho_so)):
            sv = sv_theo_ma.get(h.ma_sv)
            ct = h.chi_tiet_diem or {}
            self.ho_so.append({
                "ma_ho_so": h.ma_ho_so, "ma_sv": h.ma_sv,
                "ho_ten": sv.ho_ten if sv else "(không còn trong danh sách)",
                "lop": sv.lop if sv else "",
                "ma_hb": h.ma_hb, "ten_hb": ten_hb.get(h.ma_hb, h.ma_hb),
                "gpa": h.gpa, "drl": h.diem_ren_luyen, "diem_mon": h.diem_mon_thap_nhat,
                "diem_xet": h.diem_xet,
                "d_gpa": ct.get("GPA"), "d_drl": ct.get("Điểm rèn luyện"),
                "d_mon": ct.get("Môn thấp nhất"),
                "hang": hang.get(h.ma_ho_so),
                "trang_thai": h.trang_thai, "gia_tri": h.gia_tri,
                "nguoi_de_xuat": h.nguoi_de_xuat, "nguoi_duyet": h.nguoi_duyet,
                "minh_chung": h.minh_chung, "ghi_chu": h.ghi_chu,
            })
        self.trung_tuyen = sorted(
            (r for r in self.ho_so if r["trang_thai"] == HS.DA_DUYET),
            key=lambda r: (r["ma_hb"], r["hang"] or 999))
        self.cho_duyet = sorted(
            (r for r in self.ho_so if r["trang_thai"] in (HS.DE_XUAT, HS.DU_BI)),
            key=lambda r: (r["ma_hb"], r["hang"] or 999))

    # ---------- Theo từng học bổng ----------
    def _tinh_theo_hoc_bong(self, hoc_bongs, ds, hom_nay):
        for hb in hoc_bongs:
            hs = [h for h in ds if h.ma_hb == hb.ma_hoc_bong]
            dem = {tt: sum(h.trang_thai == tt for h in hs) for tt in HS.CAC_TRANG_THAI}
            da_duyet = dem[HS.DA_DUYET]
            diem = [h.diem_xet for h in hs if h.diem_xet is not None]
            tt_xet = hb.trang_thai_xet(hom_nay)
            buoc, viec, so_buoc = self._buoc_hien_tai(tt_xet, dem, len(hs))
            self.theo_hoc_bong.append({
                "ma_hb": hb.ma_hoc_bong, "ten_hb": hb.ten_hoc_bong,
                "thoi_gian": hb.thoi_gian_xet(), "trang_thai_xet": tt_xet,
                "so_suat": hb.so_suat, "gia_tri": hb.gia_tri,
                "tong_ho_so": len(hs), **{tt: dem[tt] for tt in HS.CAC_TRANG_THAI},
                "suat_con_lai": max(hb.so_suat - da_duyet, 0),
                "ty_le_lap_day": (da_duyet / hb.so_suat) if hb.so_suat else 0.0,
                "kinh_phi_toi_da": hb.tong_gia_tri,
                "kinh_phi_da_duyet": sum(h.gia_tri for h in hs if h.trang_thai == HS.DA_DUYET),
                "diem_tb": _tb(diem),
                "diem_cao_nhat": max(diem) if diem else None,
                "diem_thap_nhat": min(diem) if diem else None,
                "buoc_hien_tai": buoc, "viec_can_lam": viec, "buoc_so": so_buoc,
            })

    @staticmethod
    def _buoc_hien_tai(trang_thai_xet, dem, tong):
        """Học bổng đang ở bước nào và ai cần làm gì tiếp.
        Trả về (tên bước, việc cần làm, tuple số bước). Bước 2 và 3 do cán bộ CTSV thực hiện
        cùng lúc bằng nút 'Lọc & xếp hạng' nên được gộp thành "Bước 2-3"."""
        if trang_thai_xet == "Chưa mở":
            return "Chưa mở", "Chờ đến ngày bắt đầu nhận hồ sơ", ()
        if trang_thai_xet == "Chưa đặt thời gian":
            return "Chưa đặt thời gian", "Cán bộ đặt thời gian nhận hồ sơ ở trang Học bổng", ()
        if trang_thai_xet == "Đang mở":
            return "Bước 1 - Tiếp nhận", "Đang nhận hồ sơ; xếp hạng sau khi hết hạn", (1,)
        # Đã đóng
        if tong == 0:
            return "Kết thúc", "Không có hồ sơ nào được nộp", ()
        if dem[HS.CHO_XET] > 0:
            return ("Bước 2-3 - Lọc & xếp hạng",
                    "Cán bộ CTSV bấm 'Lọc & xếp hạng' ở trang Hồ sơ học bổng", (2, 3))
        if dem[HS.DE_XUAT] > 0:
            return "Bước 4 - Hội đồng quyết định", "Hội đồng duyệt hoặc từ chối hồ sơ Đề xuất", (4,)
        if dem[HS.DA_DUYET] > 0:
            return "Bước 5 - Có kết quả", "Xuất danh sách trúng tuyển", (5,)
        return "Kết thúc", "Không có hồ sơ đủ điều kiện", ()

    # ---------- Tổng quan và 5 bước ----------
    def _tinh_tong_quan(self, hoc_bongs, ds):
        dem = {tt: sum(h.trang_thai == tt for h in ds) for tt in HS.CAC_TRANG_THAI}
        so_suat = sum(h.so_suat for h in hoc_bongs)
        da_duyet = dem[HS.DA_DUYET]
        diem = [h.diem_xet for h in ds if h.diem_xet is not None]
        self.tong_quan = {
            "so_hoc_bong": len(hoc_bongs), "tong_suat": so_suat,
            "tong_ho_so": len(ds), "so_sinh_vien_nop": len({h.ma_sv for h in ds}),
            **{tt: dem[tt] for tt in HS.CAC_TRANG_THAI},
            "suat_con_lai": max(so_suat - da_duyet, 0),
            "ty_le_lap_day": (da_duyet / so_suat) if so_suat else 0.0,
            "kinh_phi_toi_da": sum(h.tong_gia_tri for h in hoc_bongs),
            "kinh_phi_da_duyet": sum(h.gia_tri for h in ds if h.trang_thai == HS.DA_DUYET),
            "diem_tb": _tb(diem),
            "ty_le_dat_dieu_kien": (
                sum(dem[t] for t in _DA_QUA_DIEU_KIEN) /
                (len(ds) - dem[HS.CHO_XET]) if len(ds) - dem[HS.CHO_XET] else None),
        }

    def _tinh_cac_buoc(self, ds):
        t = self.tong_quan
        dat_dk = sum(t[x] for x in _DA_QUA_DIEU_KIEN)
        self.cac_buoc = [
            ("1", "Tiếp nhận hồ sơ", "Sinh viên / cán bộ nộp",
             {"Tổng hồ sơ": t["tong_ho_so"], "Chờ xét": t[HS.CHO_XET]},
             f"{t['so_sinh_vien_nop']} sinh viên đã nộp"),
            ("2", "Kiểm tra điều kiện", "Hệ thống kiểm tra",
             {"Đạt điều kiện": dat_dk, "Không đạt": t[HS.KHONG_DAT]},
             "GPA, ĐRL, điểm môn, minh chứng"),
            ("3", "Xếp hạng & đề xuất", "Cán bộ CTSV",
             {"Đề xuất": t[HS.DE_XUAT], "Dự bị": t[HS.DU_BI]},
             "Theo điểm xét và số suất"),
            ("4", "Hội đồng quyết định", "Hội đồng duyệt",
             {"Đã duyệt": t[HS.DA_DUYET], "Từ chối": t[HS.TU_CHOI]},
             "Phê duyệt hoặc từ chối"),
            ("5", "Kết quả", "Danh sách trúng tuyển",
             {"Suất đã cấp": t[HS.DA_DUYET], "Suất còn lại": t["suat_con_lai"]},
             f"Kinh phí {t['kinh_phi_da_duyet']:,.0f} VNĐ"),
        ]

    # ---------- Phân bố ----------
    def _tinh_phan_bo(self, ds, sv_theo_ma):
        ly_do = {}
        for h in ds:
            if h.trang_thai == HS.KHONG_DAT:
                cac = tach_ly_do_khong_dat(h.ghi_chu) or ["(không ghi rõ lý do)"]
                for r in cac:
                    r = nhom_ly_do(r)
                    ly_do[r] = ly_do.get(r, 0) + 1
        self.ly_do_khong_dat = sorted(ly_do.items(), key=lambda kv: (-kv[1], kv[0]))

        lop, hoc_luc = {}, {}
        for h in ds:
            sv = sv_theo_ma.get(h.ma_sv)
            if sv is None:
                continue
            trung = 1 if h.trang_thai == HS.DA_DUYET else 0
            for khoa, nhom in ((sv.lop, lop), (sv.xep_loai_hoc_luc(), hoc_luc)):
                a, b = nhom.get(khoa, (0, 0))
                nhom[khoa] = (a + 1, b + trung)
        self.theo_lop = sorted((k, a, b) for k, (a, b) in lop.items())
        thu_tu = ("Xuất sắc", "Giỏi", "Khá", "Trung bình", "Yếu")
        self.theo_hoc_luc = [(k, *hoc_luc[k]) for k in thu_tu if k in hoc_luc]

    # ------------------------------------------------------------------
    def co_du_lieu(self):
        return self.tong_quan.get("tong_ho_so", 0) > 0

    def thoi_diem_lap(self):
        return datetime.now().strftime("%d/%m/%Y %H:%M")
