# QR Kod Üretici - Proje Planı

## Genel Bakış

Bu uygulama **demir baş (demirbaş) sayım sistemi** için geliştirilmektedir. Şirkete ait masa, bilgisayar, ekipman gibi tüm demirbaş ürünler Excel tablosunda kayıt altında tutulmaktadır. Her ürün için QR kod etiketi üretilip fiziksel olarak ürünün üzerine yapıştırılacaktır. QR kod okutulduğunda ürüne ait tüm bilgiler (firma, kat, mahal, barkod no, malzeme cinsi, marka, model, seri no, renk) telefon ekranında okunabilir biçimde görüntülenecektir.

**Kaynak dosya:** `/home/dogukan/Documents/github/qr-generator/BarTender_Barkod.xlsx`

## Referans Etiket Tasarımı

Referans görsele göre etiket yapısı (5cm x 5cm):

```
┌─────────────────────┐
│                     │
│     FİRMA ADI       │  ← Üstte firma/şirket adı (büyük harf)
│                     │
│    ┌─────────┐      │
│    │  QR KOD │      │  ← Ortada QR kod
│    └─────────┘      │
│                     │
│     12345678        │  ← Altta numara/kod
│                     │
└─────────────────────┘
```

## Gereksinimler

### Girdi
- Excel dosyası: `BarTender_Barkod.xlsx`
- Aktif sayfa: `Demirbas_Etiket_Listesi`
- Toplam sütunlar (A–K):

| Sütun | Ad | Açıklama |
|-------|----|----------|
| A | Firma | Şirket adı — etikette üstte gösterilir |
| B | KAT | Bulunduğu kat |
| C | Mahal | Oda / bölüm adı |
| D | BarkodNo | Barkod numarası — etikette altta gösterilir |
| E | MalzemeCinsi | Ürün türü (masa, bilgisayar vb.) |
| F | Marka | Marka adı |
| G | Model | Model bilgisi |
| H | SeriNo | Seri numarası |
| I | Renk | Renk bilgisi |
| J | Adet | Adet |
| K | QR_Metni | Excel formülü — kodla yeniden üretilecek |

> **Not:** `QR_Metni` sütunu Excel'de `="FİRMA: "&A2&CHAR(10)&...` şeklinde formül içeriyor.
> `openpyxl` bu formülün hesaplanmış değerini okuyamaz, bu nedenle Python'da
> A–I sütunlarından QR metni programatik olarak oluşturulacak.

### Çıktı
- Her Excel satırı için **ayrı bir etiket dosyası** üretilir
- Etiket boyutu: **5cm x 5cm** — bu aynı zamanda kağıt boyutudur (A4 değil)
- Baskıya hazır çözünürlük: **600 DPI → 1181 x 1181 px**
- Binlerce satır için binlerce dosya üretilecek, performans gözetilmeli
- Çıktı formatı ikincil öneme sahip; öncelik doğrudan yazıcıdan basılabilir olmak

## Teknik Plan

### Kullanılacak Kütüphaneler (Python)
- `openpyxl` — Excel okuma
- `qrcode` — QR kod üretimi
- `Pillow (PIL)` — Görsel oluşturma ve metin ekleme

### Adımlar

1. **Excel Okuma**
   - `Demirbas_Etiket_Listesi` sayfasını oku
   - Başlık satırını atla, her satırı sözlük olarak işle
   - Binlerce satır için satır satır işleme (bellek dostu)

