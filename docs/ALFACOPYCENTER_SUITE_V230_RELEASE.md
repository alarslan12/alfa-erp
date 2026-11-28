# ALFACOPYCENTER Suite v2.3.0

## Yerel Derlemeler: fason maliyeti ve brüt kâr analizi

- Yönetici Yerel Derlemeler tablosunda toplam kitap, SB/RNK sayfa, toplam sayfa, ciro, fason maliyeti ve brüt kâr.
- Otomatik tarife: SB 0,45 TL/sayfa, RNK 0,55 TL/sayfa; her fiziksel kitap için 1–300 sayfa 30 TL, 301–400 sayfa 35 TL, 401–499 sayfa 40 TL, 500+ sayfa 45 TL spiral.
- Açık ve bitmiş gruplarda ayrı maliyet, brüt kâr ve ciro ağırlıklı kâr marjı; düzenleme ekranında anlık önizleme ve maliyet kırılımı.
- Sayfa bilgisi eksikse maliyet ve kâr, ciro sıfırsa marj hesaplanmaz. Kargo, vergi ve diğer giderler hariçtir. Mevcut ve yeni yerel siparişlerde aynı tarife kullanılır.
- ERP PR #49 kapsam ve Windows regresyon testleri başarılı. SQLite kayıtları, ZIP içeriği, Firebase, Personel ve diğer uygulama iş mantığı korunur. Gerçek kullanıcı ekranında manuel test yapılmadı.

## Kurulum ve veri koruma

Tek Windows Setup: ALFACOPYCENTER_Suite_Setup_V2_3_0.exe. Mevcut AppId, kurulum yolu ve kullanıcı arşivleri korunur. Yerel siparişlerin saklanan kitap ve sayfa değerlerinden hesaplanır, SQLite şeması ve geçmiş kayıtlar değiştirilmez. Tarife sabittir; geçmiş için ayrı fiyat kaydı veya tarife ayar ekranı yoktur. Maliyet bilgisi fason ZIP dosyasına aktarılmaz. Canlı Firebase Rules/Hosting değiştirilmez.

ERP kaynak PR: https://github.com/alarslan12/alfa-erp/pull/49
