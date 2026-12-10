# ALFA Banner Studio — Özel bulut arşivi geçişi, protokol v1

**Kapsam:** Yalnız `banner_studio/**` ve Banner testleri. Ayrı Web Katalog reposu değiştirilmez.

**Kaynak sözleşme:** [STUDIO_CLOUD_CONTRACT.md](https://github.com/alarslan12/alfacopycenter-web-katalog/blob/feature/web-catalog-cloud-contract/docs/STUDIO_CLOUD_CONTRACT.md). Bu sözleşme öneridir; canlı bulut servisi kurulmuş değildir.

## Geçerli durum (2026-12-10)

- Kaynak: `%LOCALAPPDATA%/ALFA_Banner_Studio_Pro/Tasarim_Arsivi`.
- Şablonlar uygulama paketinde; projeler, orijinal görüntüler, sabit SHA-256 adlı kapaklar, Excel dosyaları ve çalışma ayarları cihazda saklanır.
- Tasarım kimliği `uuid.uuid4().hex` (32 hexadecimal karakter), **değiştirilmez**.
- **Yerel yedek / doğrulama / çakışmada yazmayan geri yükleme uygulanmıştır.** İnternet bağlantısı olmadan çalışır.
- **Canlı özel bulut yükleme, çok-PC otomatik sync, çevrimiçi web editörü ve Web Katalog yayını HENÜZ etkin değildir.**
- RTDB, Firebase Rules, Cloud Storage, Hosting ve mevcut müşteri URL'sine hiç dokunulmaz.

## Maliyet ve erişim engeli

Firebase'in 2026 itibarıyla Cloud Storage kullanımı için **Blaze planı** gerekmektedir. Kullanıcının açık onayı olmadan bu plana geçilmez. Spark üzerinde çok sayıda büyük görseli RTDB altında tutmak güvenli/ekonomik alternatif değildir. Özel görseller public Firebase Hosting'e, Web Katalog GitHub reposuna veya ERP sipariş yollarına kopyalanmaz. Gerçek Storage yetkileri, bucket, güvenlik kuralları, kimlik doğrulama ve kota durumu doğrulanana kadar uzaktan yazma kapalıdır. Firebase API anahtarı servis hesabı veya yönetici sırrı değildir; tek başına özel arşivi güvenli kılamaz.

## Uygulanan yerel geçiş akışı

1. **Ayarlar → Bulut Arşivi ve Yedekleme → Tam yedek oluştur**: Kayitlar, Gorseller, Calisma (Excel, yüklenen kapaklar/logo), Son_Calisma ve yayın izinleri taranır.
2. Dosya başına SHA-256/byte/MIME, tasarım UUID/revizyon/UTC güncellenme zamanı, silme işareti `false`, manifest şeması `1`. Dosya içerikleri hash ile tekilleştirilerek ZIP'e birer kez yazılır. Mevcut kaynaklar salt okunur taranır.
3. Oluşturulan ZIP `.../ALFA_Banner_Studio_Pro/Yedekler/` altında kalır. Yedek içindeki dosyalar doğrulanmadan işlem başarılı sayılmaz.
4. Başka bilgisayarda `ZIP yedeğinden geri yükle`: Tüm içerikler, hash'ler ve yollar doğrulanır; mevcut dosyalar aynıysa atlanır, **farklıysa hiçbir dosyanın üzerine yazılmaz**, çakışan yollar gösterilir.
5. Geri yüklenen projelerde eski bilgisayarın mutlak kapak yolları, kaynak proje JSON'u değiştirilmeden yerel SHA-256 kapak havuzuna işaret edilir.
6. İki cihaz için üç yönlü revizyon planı: aynı ise atla, yalnız yerel değiştiyse yükle, yalnız uzak değiştiyse indir, iki taraf değiştiyse **conflict**; otomatik son yazan kazanır davranışı yok. Bu karşılaştırma bulut uygulamasına hazır yardımcıdır, canlı remote henüz bağlı değildir.

**Not:** ZIP yedekleri yereldir ve kendi başına parolalı değildir. Müşteri özel verisi içerebilir; herkese açık bir bağlantıda paylaşılmamalı, yalnız güvenli taşınmalıdır. Kaynak arşiv veya eski yedekler sistem tarafından otomatik silinmez.

## Web Katalog yayın izinleri

- Her tasarım **varsayılan olarak özel** kalır. Arşiv kartında `Yayın için onayla` diyerek UUID + grup kimliği + **mevcut revizyon** açıkça onaylanır.
- Tasarım tekrar değişirse revizyon hash'i farklılaşır; eski onay artık geçerli sayılmaz.
- Onayı geri çekmek, yeni paket üretimini durdurur; önceden canlı yayımlanmış görseli otomatik gizlemez.
- `Onaylı yayın paketi oluştur` yalnız onaylanmış kayıtların `thumb.webp` ve `full.webp` türevlerini ve `uuid/revision/title/groupId/hash/mime` alanlarını içerir. **Proje JSON'u, kapaklar, yerel dosya yolları, kimlik belirteçleri verilmez.**
- Bu ZIP **yalnız yerel/yayıncıya devredilebilir bir çıktı** üretir. Katalog sayfasına push, Firebase Hosting deploy, CDN güncellemesi veya canlı URL değişikliği yapmaz.
- Üretim kataloğu `https://alfacopycenter-katalog.web.app/` korunur.

## Gerçek bulut dağıtımının sonraki kalite kapısı

1. Firebase planını ve bucket yetkilerini konsolda doğrula; ücretsiz/ücretli seçenek için ayrı **kullanıcı onayı** al.
2. Firebase Auth yetkili kullanıcı ve owner UID; `studioPrivate/<uid>` altında deny-by-default, size/type/UID kısıtlı Cloud Storage ve RTDB kuralları tasarlanıp **ayrı açık onayla** dağıtılmalı.
3. SHA-256 blob'ları sunucuda **önce** doğrula/yükle, sonra RTDB revizyon manifestini koşullu ETag/If-Match ile yaz; yeniden denemede değişmeyen blob'u yükleme. Eski revizyonu silme, tombstone/rollback için sakla.
4. İkinci gerçek Windows PC, erişim reddi, kesintili internet, çatışmalı eşzamanlı düzenleme, onarım/geri yükleme, bant genişliği ve maliyet/limit kontrollerini çalıştır.
5. Web Katalog'un **ayrı yetkili yayıncısı** onaylı paketi alıp WebP içerik hash'iyle cache'lenebilir medya ve listeyi atomik yeni Hosting release olarak yayınlar. Yayıncı kimlikleri tarayıcıya veya GitHub'a koyulmaz. Canlı deploy için ayrıca açık onay alınır.
6. Geri yükleme bağımsız doğrulanmadan kaynak arşiv kaldırılmaz; silme özellikleri otomatik senkronizasyonla çoğaltılmaz.

## CI ve release

Banner Studio birim PR'ı ortak Suite sürümünü yükseltmez. Testlerin geçmesi kurulu programa otomatik güncelleme demek değildir; `integration/release-...` merkezi PR ve doğrulanmış Windows Release gerektirir.

## Koşullu senkronizasyon çekirdeği (backend adaptörü bekliyor)

`studio_cloud_sync.py`, özel depolama sağlayıcısından bağımsız olarak `get_manifest`, `has_blob`, `put_blob`, `get_blob` ve ETag kontrollü `put_manifest_if_match` arayüzlerini tanımlar. Bunlar **yalnız yetkilendirilmiş, sunucuda hash doğrulayan bir adaptöre** bağlanmalıdır.

- İlk senkronizasyonda benzersiz blob'lar uzakta yoksa gönderilir. Sonraki senkronizasyonda hash'i aynı olan dosyaların aktarımı yapılmaz.
- İki cihaz farklı UUID tasarımlarını bağımsız değiştirse bile uzak diğer tasarımlar manifestten silinmez. Aynı UUID veya ortak Excel/ayar dosyalarında eşzamanlı farklı düzenleme varsa işlem bloke edilir.
- Uzak manifest sürümünün ETag'i değiştirilmişse yazma reddedilir. Blob önce aktarılır, manifest en son commit edilir. İndirme aynı SHA-256 doğrulamalı geri yükleme mekanizmasına gider.
- Şu an **canlı adaptör, yetkili oturum ve Storage Rules olmadığı için senkronizasyon uygulama arayüzünden etkinleştirilmez**. `tests/test_banner_studio_cloud_sync.py` fake remote üzerinde iki PC, değişmeyen dosyanın tekrar gönderilmemesi, ETag yarışı ve çakışma senaryolarını sınar.

