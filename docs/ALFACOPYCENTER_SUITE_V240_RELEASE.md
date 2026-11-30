# ALFACOPYCENTER Suite v2.4.0

30.11.2026

## Sipariş düzenleme, sesli uyarı ve yerel yarım baskı

- Personel ve Yönetici sipariş düzenleyicisinde kompakt kitap kartları, okunabilir adet kontrolleri ve anlık kitap arama önerileri; desteklenmeyen RNK seçeneği gizlenir, mevcut renkli sipariş satırları korunur.
- Personel için yeni bekleyen sipariş revizyonlarında ayrı sesli uyarı: Windows Türkçe TTS veya iki tonlu yedek uyarı. Mevcut yeni sipariş Ozan kayıtları korunur.
- Yönetici Yerel Derlemeler bölümünde dışarıdan PDF siparişi yükleme; sipariş kodu, ciro, not, SB/RNK, adet ve gerçek PDF sayfa sayısı. Dosyalar yerel arşive kopyalanır.
- Yerel sipariş oluşturma ve düzenlemede 'Sayfa sayısını yarım hesapla' kutusu: her kitap nüshasında (sayfa + 1) // 2 baskı yüzü üzerinden baskı ve spiral maliyeti, brüt kâr ve marj hesaplanır.
- Orijinal sayfa sayısı ve PDF baytları korunur. Eski siparişlerde yarım baskı varsayılan olarak kapalıdır; yeni ZIP baskı talimatında 2 sayfa/1 yüz bilgisi yer alır.
- ERP PR #51 kapsam ve Windows regresyon testleri başarılı. Gerçek kullanıcı bilgisayarında manuel ekran, ses ve büyük PDF testi yapılmadı. Firebase Rules/Hosting ve diğer Suite uygulamalarının iş mantığı değiştirilmedi.

## Kurulum ve veri koruma

Tek Windows Setup: ALFACOPYCENTER_Suite_Setup_V2_4_0.exe. Mevcut AppId ve kurulum yolu korunur. Yerel SQLite veritabanına varsayılanı kapalı yarim_baski alanı eklenir; eski kayıtlar ve kimlikler korunur. Dış PDF arşivi için SQLite ile birlikte owner_derleme/external_pdfs klasörünü yedekleyin. Maliyet hesabı yereldir, canlı siparişler veya Firebase kuralları değiştirilmez.

ERP kaynak PR: https://github.com/alarslan12/alfa-erp/pull/51
