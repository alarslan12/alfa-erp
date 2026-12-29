# ALFA Banner Studio Pro — Çalışma durumu

**Sohbet:** Banner Studio. **Repo:** `alarslan12/alfa-erp`, üretim `firebase-rtdb-final`.

**Başlangıç referansı:** Suite v2.0.46 (20.11.2026); güncel GitHub SHA/release'i kontrol et.

**Sahiplik:** `banner_studio/studio_server.py`, `studio_library.py`, `banner_engine.py`, `studio_lifecycle.py`, `static/app.js`, `static/index.html`, ilgili testler.

**Korunacaklar:** Tasarım/kapak arşivi ve şablonlar, yüzde yüz yerel `127.0.0.1` çalışma, arşivden tekrar düzenleme, Excel-kapak eşleşmeleri, yerel çalışma verilerinin yükseleme ile silinmemesi.

**Son tamamlanan iş:** Mevcut Suite v2.0.46 ile ortak güncelleme ve Browser Studio bileşeni; kayıt üzerine güncelleme akışını *kodda yeniden doğrula* (var olduğunu varsayma).

**Aktif PR:** Başlangıçta yok; açık GitHub PR'larını yeniden kontrol et.

**Sıradaki iş / bağımlılık:** Kullanıcı talepleri. Suite sürüm dosyalarına dokunma.

Bu durum kaydını **yalnız Banner sohbeti** kendi feature/fix PR'larında günceller.

## 20.11.2026 — Banner Studio arayüz ve dışa aktarma sadeleştirmesi
- **Dal:** `feature/banner-ui-export-simplification-20261120`; PR açılıyor.
- Veri kaynakları (Excel/kapak ZIP/klasör) ve JSON yedeği → Ayarlar > Uygulama Yönetimi.
- Swap iptal, kare kırpma, proje aç ve ayrı JPG/PNG butonları → kaldırıldı.
- Tek dışa aktarma penceresi: PNG/JPG/A4 PDF, Standart/HD/Ultra HD; Masaüstüne doğrudan yaz veya Windows dosya konumu seç.
- Dışa aktarma isimleri tüm arşivin gerçek A–Z sırası + kayıtlı tasarım adı (`0001_TasarımAdı`) olarak üretilir; tekli ve toplu PNG'lerde global sıra korunur.
- Tasarım dili yalnız Vintage Koleksiyon / Minimal Premium; kapak düzeni Akıllı / Dengeli Sıralar. Ölçek üst sınırı %100.
- Genel kapak fiyat rozeti ve katalog kodları kaldırıldı; kitap özel etiketler sağ tıkla yönetilir ve fiyat metni iki satıra kırılmaz.
- Arayüz sol üst logosu paketli `assets/branding/company.png` kaynağından servis edilir. Banner içine logo çizilmez.
- **Veri riski:** Arşiv ve kapak klasörleri korunur; yalnız kullanıcı onaylı masaüstü dosya yazması yapılır. Firebase/ERP/Mobil/Print dosyaları değişmedi.
- **CI:** PR açıldıktan sonra Workstream scope + Windows regression; Suite v2.0.48 ortak sürüm numarası değiştirilmez, Setup yayınlanmaz.

## 20.11.2026 — Ortak Suite v2.0.49 yayını
- Banner Studio düzenlemeleri PR #20'den üretime birleştirildi (809ff9c).
- `integration/release-v2.0.49-banner-studio` dalı/PR'ı tek Windows kurulumunu derlemek için sürüm metadata'sını birlikte yükseltir.
- Test/derleme/Release sonuçları birbirinden ayrı doğrulanmalı; kullanıcı arşivi korunur.

## 16.12.2026 — Katalog kod kayması ve arşiv kimliği
- PR #74: arşiv kayıtları kod yerine doğrulanmış kitap kimliği veya benzersiz başlıkla eşleştirilir; eşleşmeyen satırlar, orijinal kapaklar, sıra ve ayarlar korunur.
- Kapak çözümleme eski numaraya tek başına güvenmez; çakışmalar ve sadece numaralı dosyalar manuel doğrulama gerektirir.
- Yerel kimlik/alias kaydı desteklenir; gerçek kullanıcı arşivi henüz taşınmadı.
- Odaklı JS testi geçti; Windows regresyonu ve Suite yayını CI ile doğrulanacak. Diğer uygulama kaynakları değişmedi.

## 16.12.2026 — Kapak başlığı kısaltmaları
- Protetik/Restoratif Diş Tedavisi ile kısaltılmış başlıklar yalnız tam yayın/seri eşleşmesinde birleştirilir; yerel doğrulanmış kitap kimliği takma adları kapak indeksine eklenir.
- Güncel kod ve doğrulanmış başlık eşleşiyorsa en yeni görsel seçilir; eski kodlu farklı içerikli çakışmalar manuel incelemeye bırakılır. Dondurulmuş arşiv görselleri korunur.
- 6 odaklı regresyon senaryosu eklendi. Kullanıcı bilgisayarındaki kapak klasörü değiştirilmedi; CI ve sürüm yayını ayrıca doğrulanmalı.