2. **QR Metni Oluşturma (Python'da)**
   - `QR_Metni` sütunundaki formül okunmaz; Python'da A–I sütunlarından metin üret:
     ```
     FİRMA: {Firma}\nKAT: {KAT}\nMahal: {Mahal}\nBarkodNo: {BarkodNo}\n...
     ```
   - UTF-8 kodlaması zorunlu (Türkçe karakter desteği)

3. **QR Kod Üretimi**
   - Hata düzeltme seviyesi: `M` (veri uzun olduğu için)
   - `qrcode` ile PIL Image olarak üret (diske yazmadan bellek üzerinde tut)

4. **Etiket Tasarımı (Pillow)**
   - Tuval: 1181 x 1181 px (5cm x 5cm @ 600 DPI), beyaz arka plan
   - İnce yuvarlak köşeli kenarlık (referans görseldeki gibi)
   - Üst: `Firma` alanı — büyük harf, ortalı
   - Orta: QR kod görüntüsü — ortalı, etikete orantılı
   - Alt: `BarkodNo` — ortalı

5. **Toplu Baskı Çıktısı**
   - Her satır → `output/{BarkodNo}.png` olarak kaydet
   - İlerleme göstergesi (her 100 kayıtta bir konsola yaz)
   - Hatalı satırları atla, log dosyasına yaz (`errors.log`)

### Baskı Akışı

```
Excel (binlerce satır)
       ↓
   main.py çalıştır
       ↓
output/ klasörü → binlerce .png dosyası (her biri 5cm x 5cm @ 600 DPI)
       ↓
Yazıcı ayarları: kağıt boyutu = 5cm x 5cm, kenar boşluğu = 0
       ↓
Topluca yazdır → fiziksel etiketler ürünlerin üzerine yapıştırılır
```

> **Önemli:** Her dosya kendi başına tam bir etiket sayfasıdır.
> Yazıcıda kağıt boyutu 5cm x 5cm olarak ayarlanmalı, A4'e dizim yapılmayacak.

## Klasör Yapısı

```
qr-generator/
├── plan.md
├── main.py                        ← Ana script
├── BarTender_Barkod.xlsx          ← Kaynak Excel (binlerce satır)
├── output/
│   ├── 201335.png                 ← Her etiket BarkodNo ile adlandırılır
│   ├── 201336.png
│   └── ...                        ← Binlerce dosya
└── errors.log                     ← İşlenemeyen satırlar buraya yazılır
```

## QR Kod İçeriği ve Okunabilirlik

### QR Metninin Oluşturulması
`QR_Metni` sütunundaki Excel formülü Python'da şu şekilde yeniden üretilecek:

```
FİRMA: {Firma}
KAT: {KAT}
Mahal: {Mahal}
BarkodNo: {BarkodNo}
MalzemeCinsi: {MalzemeCinsi}
Marka: {Marka}
Model: {Model}
SeriNo: {SeriNo}
Renk: {Renk}
```

Satırlar `\n` (newline) ile ayrılacak; QR okuyucular bu formatı satır satır görüntüler.

### Telefon Ekranında Düzgün Görünüm Gereksinimleri

QR kod okutulduğunda kullanıcının telefonunda (QR okuyucu uygulamasında) içerik **okunabilir ve anlamlı** görünmelidir. Bunun için:

1. **Karakter Kodlaması — UTF-8**
   - QR kod UTF-8 olarak üretilmeli
   - Türkçe karakterler (ş, ğ, ü, ö, ç, ı, İ vb.) bozulmadan görünmeli
   - `qrcode` kütüphanesi varsayılan olarak UTF-8 destekler, bu doğrulanacak

2. **İçerik Formatı**
   - `QR_Metni` verisi olduğu gibi QR koda yazılacak (ham metin)
   - Eğer veri çok uzunsa QR yoğunluğu artar → hata düzeltme seviyesi `M` (15%) kullanılacak
   - Çok kısa veriler için `L` (7%) seviyesi yeterli

3. **QR Versiyon Seçimi**
   - Veri uzunluğuna göre otomatik versiyon seçimi (`qrcode` bunu otomatik yapar)
   - Maksimum veri sığdırmak için `box_size` ve `border` optimize edilecek

4. **Test Edilecek QR Okuyucular**
   - iOS yerleşik kamera uygulaması
   - Android yerleşik kamera / Google Lens
   - Üçüncü parti QR okuyucu uygulamaları

### Örnek Akış (Gerçek Veri)

```
Excel satırı:
  Firma       : KELLONOVA
  KAT         : Merkez
  Mahal       : Bilgi Islem
  BarkodNo    : 201336
  MalzemeCinsi: Bilgisayar
  Marka       : Dell
  Model       : Optiplex 310
  SeriNo      : SN12345
  Renk        : Siyah

→ QR kod içeriği (telefonda görünen):
  FİRMA: KELLONOVA
  KAT: Merkez
  Mahal: Bilgi Islem
  BarkodNo: 201336
  MalzemeCinsi: Bilgisayar
  Marka: Dell
  Model: Optiplex 310
  SeriNo: SN12345
  Renk: Siyah

→ Etiket görünümü (baskı, 5cm x 5cm):
  ┌──────────────────┐
  │    KELLONOVA     │  ← Firma adı
  │    [QR KOD]      │  ← QR kod
  │     201336       │  ← BarkodNo
  └──────────────────┘
```

## GUI — Arayüz Tasarımı

### Tech Stack Kararı: PyQt6

**Seçim gerekçesi:**
- `QPrinter` + `QPrintDialog` → Linux/CUPS üzerinden yazıcıya doğrudan erişim, yazıcı kontrol sayfası (kopya sayısı, yazıcı seçimi) yerleşik
- `QTableView` + `QSortFilterProxyModel` → binlerce satır için performanslı tablo + anlık filtreleme
- `QProgressBar` + `QThread` → UI donmadan arka planda toplu üretim
- `QFileDialog` → işletim sistemi dosya seçici
- PyQt6 styling (`QSS`) → referans görsele uygun temiz, profesyonel görünüm
- Tek bağımlılık; tkinter'dan çok daha yetenekli

**Baskı kütüphanesi:** `PyQt6.QtPrintSupport` (QPrinter, QPrintDialog, QPrinterInfo)
- Sistemdeki tüm CUPS yazıcılarını listeler
- Kağıt boyutunu programatik olarak 5cm x 5cm ayarlar
- Yazıcı kontrol sayfasını (kopya, renk, oryantasyon) gösterir

---

### Ekranlar ve Bileşenler

#### 1. Ana Ekran (Main Window)

```
┌─────────────────────────────────────────────────────────────┐
│  QR Etiket Üretici                          [_] [□] [X]    │
├─────────────────────────────────────────────────────────────┤
│  [📂 Excel Dosyası Seç]  BarTender_Barkod.xlsx  [↺ Yenile] │
├──────────────┬──────────────────────────────────────────────┤
│  FİLTRELER   │  VERİ TABLOSU                               │
│  ─────────── │  ┌────┬──────────┬─────┬────────┬─────────┐ │
│  Firma: [▼]  │  │ #  │ Firma    │ KAT │ Mahal  │ Barkod  │ │
│  KAT:   [▼]  │  ├────┼──────────┼─────┼────────┼─────────┤ │
│  Mahal: [▼]  │  │ ✓  │KELLONOVA │Mrk. │Muhasebe│ 201335  │ │
│  Arama: [  ] │  │ ✓  │KELLONOVA │Mrk. │Bilgİş. │ 201336  │ │
│              │  │ ✓  │KELLONOVA │Mrk. │BilgİŞ. │ 201337  │ │
│  Seçili: 847 │  └────┴──────────┴─────┴────────┴─────────┘ │
│  Toplam: 1200│                                              │
├──────────────┴──────────────────────────────────────────────┤
│  ÖNİZLEME                                                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                  │
│  │KELLONOVA │  │KELLONOVA │  │KELLONOVA │  ← seçili ilk    │
│  │ [QR KOD] │  │ [QR KOD] │  │ [QR KOD] │    3 etiketin   │
│  │  201335  │  │  201336  │  │  201337  │    önizlemesi    │
│  └──────────┘  └──────────┘  └──────────┘                  │
├─────────────────────────────────────────────────────────────┤
│  [▶ QR Üret]  [🖨 Yazdır]  [📁 Çıktı Klasörünü Aç]        │
│  ████████████████░░░░░░░░░░  847 / 1200  %70               │
└─────────────────────────────────────────────────────────────┘
```

#### 2. Hata Günlüğü Paneli (alt kısımda ayrı sekme)

```
┌─────────────────────────────────────────────────────────────┐
│  [Üretim]  [Hata Günlüğü ⚠ 3]                              │
├─────────────────────────────────────────────────────────────┤
│  ⚠ Satır 45: BarkodNo boş — atlandı                        │
│  ⚠ Satır 112: Firma adı çok uzun (>30 karakter) — kısaltıldı│
│  ✗ Satır 203: QR oluşturulamadı — veri encode hatası       │
│                                     [errors.log'u Aç]       │
└─────────────────────────────────────────────────────────────┘
```

#### 3. Hata Uyarı Diyaloğu (Baskıdan Önce)

Kullanıcı "Yazdır" butonuna bastığında, eğer işlenemeyen / hatalı satırlar varsa **yazıcıya göndermeden önce** bir uyarı ekranı açılır:

```
┌──────────────────────────────────────────────────────┐
│  ⚠  Bazı Satırlarda Hata Var                        │
├──────────────────────────────────────────────────────┤
│  Aşağıdaki satırlar üretilemedi ve                  │
│  baskıya dahil edilmeyecek:                          │
│                                                      │
│  Satır 45  │ BarkodNo: -   │ Sebep: BarkodNo boş    │
│  Satır 112 │ BarkodNo: 201112 │ Sebep: Encode hatası│
│  Satır 203 │ BarkodNo: -   │ Sebep: Firma adı yok   │
│                                                      │
│  Geçerli etiket: 1497 / 1500                        │
│                                                      │
│  ┌─────────────────────┐  ┌────────────────────────┐ │
│  │ ✓ Yine de Yazdır   │  │ ✗ İptal Et             │ │
│  │  (1497 etiket)     │  │  (Excel'i düzenleyeyim)│ │
│  └─────────────────────┘  └────────────────────────┘ │
└──────────────────────────────────────────────────────┘
```

**Davranış:**
- "Yine de Yazdır" → hatalı satırları atlayarak geçerli 1497 etiketi yazıcıya gönderir
- "İptal Et" → diyalog kapanır, uygulama ana ekrana döner; kullanıcı Excel'ini düzenleyip tekrar yükleyebilir
- Hatalı satırlar errors.log'a yazılmaya devam eder (her iki seçimde de)
- Eğer hiç hata yoksa bu diyalog gösterilmez, doğrudan QPrintDialog açılır

#### 4. Baskı Diyaloğu (QPrintDialog)
- Sistemdeki yazıcılar listelenir (CUPS üzerinden)
- Kağıt boyutu: 50mm x 50mm (programatik ayar)
- Kopya sayısı, renk modu
- "Tüm seçili etiketleri yazdır" butonu

---

### GUI Bileşen Listesi

| Bileşen | PyQt6 Sınıfı | Amaç |
|---------|-------------|------|
| Ana pencere | `QMainWindow` | Kapsayıcı |
| Dosya seçici | `QFileDialog` | Excel yükleme |
| Veri tablosu | `QTableView` + `QStandardItemModel` | Satır listesi |
| Filtreleme | `QSortFilterProxyModel` + `QComboBox` | Firma/KAT/Mahal |
| Metin arama | `QLineEdit` | Anlık arama |
| Önizleme | `QScrollArea` + `QLabel` grid | İlk N etiket |
| Progress bar | `QProgressBar` | Üretim ilerlemesi |
| Arka plan iş | `QThread` + `pyqtSignal` | UI donmaz |
| Baskı | `QPrinter` + `QPrintDialog` | Yazıcı diyaloğu |
| Hata paneli | `QTextEdit` (read-only) | errors.log görüntüleme |
| Sekmeler | `QTabWidget` | Üretim / Hata Günlüğü |

---

### Filtreleme Mantığı

- **Firma, KAT, Mahal** → `QComboBox` dropdown; "Tümü" seçeneği varsayılan
- **Arama** → `QLineEdit`; BarkodNo, MalzemeCinsi, Marka, Model alanlarında anlık arama
- **Satır seçimi** → tabloda checkbox ile bireysel satır seçme / tümünü seç
- Filtreler kombineli çalışır; "Seçili: X / Toplam: Y" sayacı anlık güncellenir
- "Sadece hatalıları göster" toggle butonu

---

### Klasör Yapısı (Güncel)

```
qr-generator/
├── plan.md
├── main.py                  ← Uygulama giriş noktası
├── ui/
│   ├── main_window.py       ← Ana pencere UI
│   ├── preview_widget.py    ← Önizleme bileşeni
│   └── print_manager.py     ← QPrinter / baskı yönetimi
├── core/
│   ├── excel_reader.py      ← Excel okuma
│   ├── qr_generator.py      ← QR + etiket üretimi (Pillow)
│   └── worker.py            ← QThread arka plan işçisi
├── BarTender_Barkod.xlsx    ← Kullanıcının seçtiği Excel (proje dizinine kopyalanır)
├── output/                  ← Üretilen PNG etiketler
└── errors.log               ← Hata kayıtları
```

---

## Netleşen Kararlar

- [x] Çıktı formatı: **PNG** (yazıcıya doğrudan gönderilecek)
- [x] A4 dizimi yok — her dosya tek başına 5cm x 5cm etiket sayfası
- [x] Excel'deki 3 satır örnek; gerçek veri **binlerce satır**
- [x] Performans önemli — toplu üretim için optimize edilmeli
- [x] GUI: **PyQt6** (QPrinter ile Linux/CUPS baskı, QThread ile donmayan UI)
- [x] Excel seçilince proje dizinine kopyalanır (kaybolmaz)
- [x] Önizleme: seçili ilk 3-5 etiket gerçek zamanlı gösterilir
- [x] Filtreleme: Firma / KAT / Mahal dropdown + metin arama
- [x] Baskı: QPrintDialog ile sistem yazıcıları listelenir, 5cm x 5cm kağıt boyutu otomatik ayarlanır
- [x] Progress bar + QThread (UI donmaz)
- [x] Hata yönetimi: errors.log + GUI'de sekme olarak gösterim
- [x] Baskıdan önce hatalı satırlar uyarı diyaloğunda gösterilir
- [x] Kullanıcı "Yine de Yazdır" veya "İptal Et" seçeneğine sahip
- [x] İptal edilirse kullanıcı Excel'i düzenleyip tekrar yükleyebilir
- [x] Hata yoksa uyarı diyaloğu atlanır, direkt QPrintDialog açılır

---

## Uygulama Süreci

Adım adım geliştirme ve production hedefleri `TODO.md` dosyasında 18 phase halinde tanımlanmıştır.

| Milestone | Kapsamı | Durum |
|-----------|---------|-------|
| **MVP** | P0–P5 + P10: CLI üretim çalışır | ⬜ Bekliyor |
| **Alpha** | P6–P9: Tam GUI çalışır | ⬜ Bekliyor |
| **Beta** | P11–P16: Kararlı, test edilmiş | ⬜ Bekliyor |
| **v1.0 Production** | P17–P18: Paketlenmiş, dağıtılabilir | ⬜ Bekliyor |