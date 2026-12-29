# ALFACOPYCENTER Suite v2.6.2 — Banner Studio performans ve yerel kapak güncellemesi

## Banner Studio Pro

- Afiş önizlemesi tek aktif iş üzerinden hesaplanır. Hızlı yapılan değişikliklerde eski sonuç uygulanmaz; görünmeyen sekmelerde gereksiz yeni render başlatılmaz.
- Tasarım arşivi 48 kartla açılır ve kalan tasarımlar istek üzerine yüklenir. Başlangıçtaki tüm arşiv taraması kaldırıldı; taslak UUID bilgisi doğrudan ilgili kayıttan okunur.
- Arşiv kayıt bilgileri, kapak klasörü isimleri ve kapak eşleşmesi raporu yalnız veri değiştiğinde yeniden hesaplanır. Yeni dosya/silinen kapaklar Windows klasör zaman damgası gecikse bile algılanır.
- Excel kataloğu yenilendiğinde üzerinde çalışılan afiş ve aynı arşiv kaydı korunur. Doğrulanmış kitap kimlikleri güncellenir; tanınmayan eski kitaplar, dondurulmuş kapaklar ve manuel fiyat/baskı etiketleri silinmez.
- Yerel `%LOCALAPPDATA%\ALFA_Banner_Studio_Pro\Calisma\Kapaklar` içindeki yeni kapaklar Excel içe aktarımı sırasında kontrol edilir. Tarayıcı tarafından önceden seçilmiş, dış konumdaki dosyalar güvenlik nedeniyle kendiliğinden okunmaz.

## Dağıtım ve sınırlar

- Kaynak: `firebase-rtdb-final` üzerindeki performans PR #94 (9ed5daa). Windows CI ve regresyon testleri PR'da geçti.
- Banner arama/kısaltma PR #78 ve sayfa görünürlüğü PR #82 henüz birleştirilmedi; bu sürümde yalnız üretimdeki kod bulunur.
- Ortak Inno Setup AppId, dört Suite programı ve mevcut kurulum dizini değişmez. Yalnız yeni Suite sürümü yayınlanır.
- Yerel arşiv, Excel, kapak, taslak, sipariş kayıtları ve Firebase RTDB korunur. Firebase Rules/Hosting güncellenmez; bulut depolaması eklenmez.
- Otomatik testler gerçek kullanıcının çok büyük yerel arşivini veya fiziksel bilgisayar performansını garanti etmez; canlı arşivde doğrulama ayrıca yapılabilir.

Kurulum: `ALFACOPYCENTER_Suite_Setup_V2_6_2.exe`

Yayından sonra indirilen dosyanın SHA-256 değeri `SHA256SUMS.txt` ile karşılaştırılabilir.
