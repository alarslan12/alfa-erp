# ALFA PDF Multi-Tool — bağımsız geliştirme

0.1.1 — yerel `287e4ee`, temel `757e853`. Yalnızca `tools/alfa_pdf_multitool/`: markalı DPI-duyarlı WinForms paneli, masaüstü/Başlat kısayolları, ilk kurulum, mevcut motorların korunması. Linux uyarlamalı dört motor testi PASS; Windows GUI derleme/DPI ve kurulum testi bekliyor. PR hedefi `dev/alfa-pdf-tools`, üretim ve Suite sürümü değişmez. Kullanıcı ayarları/runtime özel pakette kalır. Yayın yok.


0.2.0 — PDF-native crop/önizleme, yerel scan optimization, 84 sayfalık batch Full-Course/Q85, A4 kapak ve Excel eşleştirme. 3/3 yeni Linux motor testi geçti; gerçek Windows ve kalite testi bekliyor. 0.1.1 açık PR #93 üstüne ayrı feature dalı. Üretim/Suite/RTDB etkisi yok, canlı yayın yok. Kullanıcı ayarları ve runtime özel pakette.


0.2.2 — 0.2.1 Akıllı Netleştirme/Tesseract OCR + baskıya hazırlama: Q85 görüntü denetimi, eski ALFA QR düzeni revizyonu, son PDF adedi, yerinde atomik değişim ve orijinal yedek, hazır kitapları değiştirmeme. 5/5 print-ready, 3/3 OCR/netleştirme, 3/3 advanced, eski dört araç PASS Linux. Türkçe model/Windows GUI kurulumu ve gerçek kitap testi bekliyor. #102 üstüne ayrı dal; Suite ve RTDB üretimi değişmez. Yayın yok.

0.3.0 — Arayüz beş araç: Kapak Takıcı, Q85 + QR masaüstü PDF-only, maksimum 84 sayfa bölücü, deneysel genel optimizasyon, Full Course OCR → crop → A4 → Q85 → kapak ve doğrulanmış final QR/Excel adı. Hazır dosyalar bayt kopyası, kaynaklar korunur. 15 motor testi ve yeni Full Course İngilizce OCR testi PASS; Windows derleme, Türkçe model ve gerçek kitaplar bekliyor. #103 üstüne ayrı dal; üretim, Suite, RTDB/Hosting değişmedi. Yayın yok.

0.3.1 — Q85 + QR çıktısı dikey A4, oranlı ortalama, tek final 300 PPI kodlaması, mevcut A4/Q85 sayfaların ve tam hazır kitapların korunması. Eski QR yeni fiziksel ölçüde doğrulanır, gerektiğinde ayrı son yüze alınır. 12 print-ready/course regresyon testi ve ayrıca Letter masaüstü iş akışı testi PASS. #104 üstüne ayrı dal; Windows/yazıcı testi bekliyor. ERP/Suite/üretim değişmedi, yayın yok.

0.3.2 — Kapak ekleme/değiştirme, sayısal kod eşleştirme, OCR ve iç sayfa stream koruma; isteğe bağlı onaylı yerinde güncelleme. Q85/QR/A4 ayrı kaynak OCR ve kalıcı baskı hedefi, yeni/eksik/değişmiş kaynak aktarımı, hazır hedefi değiştirmeden atlama, yerel doğrulama önbelleği, kaynakların ve ilgisiz hedeflerin korunması. 16 motor testi PASS; Windows C# / gerçek koleksiyon testi bekliyor. #105 üstüne ayrı dal; ERP/Suite/üretim/RTDB/Hosting değişmedi. Yayın yok.

0.3.3 — Kapak değiştir/ekle ve yerinde güncelle seçenekleri doğrudan ana ekranda, varsayılan değiştir. Açık tablo satırları, DPI-duyarlı yerleşim, başlık/logo ve alt progress bar hizası, kompakt pencere ve çalışma alanına sığdırma; kurulum sürüm doğrulaması. 30 statik yerleşim bütçesi vakası ve 3 kapak regresyon testi PASS; gerçek Windows derleme/DPI testi bekliyor, --layout-check tanı modu eklendi. #106 üstüne ayrı dal, ERP/Suite/üretim/RTDB/Hosting değişmedi. Yayın yok.


0.3.4 — Manuel JPEG tabanlı hızlı baskı sayfalarının yeniden Q85 kodlanması önlendi; A4 geometrisi ve QR revizyonu mevcut JPEG akışlarını korur. Eksik hedef kendi üzerinden onarılır, tam hedef atlanır, kaynak OCR değişse bile manuel JPEG hedef saklanır. 17 motor regresyon ve 2 hedefli son test PASS. Windows/spool testi bekliyor. #107 üstüne ayrı dal; ERP/Suite/RTDB değişmedi. Yayın yok.
