"""Quản lý danh sách học bổng."""

from config import DUONG_DAN_HOC_BONG
from models.hoc_bong import HocBong
from services.luu_tru_json import LuuTruJSON


class QuanLyHocBong:
    def __init__(self, duong_dan=DUONG_DAN_HOC_BONG):
        self.__luu_tru = LuuTruJSON(duong_dan)
        self.danh_sach = []
        self.doc_du_lieu()

    def doc_du_lieu(self):
        self.danh_sach = [HocBong.from_dict(d) for d in self.__luu_tru.doc()]

    def luu_du_lieu(self):
        self.__luu_tru.ghi([hb.to_dict() for hb in self.danh_sach])

    @staticmethod
    def _kiem_tra(hb):
        if not str(hb.ma_hoc_bong).strip() or not str(hb.ten_hoc_bong).strip():
            raise ValueError("Mã và tên học bổng không được để trống.")
        if hb.gia_tri <= 0 or hb.so_suat < 1:
            raise ValueError("Giá trị phải lớn hơn 0 và số suất ít nhất là 1.")
        if not 0 <= hb.gpa_toi_thieu <= 4:
            raise ValueError("GPA tối thiểu phải từ 0 đến 4.")
        if not 0 <= hb.diem_ren_luyen_toi_thieu <= 100:
            raise ValueError("Điểm rèn luyện tối thiểu phải từ 0 đến 100.")
        if not 0 <= hb.diem_mon_toi_thieu <= 10:
            raise ValueError("Điểm môn tối thiểu phải từ 0 đến 10.")
        if hb.ngay_bat_dau or hb.ngay_ket_thuc:
            if hb.doc_ngay(hb.ngay_bat_dau) > hb.doc_ngay(hb.ngay_ket_thuc):
                raise ValueError("Ngày bắt đầu phải trước ngày kết thúc.")

    def tim_hoc_bong(self, ma_hoc_bong):
        ma = str(ma_hoc_bong).strip()
        return next((hb for hb in self.danh_sach if hb.ma_hoc_bong == ma), None)

    def them_hoc_bong(self, hoc_bong):
        self._kiem_tra(hoc_bong)
        if self.tim_hoc_bong(hoc_bong.ma_hoc_bong):
            raise ValueError("Mã học bổng đã tồn tại.")
        self._thay_danh_sach(self.danh_sach + [hoc_bong])

    def sua_hoc_bong(self, hoc_bong):
        """Thay học bổng cùng mã bằng đối tượng mới."""
        self._kiem_tra(hoc_bong)
        if self.tim_hoc_bong(hoc_bong.ma_hoc_bong) is None:
            raise ValueError("Không tìm thấy học bổng.")
        self._thay_danh_sach([hoc_bong if hb.ma_hoc_bong == hoc_bong.ma_hoc_bong else hb
                              for hb in self.danh_sach])

    def xoa_hoc_bong(self, ma_hoc_bong, co_ho_so=None):
        hb = self.tim_hoc_bong(ma_hoc_bong)
        if hb is None:
            raise ValueError("Không tìm thấy học bổng.")
        if co_ho_so and co_ho_so(hb.ma_hoc_bong):
            raise ValueError("Học bổng đã có hồ sơ, không được xóa.")
        self._thay_danh_sach([x for x in self.danh_sach if x is not hb])

    def _thay_danh_sach(self, moi):
        cu, self.danh_sach = self.danh_sach, moi
        try:
            self.luu_du_lieu()
        except Exception:
            self.danh_sach = cu  # ghi lỗi thì hoàn tác
            raise

    def hien_thi_danh_sach(self):
        if not self.danh_sach:
            print("Danh sách học bổng trống!")
        for hb in self.danh_sach:
            hb.hien_thi()
            print("------------------------")

    def tong_quy(self):
        return sum(hb.tong_gia_tri for hb in self.danh_sach)

    def tong_so_suat(self):
        return sum(hb.so_suat for hb in self.danh_sach)
