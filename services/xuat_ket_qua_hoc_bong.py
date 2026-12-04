"""Xuất danh sách trúng tuyển đã được hội đồng phê duyệt ra CSV."""

import csv
import os

from models.ho_so_hoc_bong import HoSoHocBong as HS
from services.phan_quyen import yeu_cau_quyen


TIEU_DE = (
    "Mã hồ sơ",
    "Mã sinh viên",
    "Họ và tên",
    "Mã học bổng",
    "Tên học bổng",
    "Điểm xét /100",
    "Điểm GPA",
    "Điểm rèn luyện",
    "Điểm môn thấp nhất",
    "Chi tiết điểm thành phần",
    "Giá trị học bổng (VNĐ)",
    "Minh chứng tham chiếu",
    "Trạng thái",
)


def xuat_danh_sach_trung_tuyen(tai_khoan, danh_sach_ho_so, ql_sv, ql_hb,
                               duong_dan, ma_hb=None):
    """Chỉ xuất hồ sơ đã được duyệt; trả về số dòng ghi thành công."""
    yeu_cau_quyen(tai_khoan, "xuat_ket_qua")
    ds = [
        hs for hs in danh_sach_ho_so
        if hs.trang_thai == HS.DA_DUYET and (not ma_hb or hs.ma_hb == ma_hb)
    ]
    ds.sort(key=lambda hs: (
        hs.ma_hb,
        -(hs.diem_xet if hs.diem_xet is not None else 0),
        hs.ma_sv,
    ))
    if not ds:
        raise ValueError("Chưa có hồ sơ nào được phê duyệt trong phạm vi đang chọn.")

    try:
        thu_muc = os.path.dirname(os.path.abspath(duong_dan))
        os.makedirs(thu_muc, exist_ok=True)
        with open(duong_dan, "w", encoding="utf-8-sig", newline="") as tep:
            ghi = csv.writer(tep)
            ghi.writerow(TIEU_DE)
            for hs in ds:
                sv = ql_sv.lay_theo_ma(hs.ma_sv)
                hb = ql_hb.tim_hoc_bong(hs.ma_hb)
                chi_tiet = " + ".join(
                    f"{ten}: {diem:.2f}" for ten, diem in hs.chi_tiet_diem.items()
                )
                ghi.writerow((
                    hs.ma_ho_so,
                    hs.ma_sv,
                    sv.ho_ten if sv else "",
                    hs.ma_hb,
                    hb.ten_hoc_bong if hb else "",
                    f"{hs.diem_xet:.2f}" if hs.diem_xet is not None else "",
                    f"{hs.gpa:.2f}",
                    f"{hs.diem_ren_luyen:.2f}",
                    f"{hs.diem_mon_thap_nhat:.2f}",
                    chi_tiet,
                    f"{hs.gia_tri:.0f}",
                    hs.minh_chung,
                    hs.trang_thai,
                ))
    except OSError as e:
        raise ValueError(f"Không thể ghi file CSV: {e}") from e
    return len(ds)
