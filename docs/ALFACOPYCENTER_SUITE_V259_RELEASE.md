# ALFACOPYCENTER Suite v2.5.9

18.12.2026

## Geçmiş sipariş kitap eşleştirmesi ve erişilebilirlik

- Geçmiş siparişlerde kitap kodu değişse bile Firebase’deki orijinal ad ve sayfa bilgisi korunarak güncel katalogla güvenli eşleştirme yapılır. Kartlar, arşiv, arama, kapaklar, raporlar ve PDF derleme doğrulanmış kitap kimliğini kullanır.
- Belirsiz veya eksik eşleşmeler açıkça işaretlenir; yanlış PDF açılmaz. Eski sipariş satırları, adetler, ilerleme, ciro, ödeme imzaları ve bulut işlem kuyruğu değiştirilmez.
- Personel çakışma uyarısı 14 saniye sonra normal bağlantı/kuyruk durumuna döner; hata arşivi ve bekleyen işlemler korunur.
- Renk körlüğü modunda protanopi/protanomali öncelikli kontrast, yazılı durumlar, şekil ve desenler, mavi/altın renk ayrımı ve klavye odağı iyileştirildi. Normal tema ve kitap kapakları korunur.
- ERP PR #79 ve #80 kapsam ve Windows regresyon kontrollerini geçti. Canlı siparişler, fiziksel kullanıcı cihazları ve klinik erişilebilirlik kabul testi yapılmadı.

## Kurulum ve veri koruma

Tek Windows Setup: ALFACOPYCENTER_Suite_Setup_V2_5_9.exe. Mevcut AppId, kurulum yolu ve yerel veriler korunur. Mobil Hosting, Firebase Rules ve canlı veriler değiştirilmedi. Açık Banner Studio PR #78 dahil değildir.

Kaynak PR: https://github.com/alarslan12/alfa-erp/pull/79 ve https://github.com/alarslan12/alfa-erp/pull/80
