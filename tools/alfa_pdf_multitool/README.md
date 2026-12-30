# ALFA PDF Multi-Tool 0.2.0
Windows 10/11 x64, bağımsız PDF aracı. Ana ERP ve Suite kurulumuna bağlı değildir.

## İlk kurulum
1. ZIP'i tamamen bir klasöre çıkarın.
2. `ILK_KURULUM.cmd` dosyasına çift tıklayın. Windows'un yerleşik .NET Framework 4.7.2+ C# derleyicisi arayüzü oluşturur; ek Python kurulumu veya internet gerekmez.
3. Masaüstü veya Başlat menüsündeki **ALFA PDF Multi-Tool** simgesinden açın. Uygulama `%LOCALAPPDATA%\ALFA_PDF_MultiTool` içine kurulur. Yönetici yetkisi gerekmez.

İlk kurulum sonrasında ZIP klasörünü taşımak/silmek uygulamayı etkilemez. Güncelleme öncesinde uygulamayı kapatın. Mevcut kurulumdaki `ayarlar.json` ve isteğe bağlı `logo.png` korunur. Eski taşınabilir 0.1.0'dan kişiselleştirilmiş ayar/logo taşımak isterseniz ilk kurulumdan önce yeni pakette bunları değiştirin.

## Kullanım
İşlemi seçin, dosya veya klasör seçip Başlat'a basın. Sürükle-bırak desteklenir. Klasör seçiminde alt klasörler taranır. Çıktılar seçilen klasörün veya ilk dosyanın yanında ALFA_Cikti altında kaydedilir. Mevcut hedefler atlanır; yenilemek için eski çıktıyı taşıyın. Durdurma mevcut adım bittiğinde uygulanır.

- **Görsel → PDF:** Her görsel oranı korunarak dikey A4'e sığar; çok kareli dosyalarda ilk kare.
- **PDF → JPEG:** Her sayfa 300 ppi, JPEG 95.
- **Q85:** 300 ppi, JPEG 85, 4:4:4. Kayıplıdır; metin seçimi, arama ve bağlantılar baskı kopyasında kaybolur. Orijinalleri saklayın.
- **QR son sayfa:** Q85 klasörü de seçilebilir. Bağlantılar ayarlar.json içinde, isteğe bağlı logo.png uygulama yanında bulunur. Son yüz tekse bir sayfa eklenir; çiftse boş sayfa veya uygun alan kullanılır. Yer yoksa not ve QR sayfası eklenir. Çok açık renkli içerikler boş algılanabilir; seri baskıdan önce QR'ları kontrol edin.

## 0.2.0 — PDF Crop, Optimization, Full-Course

- **PDF Crop:** Sayfalar arasında gezinin, mavi dikdörtgeni sürükleyin veya köşelerinden büyütüp küçültün. Mevcut sayfaya uygulanır; tek, çift veya tüm sayfalara kopyalayabilirsiniz. 90° sağ/sol döndürme ve sıfırlama vardır. Yerel PDF sayfa kutuları değiştirilir; metin ve vektör kalite kaybı olmaz. Bu işlem bir güvenli redaksiyon değildir.
- **Optimization:** 300/400/600 ppi; 0–6 arka plan beyazlatma, 0–6 koyu metin, 0–2 kalınlaştırma, keskinleştirme, renk tersleme, küçük açı düzeltme, isteğe bağlı vektör izleme. Vektör izleme nötr koyu piksel alanlarını PDF dikdörtgen yollarına çevirir; fotoğrafları zorlamaz ve OCR değildir. Online2PDF'nin yayımladığı seçeneklerden esinlenmiş bağımsız yerel motordur; sağlayıcının kapalı algoritması/API'si kullanılmaz ve eşdeğer çıktı garanti edilmez. Grafik ve resim içeren kitaplarda düşük seviyeler önerilir.
- **Full-Course:** PDF başında sayısal kod olmalı (tek dosyada elle de girilebilir); Excel'de Sıra No + Kitap Adı sütunları ve KAPAKLAR içinde aynı sayısal kodla başlayan tek JPG/PNG gerekir. Excel .xlsx veya .csv olabilir. Eksik/çoklu eşleşme, yinelenen hedef ve kaynak hatası güvenli biçimde atlanır ve günlükte belirtilir.
- Ayarlar bir defa seçilir ve yerelde hatırlanır. En fazla 84 sayfalık parçalar optimize edilir; sırası korunarak birleştirilir, Q85/300 ppi yapılır. Yatay sayfa düzeltme seçiliyse saat yönünde 90° çevrilir. Ters yönde veya portre içinde yan yatmış metinler önizlemede kullanıcı tarafından düzeltilmelidir; otomatik yön tespiti OCR temelli değildir.
- Her kitap için kırpma onayı alınır. Kırpılan alanlar fiziksel olarak çıkarılır; kalan içerik oranı korunarak dikey A4'e ortalanır, A4 kapak başa eklenir. Sonuç varsayılan Masaüstü/ALFA İşlem klasörüne örn. `100 DUSAK Konu ADÇ Radyoloji.pdf` olarak yazılır. Q85 yeniden örnekleme kayıplıdır. Kaynak ve kapak dosyaları değiştirilmez. Var olan çıktılar ezilmez.
- **Yeni araçlar çevrimdışı çalışır.** Orijinal ve kapaklar hiçbir siteye yüklenmez. Online işlem veya servis kotası yoktur.

## 0.1.1
- Özgün ALFA uygulama simgesi, daha okunaklı Segoe UI, büyütülebilir düzen, seçili araca metinle vurgu ve yüksek kontrast.
- PerMonitorV2 DPI desteği, Windows uyumluluk manifesti; uygulama başlangıç ekranına sığar.
- Masaüstü/Başlat kısayolları ve yerel kullanıcı kurulumu.
- Dosya/sayfa ilerlemesi birlikte gösterilir. Python PDF motorları ve QR sayfa tasarımı değişmedi.

## Geliştirme ve test
Yerel Git dalı: dev/alfa-pdf-tools. Geçmiş source.bundle içinde. `build.cmd` arayüzü Windows üzerinde derler; `ALFA_PDF.exe --check` pencereyi PNG olarak yakalar, `ALFA_PDF.exe --test "C:\test"` Q85 örnek çalışmasını günlüğe yazar. `runtime\python.exe test_tools.py` dört işlem motorunu test eder. Windows'ta %100, %125, %150 ve %200 ölçeklerde görsel kontrol ayrıca yapılmalıdır.

Hata bildiriminde sürüm, işlem, Windows ekran ölçeği ve ilgili islem.log satırını belirtin. Günlükler yereldir.

GitHub kaynak kopyasında ayarlar.example.json dosyasını ayarlar.json olarak kopyalayın. Windows runtime ve kullanıcı ayarları özel ZIP içinde kalır.
