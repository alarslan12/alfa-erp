# 0.2.2 doğrulama
- test_print_ready.py: 5/5. Karma Q85 kontrolü, eski tam/kompakt QR revizyonu, mevcut Q85 kitap sayfasının JPEG baytlarının korunması, yeni bağlantı revizyonu, toplam PDF sayfa adedi, çift son yüz, yedek, tekrar çalıştırmada dosya SHA ve mtime korunması, belirsiz ALFA işareti güvenli atlama.
- test_ocr_enhance.py: 3/3. Hafif ton/kalınlık ve renk koruma, vektör konturu ve delikleri, yerel Tesseract İngilizce gerçek OCR, OPT ve Full-Course finalinde aranabilir metin.
- test_advanced.py: 3/3. 84+1 parçalama, crop, kapak/Excel, A4, Q85.
- test_tools.py: önceki dört araç regresyonu PASS.
- Türkçe Tesseract dil verisi bu Linux ortamında yok; Windows OCR kurulum scripti, C# derleme/DPI ve gerçek kitap örnekleri henüz doğrulanmadı. Online2PDF özel algoritması kullanılmaz.
- Bağımsız PDF sürümü; ERP/Suite, RTDB/Hosting ve kullanıcı veritabanı değiştirilmedi.
