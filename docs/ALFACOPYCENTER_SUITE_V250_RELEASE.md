# ALFACOPYCENTER Suite v2.5.0

03.12.2026

## Baskı türü filtreleri ve sipariş ekranı performansı

- Sipariş detayında ve genel bakışta ⚫ SİYAH-BEYAZ / 🎨 RENKLİ belirteçleri ve daha okunabilir etiketler.
- Baskı türü filtreleri yerelde hatırlanır; hazırlanmayan ve kolilenmeyen filtreleriyle birlikte çalışır. Toplu ilerleme işlemleri seçili görünür baskı türleriyle sınırlıdır.
- Tamamlanan siparişlerde kayıt tarihi veya tamamlanma tarihi seçilebilir.
- Sınırlı QImage kapak önbelleği, değişmeyen kartların yeniden kullanımı, gereksiz arayüz yenilemelerinin azaltılması ve bulut güncellemelerinin birleştirilmesi. Qt kaynaklarının kapanış yaşam döngüsü düzeltildi.
- ERP PR #56 kapsam ve Windows regresyon testleri başarılı. Gerçek spooling yükünde stres testi yapılmadı. Firebase Rules/Hosting, kalıcı sipariş kayıtları ve diğer uygulamaların iş mantığı değiştirilmedi.

## Kurulum ve veri koruma

Tek Windows Setup: ALFACOPYCENTER_Suite_Setup_V2_5_0.exe. Mevcut AppId, kurulum yolu, yerel arşivler, SQLite kayıtları ve Firebase verileri korunur.

ERP kaynak PR: https://github.com/alarslan12/alfa-erp/pull/56
