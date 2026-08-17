import os
import qrcode
from PIL import Image, ImageDraw, ImageFont
from qrcode.constants import ERROR_CORRECT_M

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "output")

# Label dimensions: 5cm x 5cm @ 600 DPI = 1181 x 1181 px
LABEL_SIZE = 1181
PADDING = 40
BORDER_RADIUS = 30
BORDER_WIDTH = 8

# Font size constants
LABEL_FONT_SIZE = 130         # firma adı ve barkod no aynı boyut
FIRMA_FONT_MAX = LABEL_FONT_SIZE
FIRMA_FONT_MIN = 80           # çok uzun firma adları için minimum
BARKOD_FONT_SIZE = LABEL_FONT_SIZE

# Font search paths (Linux + Windows + macOS)
_FONT_CANDIDATES = [
    # Windows
    "C:/Windows/Fonts/arialbd.ttf",       # Arial Bold
    "C:/Windows/Fonts/calibrib.ttf",      # Calibri Bold
    "C:/Windows/Fonts/segoeui.ttf",       # Segoe UI (fallback)
    # Linux — Fedora/RHEL (Carlito)
    "/usr/share/fonts/google-carlito-fonts/Carlito-Bold.ttf",
    # Linux — Liberation Sans
    "/usr/share/fonts/liberation-sans-fonts/LiberationSans-Bold.ttf",
    "/usr/share/fonts/liberation-sans/LiberationSans-Bold.ttf",
    "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    # Linux — DejaVu Sans
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    # Linux — Ubuntu / Noto / Cantarell / Open Sans / GNU Free
    "/usr/share/fonts/truetype/ubuntu/Ubuntu-B.ttf",
    "/usr/share/fonts/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/google-noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/abattis-cantarell-fonts/Cantarell-Bold.otf",
    "/usr/share/fonts/cantarell/Cantarell-Bold.otf",
    "/usr/share/fonts/open-sans/OpenSans-Bold.ttf",
    "/usr/share/fonts/gnu-free/FreeSansBold.ttf",
    # macOS
    "/Library/Fonts/Arial Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
]

_FONT_REGULAR_CANDIDATES = [
    # Windows
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/calibri.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
    # Linux — Carlito
    "/usr/share/fonts/google-carlito-fonts/Carlito-Regular.ttf",
    # Linux — Liberation Sans
    "/usr/share/fonts/liberation-sans-fonts/LiberationSans-Regular.ttf",
    "/usr/share/fonts/liberation-sans/LiberationSans-Regular.ttf",
    "/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    # Linux — DejaVu / Ubuntu / Noto / Cantarell / Open Sans / GNU Free
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/ubuntu/Ubuntu-R.ttf",
    "/usr/share/fonts/noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/google-noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/abattis-cantarell-fonts/Cantarell-Regular.otf",
    "/usr/share/fonts/open-sans/OpenSans-Regular.ttf",
    "/usr/share/fonts/gnu-free/FreeSans.ttf",
    # macOS
    "/Library/Fonts/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
]


def _find_font(candidates: list) -> str | None:
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


_BOLD_FONT_PATH = _find_font(_FONT_CANDIDATES)
_REGULAR_FONT_PATH = _find_font(_FONT_REGULAR_CANDIDATES)


def _get_font(path: str | None, size: int) -> ImageFont.FreeTypeFont:
    if path:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            pass
    return ImageFont.load_default(size=size)


def _rounded_rect(draw: ImageDraw.ImageDraw, xy, radius: int, outline, width: int):
    x0, y0, x1, y1 = xy
    draw.rounded_rectangle([x0, y0, x1, y1], radius=radius, outline=outline, width=width)


def _fit_font_size(draw: ImageDraw.ImageDraw, text: str, max_width: int, font_path: str | None,
                   max_size: int, min_size: int) -> ImageFont.FreeTypeFont:
    for size in range(max_size, min_size - 1, -2):
        font = _get_font(font_path, size)
        bbox = draw.textbbox((0, 0), text, font=font)
        if bbox[2] - bbox[0] <= max_width:
            return font
    return _get_font(font_path, min_size)


