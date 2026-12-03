# ALFACOPYCENTER Suite v2.5.3

03.12.2026

## Analitik kararlılığı ve doğrulanabilir eski ödeme tutarları

- Günlük muhasebe tablosunda tarih başlığı ile bakiye sözlüğü ayrıldı; AttributeError giderildi. Takvim ay/yıl alanları ilk rapordan önce başlatılır.
- Eski ödeme tutarı, kayıtlı iade ve kargo değişiklikleri geriye alınarak yalnız özgün fingerprint (hash) kesin eşleşirse kurtarılır. Doğrulanamazsa gerçek önceki tutar manuel girilir; tahmin yapılmaz.
- Belirsiz ödeme tutarları sıfır yerine — veya kısmi toplam olarak gösterilir; HTML raporu aynı ayrımı korur.
- Hata kaydında gerçek satır sonları kullanılır. Tam analitik rapor, negatif iade farkı, bilinmeyen bakiye ve sipariş kartı bağlantısı regresyon testine dahil edildi.
- ERP PR #62 kapsam ve Windows regresyon testleri başarılı. Canlı Firebase muhasebe yazımı ve iki cihazlı manuel test yapılmadı. Firebase Rules/Hosting, kullanıcı arşivleri ve diğer uygulama iş mantığı değiştirilmedi.

## Kurulum ve veri koruma

Tek Windows Setup: ALFACOPYCENTER_Suite_Setup_V2_5_3.exe. Mevcut AppId, kurulum yolu ve kullanıcı arşivleri korunur. Tüm Yönetici cihazlarını güncelleyin.

ERP kaynak PR: https://github.com/alarslan12/alfa-erp/pull/62
