"""Module services/luu_minh_chung.py
Lưu và mở tệp/hình ảnh minh chứng đính kèm hồ sơ học bổng.

- Tệp được COPY vào data/minh_chung/<ma_ho_so>/ để không phụ thuộc tệp gốc của sinh viên.
- Chỉ lưu đường dẫn tương đối so với thư mục data (an toàn khi đóng gói PyInstaller).
"""

import os
import re
import shutil
import subprocess
import sys

from config import DATA_DIR

THU_MUC_MINH_CHUNG = os.path.join(DATA_DIR, "minh_chung")
DUOI_HOP_LE = frozenset({".pdf", ".jpg", ".jpeg", ".png"})
TOI_DA_BYTE = 5 * 1024 * 1024
TOI_DA_TEP = 5


def _thu_muc_ho_so(ma_ho_so):
    return os.path.join(THU_MUC_MINH_CHUNG, ma_ho_so)


def kiem_tra_tep(duong_dan):
    """Ném ValueError nếu tệp không hợp lệ (không tồn tại, sai định dạng, quá lớn)."""
    ten = os.path.basename(duong_dan)
    if not os.path.isfile(duong_dan):
        raise ValueError(f"Không tìm thấy tệp '{ten}'.")
    duoi = os.path.splitext(ten)[1].lower()
    if duoi not in DUOI_HOP_LE:
        raise ValueError(
            f"Tệp '{ten}' không đúng định dạng (chỉ nhận PDF, JPG, JPEG, PNG)."
        )
    if os.path.getsize(duong_dan) > TOI_DA_BYTE:
        raise ValueError(f"Tệp '{ten}' vượt quá {TOI_DA_BYTE // (1024 * 1024)} MB.")


def luu_tep_minh_chung(ma_ho_so, danh_sach_tep):
    """Copy các tệp vào data/minh_chung/<ma_ho_so>/ và trả về danh sách đường dẫn tương đối.

    Có lỗi giữa chừng thì xóa thư mục vừa tạo rồi ném lại lỗi.
    """
    danh_sach_tep = list(danh_sach_tep or [])
    if not danh_sach_tep:
        return []
    if len(danh_sach_tep) > TOI_DA_TEP:
        raise ValueError(f"Chỉ được đính kèm tối đa {TOI_DA_TEP} tệp.")
    for nguon in danh_sach_tep:          # kiểm tra hết trước khi copy
        kiem_tra_tep(nguon)

    thu_muc = _thu_muc_ho_so(ma_ho_so)
    ket_qua = []
    try:
        os.makedirs(thu_muc, exist_ok=True)
        for i, nguon in enumerate(danh_sach_tep, 1):
            ten, duoi = os.path.splitext(os.path.basename(nguon))
            ten_an_toan = re.sub(r"[^\w\-]+", "_", ten)[:40].strip("_") or "minh_chung"
            dich = os.path.join(thu_muc, f"{i:02d}_{ten_an_toan}{duoi.lower()}")
            shutil.copy2(nguon, dich)
            ket_qua.append(os.path.relpath(dich, DATA_DIR).replace(os.sep, "/"))
    except Exception:
        shutil.rmtree(thu_muc, ignore_errors=True)
        raise
    return ket_qua


def xoa_tep_minh_chung(ma_ho_so):
    """Xóa thư mục minh chứng của một hồ sơ (dùng khi nộp hồ sơ thất bại)."""
    shutil.rmtree(_thu_muc_ho_so(ma_ho_so), ignore_errors=True)


def duong_dan_tuyet_doi(duong_dan_tuong_doi):
    """Đổi đường dẫn tương đối thành tuyệt đối; chỉ chấp nhận tệp nằm trong data/minh_chung."""
    goc = os.path.realpath(THU_MUC_MINH_CHUNG)
    day_du = os.path.realpath(os.path.join(DATA_DIR, duong_dan_tuong_doi))
    if os.path.commonpath([goc, day_du]) != goc:
        raise ValueError("Đường dẫn minh chứng không hợp lệ.")
    if not os.path.isfile(day_du):
        raise ValueError("Không tìm thấy tệp minh chứng (có thể đã bị xóa hoặc di chuyển).")
    return day_du


def mo_tep_minh_chung(duong_dan_tuong_doi):
    """Mở tệp bằng chương trình mặc định của hệ điều hành."""
    duong_dan = duong_dan_tuyet_doi(duong_dan_tuong_doi)
    try:
        if sys.platform.startswith("win"):
            os.startfile(duong_dan)                       # noqa: S606
        elif sys.platform == "darwin":
            subprocess.Popen(["open", duong_dan])
        else:
            subprocess.Popen(["xdg-open", duong_dan])
    except OSError as e:
        raise ValueError(f"Không mở được tệp: {e}") from None
