# ALFACOPYCENTER Suite v2.5.6

14.12.2026

## Personel sipariş düzenleme, kompakt takip ve çakışma arşivi

- Personel havuz ve aktif siparişlerin kitap adetlerini, gönderi bilgilerini, ciro ve sipariş türünü düzenleyebilir. Mevcut not değişikliği, iade, silme ve kargo gideri Yönetici yetkisinde kalır.
- Sipariş takip araçları yaklaşık 28 piksel yüksekliğinde, 13 piksel kalın metinli; ekran genişliğine göre satırlara yerleşir. Sekmeler ve üst boşluklar inceltildi, kitaplara daha fazla alan açıldı.
- Yeni sipariş notu onaya kadar açık ve zorunlu; revizyon onayı mevcut eşitleme kuyruğuna yazılır. Onaylanan not açılıp kapatılabilir. Diğer güncellemeler ayrıntılı onay ekranında kalır.
- Personel son 100 incelenmemiş çakışmayı gösterir; daha eski ve incelenen tam kayıtlar yerel arşive taşınır. Bulut rozetiyle inceleme; gerçek bekleyen işlemler silinmez. Tek bildirim zamanlayıcısı ve daha az gereksiz veri işleme.
- Birleşik ERP PR #72, önceki #69 ve #71 değişikliklerini içerir. Kapsam denetimi ile 225 regresyon + 4 ek test başarılı. Fiziksel ekran ve iki cihazlı canlı eşitleme testi yapılmadı. Firebase Rules/Hosting, canlı veriler ve diğer uygulamaların iş mantığı değiştirilmedi.

## Kurulum ve veri koruma

Tek Windows Setup: ALFACOPYCENTER_Suite_Setup_V2_5_6.exe. Mevcut AppId, kurulum yolu, yerel arşivler ve cihaz kimlikleri korunur. Personel ve Yönetici cihazlarını aynı Suite sürümüne güncelleyin.

Kaynak PR: https://github.com/alarslan12/alfa-erp/pull/72
