# ALFACOPYCENTER Suite v2.4.1

30.11.2026

## Sipariş kartları, adet sayaçları ve ZIP güvenliği

- Normal sipariş ve Yerel Derlemeler düzenleyicilerinde katalog tarzı yan yana kapak kartları, sabit boyutlu SB/RNK adet sayaçları, artı/eksi ve çift tıklamayla adet girişi. Rakamlar yazı tipi ve tema metin yerleşiminden bağımsız çizilir.
- Katalogda renkli baskısı olmayan kitaplarda RNK seçeneği gizlenir; mevcut eski renkli satırlar korunur.
- Yarım baskı seçeneği sonradan değiştirildiğinde yeniden ZIP derleme: tamamlanmış arşiv doğrulanır, boş hedef dosya oluşturulmadan kaydedilir, küçük PDF'lerde zorunlu ZIP64 kaldırılır. Önceki ZIP ve PDF içerikleri korunur; yeni ZIP adı gösterilir.
- ERP PR #53 kapsam ve Windows regresyon testleri başarılı. Gerçek kullanıcı bilgisayarında ekran görünümü, bozuk ZIP örneği ve derleme performansı doğrulanmadı. Firebase Rules/Hosting, yerel kayıt şeması ve diğer Suite uygulamalarının iş mantığı değişmedi.

## Kurulum ve veri koruma

Tek Windows Setup: ALFACOPYCENTER_Suite_Setup_V2_4_1.exe. Mevcut AppId, kurulum yolu, yerel arşivler, SQLite kayıtları ve Firebase verileri korunur.

ERP kaynak PR: https://github.com/alarslan12/alfa-erp/pull/53
