# ALFACOPYCENTER Suite v2.5.7

16.12.2026

## Banner Studio katalog ve arşiv eşleşmesi

- Banner Studio arşiv kitaplarını değişen kodlar yerine doğrulanmış kitap kimliği veya benzersiz başlık üzerinden eşleştirir.
- Eşleşmeyen eski kitaplar silinmez; arşivde dondurulmuş kapaklar, kitap sırası, ayarlar ve özel etiketler korunur.
- Eski kodla yanlış kapak seçimi engellenir. Yalnız numaralı veya çakışan kapaklar manuel kontrol gerektirir.
- PR #74 kapsam ve Windows regresyon kontrollerini geçti. Kullanıcı bilgisayarındaki yerel arşiv taşıma işlemi ve fiziksel kullanım testi henüz doğrulanmadı.

## Kurulum ve veri koruma

Tek Windows Setup: ALFACOPYCENTER_Suite_Setup_V2_5_7.exe. Mevcut AppId, kurulum yolu ve yerel veriler korunur. Arşiv geçişini uygulamadan önce mevcut verileri yedekleyin ve çakışma raporunu kontrol edin. Diğer uygulamaların iş mantığı değiştirilmemiştir.

Kaynak PR: https://github.com/alarslan12/alfa-erp/pull/74
