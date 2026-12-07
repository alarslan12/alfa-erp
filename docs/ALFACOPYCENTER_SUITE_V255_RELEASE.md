# ALFACOPYCENTER Suite v2.5.5

07.12.2026

## Uzun çalışma kararlılığı, hata teşhisi ve tam ekran

- Uzun çalışma kararlılığı: Firebase SSE bağlantısı kapandığında boş okuma döngüsü durdurulur; kontrollü yeniden bağlantı ve geri çekilme uygulanır. Bildirimler birleştirilir, gereksiz tam sipariş çekimleri ve arşiv yazımları azaltılır.
- Hata teşhisi: 422 hazırlama/kolileme nedenleri ve bilinen Windows COM/native hata kodları güvenli sınıflarla gösterilir; rapor uyandırma kuyruğu sınırlıdır. Ham hata mesajı veya müşteri verisi yüklenmez.
- Sipariş detayları, ayrılmış sekmeler, kitap havuzu, yerel derlemeler ve diğer geniş ERP pencerelerinde büyütme, geri yükleme ve F11 tam ekran. Tekrar açılışta pencere durumu korunur.
- Yerel derleme PDF ve klasör seçimi Qt üzerinden yapılır; Windows native COM seçici kaynaklı riski azaltır. Çoklu seçim ve iptal korunur.
- ERP PR #66 ve #67 birleşti; 221 regresyon ve 4 ek test başarılı. Gerçek cihazda saatler süren donma ve Windows COM hatası yeniden üretilmedi. Firebase Rules/Hosting, canlı veriler ve diğer uygulamaların iş mantığı değiştirilmedi.

## Kurulum ve veri koruma

Tek Windows Setup: ALFACOPYCENTER_Suite_Setup_V2_5_5.exe. Mevcut AppId, kurulum yolu ve kullanıcı arşivleri korunur. Personel ve Yönetici cihazlarını birlikte güncelleyin.

ERP kaynak PR: https://github.com/alarslan12/alfa-erp/pull/66 ve https://github.com/alarslan12/alfa-erp/pull/67
