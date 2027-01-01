# 0.3.0 doğrulama
- 16 Python motor/regresyon testi PASS (15 + yeni Full-Course İngilizce OCR) (test_course_tools, test_advanced, test_ocr_enhance, test_print_ready).
- Yeni testler: 85 sayfa 84+1; PDF ve PNG kapak; kaynak korunumu; Q85 + QR tekrarında baytları koruyan yeni sonuç klasörü; Full Course A4 ve kapak dahil son QR/parite doğrulaması.
- Önceki OCR testlerinde gerçek İngilizce Tesseract, görünmez aranabilir katman ve vektör/renk koruma test edildi. Türkçe dil verisi, gerçek kitaplar ve Windows C# derleme/arayüz/kurulum bu Linux ortamında doğrulanmadı.
- Bağımsız PDF sürümü; ERP/Suite, üretim RTDB/Hosting değiştirilmedi.

# 0.3.1 A4 Q85 + QR
- 12 print-ready / course motor testi PASS; masaüstü iş akışı için Letter → A4 ve birebir bypass testi ayrıca PASS.
- Karma A4, küçük dikey ve geniş yatay sayfalarda orantılı merkezleme; 300 ppi Q85 doğrulaması; hazır A4 JPEG baytları korunur. Eski standart ve kompakt QR, yeniden yerleştirme, toplam sayfa adedi, çift son yüz ve tekrar işlememe doğrulandı.
- Windows UI ve gerçek yazıcı testi yapılmadı. A4 dikey tercih edildi; yatay içerik kesilmeden sığdırılır.
