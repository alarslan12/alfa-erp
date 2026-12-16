# ALFACOPYCENTER Suite v2.5.8

16.12.2026

## Banner Studio alternatif kapak adları

- Banner Studio, Protetik ve Restoratif gibi kısaltılmış ders adlarını eski kapak başlıklarıyla güvenli biçimde eşleştirir.
- Yerel doğrulanmış kitap kimliği ve alternatif başlıklar kapak aramasına dahil edilir; yayınevi, seri ve cilt ayrımları korunur.
- Güncel kodu ve doğrulanmış başlığı aynı olan JPG/PNG adaylarında en yeni kapak seçilir; çakışan eski kapaklar incelemeye bırakılır. Arşivdeki özel kapaklar korunur.
- PR #76 otomatik kapsam ve Windows regresyon testlerini geçti; kullanıcının gerçek yerel kapak klasörü üzerinde doğrulama yapılmadı.

## Kurulum ve veri koruma

Tek Windows Setup: ALFACOPYCENTER_Suite_Setup_V2_5_8.exe. Mevcut AppId, kurulum yolu ve yerel veriler korunur. Diğer uygulamaların iş mantığı değiştirilmemiştir.

Kaynak PR: https://github.com/alarslan12/alfa-erp/pull/76
