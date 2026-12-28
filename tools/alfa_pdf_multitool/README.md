# ALFA PDF Multi-Tool 0.1.0
Windows x64 için taşınabilir geliştirme sürümü. ZIP’i yazılabilir bir klasöre çıkarın ve ALFA_PDF.exe dosyasını çalıştırın. İnternet ve ayrıca Python kurulumu gerekmez.

İşlemi seçin, dosya veya klasör seçip Başlat’a basın. Sürükleyip bırakabilirsiniz. Klasör seçiminde alt klasörler taranır. Seçilen klasörün veya ilk dosyanın yanında ALFA_Cikti altında işlem klasörü açılır. Mevcut hedefler atlanır. Yenilemek için eski çıktıyı taşıyın. Durdurma, devam eden adım bittiğinde uygulanır.

- Görsel → PDF her görseli oranını koruyarak dikey A4'e sığdırır. Çok kareli dosyalarda ilk kare kullanılır.
- PDF → JPEG her sayfayı 300 ppi, kalite 95 ile numaralı JPG olarak kaydeder.
- Q85 sayfa ölçüsünü koruyarak 300 ppi JPEG 85, 4:4:4 üretir. Kayıplıdır. Arama, bağlantı ve metin seçimi baskı kopyasında kaybolur. Orijinalleri saklayın.
- QR son sayfa için Q85 klasörünü seçebilirsiniz. Bağlantılar ayarlar.json içinde, isteğe bağlı logo.png uygulamanın yanında bulunur. Son yüz tek kalırsa bir sayfa eklenir. Çiftse boş sayfa veya uygun boş alan kullanılır. Yer yoksa not yaprağı ve QR sayfası eklenir. Çok açık renkli içerikler boş algılanabilir. Seri baskıdan önce örnek çıktıda QR kodlarını kontrol edin.

## Geliştirme
Yerel dal dev/alfa-pdf-tools. Ana ERP ile bağlantısı yoktur. Kaynaklar pakette. build.cmd arayüzü derler. runtime\python.exe test_tools.py örnekleri sınar. Hata takibi için sürüm, işlem, beklenen sonuç ve ilgili islem.log satırını kaydedin. Günlükler yereldir. Kaynak kitaplar paylaşılmaz.
[Geliştirme sohbeti](https://chatgpt.com/g/g-p-6aff74557be0819184bcf51e3577a9c7-alfa-erp-app/c/6b328a4f-2268-83ed-9f39-d2509627eecb)


GitHub kaynak kopyası: ayarlar.example.json dosyasını ayarlar.json olarak kopyalayıp kendi WhatsApp ve Telegram adreslerinizi doldurun. Windows runtime ve kullanıcı ayarları özel ZIP içinde kalır.
