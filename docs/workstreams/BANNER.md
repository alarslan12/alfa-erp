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

## 10.12.2026 — Özel bulut arşivi: güvenli geçiş altyapısı
- Üretim dalı kontrolü: `firebase-rtdb-final` = `8fc0ee24`; son kararlı Suite v2.5.5. ERP Personel PR #69 açık; çakışan dosyaya dokunulmadı.
- Web Katalog private repo `alfacopycenter-web-katalog`, `feature/web-catalog-cloud-contract/docs/STUDIO_CLOUD_CONTRACT.md` sözleşmesi okundu; Web Katalog kaynağı/yayını değiştirilmedi.
- Dal: `feature/banner-cloud-offline-snapshot-contract-20261210`.
- SHA-256 adresli yerel eksiksiz yedek, tekilleştirme, doğrulama, tasarım UUID'lerini koruyan geri yükleme ve çakışmada üzerine yazmama uygulandı.
- Tasarımlar için üç yönlü revizyon planı; yükle/indir/atla/çakışma kararları ve asla sessiz overwrite yok.
- Yabancı PC'den geri gelen tasarımlardaki kapak yolları yalnız güvenilir yerel arşive bellekte yeniden eşlenir.
- Arşiv kartında revizyona bağlı **yerel yayın izni**; değişiklik sonrası onay otomatik geçersiz. Yalnız onaylı UUID'lerin WebP görsellerini içeren **yerel yayıncı ZIP paketi** oluşturulur.
- Cloud Storage 2026 itibarıyla Blaze gerektirir; kullanıcı ücretli plana onay vermediğinden canlı özel bulut depolama, RTDB yazma ve çok-PC online sync **devre dışıdır**. Herhangi bir yükleme, Rules veya Hosting değişikliği yoktur.
- `banner_studio/CLOUD_PROTOCOL.md` içinde plan, maliyet sınırı, doğrulama/geri yükleme ve canlı yayına geçiş kapısı yazıldı.
- Bu birim PR'ı ortak Suite sürümünü yükseltmez; test/CI sonucu ve Setup yayını ayrıca doğrulanmalıdır.

- Koşullu senkronizasyon motoru `studio_cloud_sync.py` eklendi: UUID bazlı üç yönlü merge, SHA-256 blob tekilleştirme, ETag/If-Match manifest commit arayüzü. `tests/test_banner_studio_cloud_sync.py` iki cihazı sahte depoda test eder; canlı backend hâlâ bağlı değil.
- PR: [#70](https://github.com/alarslan12/alfa-erp/pull/70), draft; Windows CI sonuçları kontrol ediliyor, birleştirilmedi/yayımlanmadı.
