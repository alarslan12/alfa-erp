# ALFA PDF Multi-Tool 0.2.2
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

## 0.2.2 — Baskıya Hazırla (Q85 + QR)

1. **Baskıya Hazırla** aracını seçip kitap klasörünü seçin. Başlatıldığında yerinde güncelleme için onay alınır.
2. Her PDF sayfasının JPEG kalite tablosu, 4:4:4 alt örnekleme ve fiziksel 300 PPI değerleri denetlenir. Zaten Q85 olan sayfalar yeniden kodlanmaz.
3. Son yüzde mevcut ALFA QR düzeni ve sayfa sayısı doğrulanır. Eksikse QR eklenir; eski doğrulanabilen ALFA QR düzeni yenilenir. Son QR alanına gerçek toplam PDF sayfa adedi **yalnız rakam olarak** yazılır (kapak, not ve QR sayfası dahil).
4. Sayfa adedini çift tutmak için önceki QR kuralları korunur. Yalnız değişen kitaplar kaynak klasörde güncellenir; orijinali aynı klasörün `ALFA_YEDEK/işlem-kodu/` altında tutulur. Hazır kitapların dosya içeriği ve değişiklik tarihi korunur.
5. Son QR sayfası ve sayfa adedi doğrulanamazsa veya eski ALFA işareti belirsizse kaynak değiştirilmez; `ALFA_Rapor` altında kontrol listesi ve işlem günlüğü oluşur. Farklı QR tasarımları evrensel QR tanıma garantisine sahip değildir. Şifreli/formlu PDF'ler, belirsiz eski damgalar elle kontrol edilir.
6. Q85 algılama tam JPEG kalite tablolarını denetler. Farklı kodlayıcıdan gelen benzer ama eşleşmeyen Q85 tabloları yeniden işlenebilir. Yeni üretilen QR sayfası da Q85/300 PPI'dır. Q85 mevcut OCR katmanını taşıyan zaten uygun sayfalara dokunmaz; yeni raster dönüşümünde metin katmanı kaybolabilir.

## 0.2.1 — Akıllı Netleştirme / OCR (0.2.2 içinde)

- Varsayılan hafif profil, kontrollü koyulaştırma ve ince metne kısmi kalınlık verir. Seviyeler 1–3. Manuel koyulaştırma/kalınlaştırma, profil kapatıldığında kullanılabilir.
- Ayrı tarama gölgesi, silik leke, kâğıt tonu azaltma (1–2); renkli şemaları korumayı hedefler. Eğik yazı için küçük açı düzeltmesi; OCR yön modeli yeterli güven verdiğinde 90°/180° düzeltme. Ağır lekeler, delikler ve tablo/şekil yönleri için kullanıcı kontrolü gerekir.
- OCR metin kutularında koyu gliflerin kapalı vektör konturları çizilir; orijinal görünen yazı OCR tahminleriyle değiştirilmez. Aranabilir PDF için ayrıca görünmez Unicode metin katmanı üretilir.
- Türkçe + İngilizce / Türkçe / İngilizce dil seçimi. **OCR ilk kullanımında** `OCR_KUR.cmd` veya ayarlardaki OCR kur düğmesiyle Tesseract 5 ve dil paketleri yüklenir. İnternet yalnız kurulumda gereklidir; PDF'ler yerelde işlenir. OCR, vektör ve OCR yön seçeneklerini kapatarak netleştirme motorunu kurulum olmadan kullanabilirsiniz.
- Full-Course Q85 sonrası kırpma onayından sonra OCR seçiliyse son A4 PDF aranabilir metin katmanıyla kaydedilir. Çıktı görseli Q85 kalır; vektör ara aşamada kullanılır. Online2PDF'nin özel algoritması değildir.

## 0.2.0 — PDF Crop, Optimization, Full-Course

- **PDF Crop:** Sayfalar arasında gezinin, mavi dikdörtgeni sürükleyin veya köşelerinden büyütüp küçültün. Mevcut sayfaya uygulanır; tek, çift veya tüm sayfalara kopyalayabilirsiniz. 90° sağ/sol döndürme ve sıfırlama vardır. Yerel PDF sayfa kutuları değiştirilir; metin ve vektör kalite kaybı olmaz. Bu işlem bir güvenli redaksiyon değildir.
- **Optimization:** 300/400/600 ppi; 0–6 arka plan beyazlatma, 0–6 koyu metin, 0–2 kalınlaştırma, keskinleştirme, renk tersleme, küçük açı düzeltme, isteğe bağlı vektör izleme. Vektör izleme nötr koyu piksel alanlarını PDF dikdörtgen yollarına çevirir; fotoğrafları zorlamaz ve OCR değildir. Online2PDF'nin yayımladığı seçeneklerden esinlenmiş bağımsız yerel motordur; sağlayıcının kapalı algoritması/API'si kullanılmaz ve eşdeğer çıktı garanti edilmez. Grafik ve resim içeren kitaplarda düşük seviyeler önerilir.
- **Full-Course:** PDF başında sayısal kod olmalı (tek dosyada elle de girilebilir); Excel'de Sıra No + Kitap Adı sütunları ve KAPAKLAR içinde aynı sayısal kodla başlayan tek JPG/PNG gerekir. Excel .xlsx veya .csv olabilir. Eksik/çoklu eşleşme, yinelenen hedef ve kaynak hatası güvenli biçimde atlanır ve günlükte belirtilir.
- Ayarlar bir defa seçilir ve yerelde hatırlanır. En fazla 84 sayfalık parçalar optimize edilir; sırası korunarak birleştirilir, Q85/300 ppi yapılır. Yatay sayfa düzeltme seçiliyse saat yönünde 90° çevrilir. 0.2.1 ve sonrasında ayrıca OCR yön tespiti isteğe bağlıdır; belirsiz yönler önizlemede kullanıcı tarafından düzeltilir.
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