## 29.12.2026 — Yerel performans / Excel-kapak senkronizasyonu
- Üretim başlangıcı `firebase-rtdb-final` (`95550a5c`), son GitHub Release Suite v2.6.1. Açık Banner PR #78 (arama) ve #82 (sayfa görünürlük) korunur; onların filtre/eşleme kodları değiştirilmedi.
- Dal: `fix/banner-preview-archive-index-performance-20261229`.
- Aynı anda yalnız **bir** önizleme render isteği; son değişiklik kazanır, gizli sekmede yeni render başlatılmaz, değişmemiş ayarlar/kitaplar yeniden renderlanmaz.
- Taslak JSON otomatik kaydı değişmeyen içerikte tekrar yazılmaz ve aynı anda birden fazla kaydetme isteği gönderilmez.
- Tasarım arşivi **48 kartlık sayfalarla** açılır, kalanlar talep edilince eklenir; arşiv arka planda/bootstrap sırasında taranmaz, aktif taslağın UUID metadatası tek kayıt üzerinden alınır.
- Arşiv metadata listesi 12 saniyelik bellek önbelleğine alınır, kayıt ekleme/düzenleme/yeniden adlandırma/silmede iptal edilir; lokal arşiv silinmez.
- Kalıcı kapak klasörünün (Calisma/Kapaklar + demo) dosya adları yalnız klasör değişirse yeniden indekslenir. Excel içe aktarırken yeni dosyalar otomatik algılanır; sayfa sayısı boş kitapların kapakları da katalogda kalır.
- Kapak eşleşme durumu yalnız veri/index değişiminde hesaplanır; her kitap için tek `get_cover` sorgusu kullanılır.
- Excel güncellemesi artık üzerinde çalışılan afişi ve arşiv bağlantısını sıfırlamaz: doğrulanmış kitap kimlikleri yenilenir, eşleşmeyenler ve dondurulmuş özel kapaklar saklanır.
- Testler: Python kapak/ağaç indeksleme, arşiv metadata cache ve durum cache testleri; Node gerçek önizleme scheduler ve Excel kimlik koruma regresyonları.
- Dokunulmayanlar: Firebase, yayın, diğer Suite uygulamaları ve ortak sürüm/Installer. CI ve birleştirme durumu ayrıca doğrulanacak.

## 29.12.2026 — Arşiv konumu, güncel önizleme ve render darboğazı
- Başlangıç: üretim `f1f5340f`, yayınlı Suite v2.6.2. Dal: `fix/banner-archive-refresh-render-cache-20261229`. Açık #78/#82 arama ve sayfa filtresi mantığına dokunulmadı; #92/#93 bağımsız.
- Arşiv aç/kapat sırasında arama, yüklenmiş kart sayısı, UUID tabanlı kaydırma çapası ve piksel ofseti korunur; eski kartlar tekrar oluşturulmaz. Yalnız değişen kayıt kartı yenilenir.
- Kayıt/üzerine yazma her seferinde yeni preview_revision alır; istemcide görsel URL'si değişir. Eski kayıtlar mevcut timestamp ile uyumlu; kayıt UUID, proje, orijinal dosyalar ve dondurulmuş görseller korunur.
- Dosya parmak izli 64 öğelik boyutlandırılmış kapak cache, 256 öğelik küçük JPEG cache, ETag/304, arşiv kapakları için küçük thumbnail API; büyük dışa aktarma görselleri cache'e girmez. Aynı dosya yolu değişirse cache otomatik yenilenir.
- Değişmeyen arşiv manifestleri yeniden okunmaz; dondurulmuş arşiv kapakları tekrar hash edilmez. Kayıpsız PNG sıkıştırma daha hızlı; PNG/JPG dışa aktarmada aynı kodlanmış dosya ikinci kez oluşturulmaz. Çözünürlük korunur.
- Test: 23 yerel Python/Node regresyonu geçti (140 kayıtlı DOM modeli, aynı UUID üzerinde yeni thumbnail revizyonu, dosya değişimi ve cache sınırı). 12 sentetik 2200×3200 JPEG ile soğuk render 3.225 s, sıcak 0.042/0.034 s; kullanıcı PC'si ölçümü değildir. Yerel Chromium binary eksik olduğundan gerçek tarayıcı arayüz testi çalıştırılamadı.
- Firebase/ERP/Mobil/Print/sürüm/Installer değişmedi. PR CI, birleştirme ve merkezi yayın ayrı doğrulanır.
