"""Module services/phan_quyen.py
Ma trận quyền theo vai trò - NGUỒN DUY NHẤT cho mọi kiểm tra quyền.
Tầng services gọi yeu_cau_quyen(); giao diện chỉ dùng co_quyen() để ẩn/hiện nút.
"""

from models.tai_khoan import CAN_BO, HOI_DONG, QUAN_TRI, SINH_VIEN


class LoiPhanQuyen(PermissionError):
    """Người dùng không có quyền thực hiện thao tác."""


_TAT_CA = frozenset({QUAN_TRI, CAN_BO, HOI_DONG, SINH_VIEN})

QUYEN = {
    "quan_ly_tai_khoan": frozenset({QUAN_TRI}),
    "xem_sinh_vien": frozenset({QUAN_TRI, CAN_BO, HOI_DONG}),
    "sua_sinh_vien": frozenset({QUAN_TRI, CAN_BO}),
    "xem_hoc_bong": _TAT_CA,
    "sua_hoc_bong": frozenset({QUAN_TRI, CAN_BO}),
    "nop_ho_so": frozenset({CAN_BO, SINH_VIEN}),   # cán bộ nộp hộ; sinh viên chỉ của mình
    "xep_hang": frozenset({CAN_BO}),               # lọc, xếp hạng, đề xuất
    "phe_duyet": frozenset({HOI_DONG}),            # phê duyệt và từ chối
    "xem_ho_so": _TAT_CA,                          # sinh viên chỉ thấy hồ sơ của mình
    "xem_bao_cao": frozenset({QUAN_TRI, CAN_BO, HOI_DONG}),
    "xuat_ket_qua": frozenset({QUAN_TRI, CAN_BO, HOI_DONG}),
    "xem_nhat_ky": frozenset({QUAN_TRI, CAN_BO}),
}

MO_TA_QUYEN = {
    "quan_ly_tai_khoan": "quản lý tài khoản",
    "xem_sinh_vien": "xem danh sách sinh viên",
    "sua_sinh_vien": "thêm, sửa, xóa sinh viên",
    "xem_hoc_bong": "xem học bổng",
    "sua_hoc_bong": "thêm, sửa, xóa học bổng",
    "nop_ho_so": "nộp hồ sơ học bổng",
    "xep_hang": "lọc, xếp hạng và đề xuất hồ sơ",
    "phe_duyet": "phê duyệt hoặc từ chối hồ sơ",
    "xem_ho_so": "xem hồ sơ",
    "xem_bao_cao": "xem báo cáo",
    "xuat_ket_qua": "xuất danh sách kết quả học bổng",
    "xem_nhat_ky": "xem nhật ký thao tác",
}


def co_quyen(tai_khoan, quyen):
    """True nếu tài khoản đang hoạt động và vai trò của nó có quyền này."""
    if tai_khoan is None or not getattr(tai_khoan, "hoat_dong", False):
        return False
    return tai_khoan.vai_tro in QUYEN.get(quyen, ())


def yeu_cau_quyen(tai_khoan, quyen):
    if tai_khoan is None:
        raise LoiPhanQuyen("Bạn chưa đăng nhập.")
    if not co_quyen(tai_khoan, quyen):
        raise LoiPhanQuyen(f"Bạn không có quyền {MO_TA_QUYEN.get(quyen, quyen)}.")