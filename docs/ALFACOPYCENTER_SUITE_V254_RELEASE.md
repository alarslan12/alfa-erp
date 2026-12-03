# ALFACOPYCENTER Suite v2.5.4

03.12.2026

## Brüt/net ciro ve muhasebe farkları

- Brüt ciro kesinti öncesi, net ciro iade ve kayıtlı kargo giderleri sonrası gösterilir. Net ciro kartında açılır kesinti dökümü; iade istatistiklerinde tekrarlı brüt ciro kaldırıldı.
- Önceden ödenmiş kargo tekrar açık fark oluşturmaz. Yalnız toplam tutarı bulunan eski ödeme kayıtları, gerçek net tahsilat girişi veya doğrulanmış geçmişle düzeltilebilir; tahmini kargo farkı gösterilmez.
- Fark kartları, ilgili siparişin tamamlanan/arşiv/iade listesindeki kesin kaydına yönlendirir.
- ERP PR #64: 213 regresyon testi ve 4 ek test başarılı. Canlı 20 Kasım tahsilatı ve iki cihazlı manuel doğrulama yapılmadı; Firebase Rules/Hosting ve kullanıcı verileri değişmedi.

## Kurulum ve veri koruma

Tek Windows Setup: ALFACOPYCENTER_Suite_Setup_V2_5_4.exe. Mevcut AppId, kurulum yolu ve kullanıcı arşivleri korunur. Tüm Yönetici cihazlarını güncelleyin.

ERP kaynak PR: https://github.com/alarslan12/alfa-erp/pull/64
