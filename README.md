# QR Etiket Üretici

Demirbaş sayım sistemi için QR kod etiket üretici. Excel tablosundaki ürün verilerinden 5cm × 5cm baskıya hazır QR etiketler üretir.

## Kurulum

```bash
pip install -r requirements.txt
python3 main.py
```

**Gereksinimler:** Python 3.10+, PyQt6, openpyxl, qrcode, Pillow

## Kullanım

1. **Excel Dosyası Seç** butonuna tıkla → `BarTender_Barkod.xlsx` yükle
2. Filtrele: Firma / KAT / Mahal dropdown veya metin arama
3. **▶ QR Üret** → seçili satırlar için `output/` klasörüne PNG üretilir
4. **🖨 Yazdır** → sistem yazıcısı seç, kağıt boyutu otomatik 50mm × 50mm ayarlanır

## Excel Formatı

Sayfa: `Demirbas_Etiket_Listesi`

| Sütun | Alan |
|-------|------|
| A | Firma |
| B | KAT |
| C | Mahal |
| D | BarkodNo *(zorunlu)* |
| E | MalzemeCinsi |
| F | Marka |
| G | Model |
| H | SeriNo |
| I | Renk |

## Çıktı

- `output/{BarkodNo}.png` — 1181 × 1181 px @ 600 DPI (5cm × 5cm)
- `errors.log` — işlenemeyen satırlar

## Baskı Ayarı

Yazıcıda: kağıt boyutu **50mm × 50mm**, kenar boşluğu **0**. Uygulama bu ayarı otomatik yapar.

## Hata Günlüğü

Üretim sırasında hata çıkan satırlar `errors.log` ve **Hata Günlüğü** sekmesinde listelenir. Baskıdan önce hatalı satırlar uyarı diyaloğunda gösterilir; "Yine de Yazdır" ile hatalılar atlanarak devam edilir.