import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://hocphi.huit.edu.vn"

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
JSON_FILE = DATA_DIR / "hoc_bong_huit.json"

TIMEOUT = (10, 30)

DANH_SACH_TRANG = [
    {
        "ten": "Học bổng khuyến khích học tập",
        "url": f"{BASE_URL}/hoc-bong-khuyen-khich-hoc-tap",
    },
    {
        "ten": "Học bổng tiếp sức đến trường",
        "url": f"{BASE_URL}/hoc-bong-tiep-suc-den-truong",
    },
    {
        "ten": "Học bổng thành tích ngoại khóa",
        "url": f"{BASE_URL}/hoc-bong-thanh-tich-ngoai-khoa",
    },
    {
        "ten": "Học bổng thủ khoa, á khoa đầu vào",
        "url": f"{BASE_URL}/hoc-bong-thu-khoa-a-khoa-dau-vao",
    },
    {
        "ten": "Học bổng sinh viên vượt khó",
        "url": f"{BASE_URL}/hoc-bong-sinh-vien-vuot-kho",
    },
]


class ScraperHocBongHUIT:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
        })

        DATA_DIR.mkdir(parents=True, exist_ok=True)

    def lay_noi_dung_trang(self, url):
        """
        Tải trang HUIT và lấy vùng nội dung chính.

        Trả về:
            (noi_dung_text, noi_dung_html)
        """
        response = self.session.get(url, timeout=TIMEOUT)
        response.raise_for_status()

        response.encoding = response.apparent_encoding or "utf-8"

        soup = BeautifulSoup(response.text, "html.parser")

        vung_noi_dung = (
            soup.select_one("div.content-wrapp")
            or soup.select_one("#content-main")
            or soup.select_one("#TopContent")
            or soup.select_one("main")
            or soup.body
        )

        if vung_noi_dung is None:
            raise ValueError("Không tìm thấy vùng nội dung trên trang.")

        # Loại bỏ các thành phần không cần thiết.
        for tag in vung_noi_dung.select(
            "script, style, iframe, nav, form, "
            "noscript, button, input, footer"
        ):
            tag.decompose()

        # Chuyển đường dẫn tương đối thành đường dẫn tuyệt đối.
        for tag in vung_noi_dung.find_all(
            ["a", "img", "source"]
        ):
            attribute = "href" if tag.name == "a" else "src"

            gia_tri = tag.get(attribute)

            if gia_tri:
                tag[attribute] = urljoin(url, gia_tri)

        # Lấy HTML để hiển thị định dạng.
        noi_dung_html = "".join(
            str(child) for child in vung_noi_dung.contents
        )

        # Lấy văn bản thuần để tìm kiếm.
        noi_dung_text = vung_noi_dung.get_text(
            separator="\n",
            strip=True
        )

        noi_dung_text = self._lam_sach_van_ban(noi_dung_text)

        if not noi_dung_text.strip():
            raise ValueError("Trang không có nội dung văn bản.")

        return noi_dung_text, noi_dung_html

    @staticmethod
    def _lam_sach_van_ban(text):
        if not text:
            return ""

        text = text.replace("\xa0", " ")
        text = text.replace("\r", "\n")

        # Xóa các dòng trống liên tiếp quá nhiều.
        cac_dong = [
            re.sub(r"[ \t]+", " ", dong).strip()
            for dong in text.splitlines()
        ]

        ket_qua = []
        dong_truoc_trong = False

        for dong in cac_dong:
            if dong:
                ket_qua.append(dong)
                dong_truoc_trong = False
            elif not dong_truoc_trong:
                ket_qua.append("")
                dong_truoc_trong = True

        return "\n".join(ket_qua).strip()

    def lam_sach_du_lieu(self, du_lieu):
        """
        Chuẩn hóa dữ liệu đọc từ JSON hoặc dữ liệu vừa thu thập.
        Giữ lại cả HTML và văn bản thuần.
        """
        ket_qua = []

        if not isinstance(du_lieu, list):
            return ket_qua

        for item in du_lieu:
            if not isinstance(item, dict):
                continue

            ten = str(item.get("ten_hoc_bong", "")).strip()
            noi_dung = self._lam_sach_van_ban(
                str(item.get("noi_dung", ""))
            )
            noi_dung_html = str(
                item.get("noi_dung_html", "")
            ).strip()

            if not ten:
                continue

            ket_qua.append({
                "ten_hoc_bong": ten,
                "noi_dung": noi_dung,
                "noi_dung_html": noi_dung_html,
                "url": str(item.get("url", "")).strip(),
                "ngay_cap_nhat": str(
                    item.get("ngay_cap_nhat", "")
                ).strip(),
            })

        return ket_qua

    def thu_thap_du_lieu(self):
        """
        Thu thập dữ liệu từ toàn bộ các trang học bổng HUIT.
        """
        danh_sach = []
        danh_sach_loi = []

        for trang in DANH_SACH_TRANG:
            ten_hoc_bong = trang["ten"]
            url = trang["url"]

            try:
                noi_dung, noi_dung_html = (
                    self.lay_noi_dung_trang(url)
                )

                danh_sach.append({
                    "ten_hoc_bong": ten_hoc_bong,
                    "noi_dung": noi_dung,
                    "noi_dung_html": noi_dung_html,
                    "url": url,
                    "ngay_cap_nhat": datetime.now().strftime(
                        "%d/%m/%Y %H:%M"
                    ),
                })

            except Exception as e:
                danh_sach_loi.append({
                    "ten_hoc_bong": ten_hoc_bong,
                    "url": url,
                    "loi": str(e),
                })

        return danh_sach, danh_sach_loi

    def luu_json(self, du_lieu):
        """
        Lưu dữ liệu học bổng vào file JSON.
        """
        DATA_DIR.mkdir(parents=True, exist_ok=True)

        du_lieu = self.lam_sach_du_lieu(du_lieu)

        with open(JSON_FILE, "w", encoding="utf-8") as file:
            json.dump(
                du_lieu,
                file,
                ensure_ascii=False,
                indent=4
            )

        return True

    def doc_json(self):
        """
        Đọc dữ liệu học bổng đã lưu.
        """
        if not JSON_FILE.exists():
            return []

        try:
            with open(JSON_FILE, "r", encoding="utf-8") as file:
                du_lieu = json.load(file)

            return self.lam_sach_du_lieu(du_lieu)

        except (json.JSONDecodeError, OSError):
            return []

    def dong_bo(self):
        """
        Tải dữ liệu mới từ website và lưu vào JSON.

        Nếu tải không thành công, sử dụng dữ liệu đã lưu
        để ứng dụng vẫn có thể hoạt động.
        """
        du_lieu_moi, danh_sach_loi = self.thu_thap_du_lieu()

        if du_lieu_moi:
            self.luu_json(du_lieu_moi)

            return {
                "du_lieu": du_lieu_moi,
                "loi": danh_sach_loi,
                "thanh_cong": True,
                "thong_bao": (
                    f"Đã cập nhật {len(du_lieu_moi)} "
                    "mục học bổng."
                ),
            }

        du_lieu_cu = self.doc_json()

        return {
            "du_lieu": du_lieu_cu,
            "loi": danh_sach_loi,
            "thanh_cong": False,
            "thong_bao": (
                "Không lấy được dữ liệu mới từ website. "
                "Đang sử dụng dữ liệu đã lưu."
            ),
        }

    def tim_kiem(self, tu_khoa):
        """
        Tìm kiếm học bổng theo tên hoặc nội dung.
        """
        tu_khoa = str(tu_khoa or "").strip().lower()

        du_lieu = self.doc_json()

        if not tu_khoa:
            return du_lieu

        ket_qua = []

        for item in du_lieu:
            ten = item.get("ten_hoc_bong", "").lower()
            noi_dung = item.get("noi_dung", "").lower()

            if tu_khoa in ten or tu_khoa in noi_dung:
                ket_qua.append(item)

        return ket_qua