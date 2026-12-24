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


## 22.12.2026 — Kitap görünürlüğü filtresi
- Kitap Seç bölümünde Tüm kitaplar (varsayılan), Sayfa sayısı girilmiş ve Sayfa sayısı girilmemiş seçenekleri.
- Arama, grup filtresi, görünenleri ekleme ve hızlı grup ekleme aynı görünürlük kuralını kullanır. Seçili afiş kitapları ve arşiv filtre değişiminden etkilenmez.
- Mevcut Banner Excel okuyucusu boş/geçersiz sayfa sayısını zaten null olarak alıyor; kod/başlık, kapak eşleştirme ve afiş üretimi korunur. Excel, ERP, mobil, satış ve fiyatlandırma kaynakları değişmedi.
- Yerel Banner regresyonu: 13/13 geçti; boş sayfalı gerçek Excel kaydı, kapak görseli, render, arşiv ve JS filtre/toplu ekleme test edildi. Windows CI ve Suite yayını ayrı doğrulanacak.
