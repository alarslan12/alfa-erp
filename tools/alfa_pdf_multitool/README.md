# ALFA PDF Multi-Tool 0.1.1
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

## 0.1.1
- Özgün ALFA uygulama simgesi, daha okunaklı Segoe UI, büyütülebilir düzen, seçili araca metinle vurgu ve yüksek kontrast.
- PerMonitorV2 DPI desteği, Windows uyumluluk manifesti; uygulama başlangıç ekranına sığar.
- Masaüstü/Başlat kısayolları ve yerel kullanıcı kurulumu.
- Dosya/sayfa ilerlemesi birlikte gösterilir. Python PDF motorları ve QR sayfa tasarımı değişmedi.

## Geliştirme ve test
Yerel Git dalı: dev/alfa-pdf-tools. Geçmiş source.bundle içinde. `build.cmd` arayüzü Windows üzerinde derler; `ALFA_PDF.exe --check` pencereyi PNG olarak yakalar, `ALFA_PDF.exe --test "C:\test"` Q85 örnek çalışmasını günlüğe yazar. `runtime\python.exe test_tools.py` dört işlem motorunu test eder. Windows'ta %100, %125, %150 ve %200 ölçeklerde görsel kontrol ayrıca yapılmalıdır.

Hata bildiriminde sürüm, işlem, Windows ekran ölçeği ve ilgili islem.log satırını belirtin. Günlükler yereldir.

GitHub kaynak kopyası: ayarlar.example.json dosyasını ayarlar.json olarak kopyalayıp kendi WhatsApp ve Telegram adreslerinizi doldurun. Windows runtime ve kullanıcı ayarları özel ZIP içinde kalır.