def _truncate_text(draw: ImageDraw.ImageDraw, text: str, max_width: int,
                   font: ImageFont.FreeTypeFont) -> str:
    bbox = draw.textbbox((0, 0), text, font=font)
    if bbox[2] - bbox[0] <= max_width:
        return text
    # Kısalt ve "…" ekle
    while len(text) > 1:
        text = text[:-1]
        candidate = text.rstrip() + "…"
        bbox = draw.textbbox((0, 0), candidate, font=font)
        if bbox[2] - bbox[0] <= max_width:
            return candidate
    return text


class LabelGenerator:
    def __init__(self, output_dir: str = OUTPUT_DIR):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def generate(self, row: dict) -> Image.Image:
        qr_text = row.get("QR_Metni", "")

        # QR kod üret — str göndermek gerekir; qrcode bytes aldığında Byte-mode seçer
        # ve ECI marker olmadan UTF-8 garantisi olmaz. str ile otomatik uygun mod seçilir.
        qr = qrcode.QRCode(
            version=None,
            error_correction=ERROR_CORRECT_M,
            box_size=10,
            border=2,
        )
        qr.add_data(qr_text)
        qr.make(fit=True)
        qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGB")

        # Tuval oluştur
        label = Image.new("RGB", (LABEL_SIZE, LABEL_SIZE), "white")
        draw = ImageDraw.Draw(label)

        # Kenarlık
        _rounded_rect(
            draw,
            [BORDER_WIDTH // 2, BORDER_WIDTH // 2, LABEL_SIZE - BORDER_WIDTH // 2, LABEL_SIZE - BORDER_WIDTH // 2],
            radius=BORDER_RADIUS,
            outline="#222222",
            width=BORDER_WIDTH,
        )

        inner_width = LABEL_SIZE - 2 * PADDING

        # --- Üst: Firma adı ---
        firma = row.get("Firma", "").upper()
        firma_font = _fit_font_size(draw, firma, inner_width, _BOLD_FONT_PATH, FIRMA_FONT_MAX, FIRMA_FONT_MIN)
        firma = _truncate_text(draw, firma, inner_width, firma_font)
        firma_bbox = draw.textbbox((0, 0), firma, font=firma_font)
        firma_w = firma_bbox[2] - firma_bbox[0]
        firma_h = firma_bbox[3] - firma_bbox[1]
        firma_x = (LABEL_SIZE - firma_w) // 2
        firma_y = PADDING + 30
        draw.text((firma_x, firma_y), firma, fill="#111111", font=firma_font)

        # --- Orta: QR kod ---
        firma_bottom = firma_y + firma_h + 20

        barkod_font = _get_font(_BOLD_FONT_PATH, BARKOD_FONT_SIZE)
        barkod_text = row.get("BarkodNo", "")
        barkod_bbox = draw.textbbox((0, 0), barkod_text, font=barkod_font)
        barkod_h = barkod_bbox[3] - barkod_bbox[1]

        qr_area_top = firma_bottom
        qr_area_bottom = LABEL_SIZE - PADDING - barkod_h - 20
        qr_area_h = qr_area_bottom - qr_area_top
        qr_area_w = inner_width

        qr_size = min(qr_area_w, qr_area_h) - 20
        qr_resized = qr_img.resize((qr_size, qr_size), Image.LANCZOS)
        qr_x = (LABEL_SIZE - qr_size) // 2
        qr_y = qr_area_top + (qr_area_h - qr_size) // 2
        label.paste(qr_resized, (qr_x, qr_y))

        # --- Alt: BarkodNo ---
        barkod_bbox2 = draw.textbbox((0, 0), barkod_text, font=barkod_font)
        barkod_w = barkod_bbox2[2] - barkod_bbox2[0]
        barkod_x = (LABEL_SIZE - barkod_w) // 2
        barkod_y = LABEL_SIZE - PADDING - barkod_h - 10
        draw.text((barkod_x, barkod_y), barkod_text, fill="#111111", font=barkod_font)

        qr_img.close()
        return label

    def save(self, row: dict) -> str:
        img = self.generate(row)
        barkod = row.get("BarkodNo", "unknown").replace("/", "_").replace("\\", "_")
        path = os.path.join(self.output_dir, f"{barkod}.png")
        img.save(path, "PNG", dpi=(600, 600))
        img.close()
        return path