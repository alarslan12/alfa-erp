# 0.3.0 doğrulama
- 16 Python motor/regresyon testi PASS (15 + yeni Full-Course İngilizce OCR) (test_course_tools, test_advanced, test_ocr_enhance, test_print_ready).
- Yeni testler: 85 sayfa 84+1; PDF ve PNG kapak; kaynak korunumu; Q85 + QR tekrarında baytları koruyan yeni sonuç klasörü; Full Course A4 ve kapak dahil son QR/parite doğrulaması.
- Önceki OCR testlerinde gerçek İngilizce Tesseract, görünmez aranabilir katman ve vektör/renk koruma test edildi. Türkçe dil verisi, gerçek kitaplar ve Windows C# derleme/arayüz/kurulum bu Linux ortamında doğrulanmadı.
- Bağımsız PDF sürümü; ERP/Suite, üretim RTDB/Hosting değiştirilmedi.

# 0.3.1 A4 Q85 + QR
- 12 print-ready / course motor testi PASS; masaüstü iş akışı için Letter → A4 ve birebir bypass testi ayrıca PASS.
- Karma A4, küçük dikey ve geniş yatay sayfalarda orantılı merkezleme; 300 ppi Q85 doğrulaması; hazır A4 JPEG baytları korunur. Eski standart ve kompakt QR, yeniden yerleştirme, toplam sayfa adedi, çift son yüz ve tekrar işlememe doğrulandı.
- Windows UI ve gerçek yazıcı testi yapılmadı. A4 dikey tercih edildi; yatay içerik kesilmeden sığdırılır.

# 0.3.2 Kapak ekle/değiştir
- 7 course-workflow motor testi PASS; PDF ve PNG kapak, ilk sayfa değişimi, yeni sayfa ekleme, OCR görünmez metin katmanı, iç JPEG akışı ve içerik akışı bayt eşitliği, metadata ve yer imleri, sayfa adedi, eşleşmeyen ve çift kapak kodları, onaylı yerinde güncelleme.
- İç sayfalar rasterize edilmez. Dosya PDF yapısı yeniden yazıldığı için toplam boyut birebir aynı olmayabilir.
- Windows C# derleme/arayüz ve gerçek kitap koleksiyonu testi bekliyor.

# 0.3.2 Kalıcı OCR → baskı klasörü aktarımı
- 15 print-ready/course regresyon testi PASS + ayrı yerel önbellek testi PASS (16 toplam).
- Eski hazır hedefi bayt/mtime değişmeden atlama, yeni kaynak aktarımı, kaynağın değişmesi ile hedefi yenileme, geçersiz hedefi onarma, kaynak/hedef aynı klasörü engelleme, ilgisiz hedefi koruma.
- Yerel uygulama önbelleğinde boyut/değişiklik zamanı ve bağlantı kontrolü; doğrulanmış değişmeyen hedef tekrar okunmaz; eski hedefin OCR başlangıç sürümü yerelde kaydedilir.
- PDF sonuç klasörlerine rapor/önbellek yazılmaz. Windows arayüz/gerçek koleksiyon testi bekliyor.

# 0.3.3 Kapak takıcı ana ekran ve DPI yerleşim düzeltmesi
- Kapak değiştirme, yeni kapak ekleme, yerinde güncelleme doğrudan ana ekranda; varsayılan değiştirme. Seçilen radyo düğmesi iş modunu belirler.
- Tek satırlı/tek sütunlu tablolarda açık yüzde boyutu, DPI ile uyarlanan sabit satırlar, esnek işlem günlüğü, kompakt pencere düzeni ve çalışma alanına sığdırma. Başlık çubuğunda sürüm.
- 30 statik DPI/pencere/satır bütçesi vakası ve üç kapak motor regresyon testi PASS.
- Windows C# derleme ve gerçek ekran/DPI testi bu Linux ortamında gerçekleştirilemedi. Windows için --layout-check tanı modu eklendi; kurulum derlenen ve kurulan sürümü doğrular.

# 0.3.4 JPEG baskı dosyalarını yeniden Q85 yapmama
- 17 print-ready/course regresyon testi PASS; son kaynak değişikliği koruması sonrası 2 hedefli test PASS.
- Manuel JPEG (Q60/4:2:0) iç görüntü akışları A4 yerleşimi ve QR ekleme/yenileme sonrası bayt eşit; hazır hedef tekrar yazılmaz. Eksik hedef kaynak OCR'dan yeniden yapılmaz, kendi üzerinden düzeltilir.
- A4'e oranlı yerleşim fiziksel efektif PPI'ı değiştirebilir; JPEG piksel/kalite/kodlama aynen korunur. Kaynağı değişen manuel JPEG hedefi koruma varsayılandır; yeniden aktarım için eski hedef taşınır.
- Gerçek Windows derlemesi ve fiziksel yazıcı spool testi bekliyor.
