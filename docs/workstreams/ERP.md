# ERP Personel / Yönetici — Çalışma durumu

**Sohbet:** ERP Personel / Yönetici. **Repo:** `alarslan12/alfa-erp`; üretim `firebase-rtdb-final`.

**Son doğrulanmış kararlı Suite:** v2.6.4 (29.12.2026, yayın workflow'u 52579043671 başarılı).

## 02.01.2027 · Suite 2.6.5 yayın adayı

- integration/release-2-6-5 · 116837cb · #101 ve #109. Windows kurulum ve sürüm bilgileri eşitlendi. Rules ve Hosting değişmedi.

## 02.01.2027 · ERP kararlılık

- integration/erp-stability-20270102, üretim 22dead69, #101 dahil. Excel boş sayfalar önceki değeri devralmaz. Ortak katalog sonraki açık Excel aktarımında güncellenir. Geçmiş satırlar korunur.
- Cihaza ve çalışma dönemine bağlı son katalog, sunucu yanıtı öncelikli. PDF kapakları, açılış, pencere boyutlandırma, COM sınıflandırması ve aktif yerel sipariş özellikleri. Bitmiş ayrıntı salt okunur.
- Yerel katalog ve tanı kontrolleri geçti. Fiziksel Windows COM olayı yeniden üretilemedi. Sürüm, Rules ve Hosting değişmedi.

## 29.12.2026 · Windows dosya seçici quickfix

- `integration/erp-native-file-picker-20261229`, üretim `93020396` (2.6.4). Yerel fatal logda `0x8001010e` (RPC_E_WRONG_THREAD), PDF klasörü seçimi ve yönetici Excel seçimi çağrılarında tekrarlanıyor. Ham log repoya eklenmedi. Kapak render'ının native crash nedeni olduğu doğrulanmadı.
- ERP PDF, kapak, Excel, ürün resmi ve rapor dosya seçimleri Qt widget tabanına geçirildi; özel dizin ikonları kapatıldı. Filtreler, klasör seçimi ve iptal davranışı korunur. Print Center/Banner/Mobil, Firebase, sürüm sabitleri ve yerel veriler değişmedi.
- İlk #100 PR kapsam denetiminde `yonetici_kompakt.py` integration olarak sınıflandırıldığı için bu entegrasyon dalına taşındı; kapsam kuralı değiştirilmedi. Yerel AST kapsam ve sözdizimi kontrolü geçti; iki sorunlu çağrıda iptal davranışı ile tüm Suite Windows CI üzerinden doğrulanır. Gerçek Windows cihazındaki COM hatası yeniden üretilemedi. Bir sonraki merkezi ortak pakete aday.

## 29.12.2026 · Suite v2.6.4 yayın adayı

- Üretim tabanı `a72e98754` (PR #98 birleştirildi). Merkezi dal `integration/release-2-6-4`.
- PR #98 üretime birleştirildi; #92 değişiklikleri #98 içinde yer alır. Çakışmalı Banner PR #78/#82 ve bağımsız PDF araçları #93 bu pakete dahil değildir. Firebase Rules, Hosting ve mevcut kullanıcı verileri değiştirilmez.
- Son kararlı sürüm ancak GitHub Release ve üç yayın dosyası doğrulandıktan sonra 2.6.4 olarak kabul edilir.

## 29.12.2026 · #98 ek düzenleme

- Fasoncu tarifesi için ayrı −/+ düğmeleri, dar pencerede dikey yerleşim ve sınırsız aralığı bölme alanı. Sayfa bedeli 1 kuruş, spiral bedeli 1 TL adımlı.
- Yerel sipariş oluşturma ve düzenlemede “Tümü spiralsiz” seçimi, karışık durum göstergesi ve spiral ara toplamı. Tekil seçim, toplu seçim ve özel tarife ile yeniden hesaplama testleri eklendi.

## 29.12.2026 · Yerel sipariş, baskı seçenekleri ve kapaklar

- `feature/erp-local-book-options` · üretim `e82bf583` ile #92 değişiklikleri birlikte alınır. #92 ayrı birleştirilmemeli.
- Arşiv ve dış PDF satırları tek yerel kayıtta. Tek yön, spiralsiz, yarım hesap ve kitap notları yerel kitap JSON’unda tutulur. Baskı yüzü ve spiral ücreti kitap bazında hesaplanır. ZIP talimatı dosya referanslıdır.
- Yerel kapaklar, yeni numaraya benzersiz ad eşleşmesi, bağımsız ZIP sütunu ve taşmayan fasoncu sekmeleri. Firebase, ana sipariş seçenekleri, diğer birimler ve sürüm sabitleri değişmedi.
- Qt 6.12.0 offscreen %100/125/150/200, karma sipariş, ZIP, kapak ve düzenleme testleri geçti. CI ve birleştirme PR üzerinden izlenir. Sonraki ortak pakete aday.

## 26.12.2026 · Fasoncu girişi, seçili düğmeler ve ZIP durumu

- `fix/erp-vendor-inputs-hover-zip` · üretim tabanı `95550a5c`. Qt 6.12.0'da 1 px'e daralan fiyat ve sınır alanları, dış PDF satır yüksekliği ve fasoncu sekmeleri düzeltildi.
- Personel ve yönetici ERP seçili düğmelerinde fareyle üzerine gelme stili eklendi. Yerel sipariş listesi ve ayrıntısı son ZIP kaydını gösterir. Disk taraması ve veri şeması değişikliği yok.
- Qt offscreen %100/125/150/200 kontrolleri geçti. Windows CI ve birleştirme PR'dan izlenir. Diğer birim bağımlılığı yok. Sonraki ortak sürüme aday.

## 25.12.2026 · Suite v2.6.1 ortak yayın

- `6e3ab5bc` tabanlı `integration/release-2-6-1`. Üretimdeki #87, #88, #89 ve #90 tek Windows paketinde toplanır.
- Ortak kurulum sürümü, bileşen sürüm sabitleri ve yayın notları eşitlendi. Personel ve Yönetici birlikte güncellenmeli. Yeni spiral tarifeleri v2.6.0 ile geriye uyumlu değildir.
- Banner Studio ve Print Center için işlev değişikliği yok. Firebase Rules ve Hosting etkilenmez. Yayın doğrulaması için GitHub Release ve SHA256SUMS.txt kontrol edilir.

## 25.12.2026 · Artımlı PDF kapak kontrolü

- `4e131bd1` tabanlı `integration/erp-incremental-covers`. Önceki PR #89. Personel ve Yönetici aynı yerel PDF eşleştiricisini kullanır. Suite sürümü ve diğer uygulamalar değişmedi.
- Katalog revizyonu uygulandığında, PDF klasörü değiştiğinde veya üretilen JPEG silindiğinde arka planda kontrol yapılır. Aktif işlem sırasında gelen değişiklikler tek sonraki kontrole alınır. Klasör bildirimini desteklemeyen disklerde Ayarlar içindeki Tara ve kapakları güncelle düğmesi yeniden listeleme yapar.
- PDF yolu, boyutu, değişim zamanı, başlık, sayfa bilgisinin varlığı ve JPEG bilgisi karşılaştırılır. Eksik veya hatalı kayıtlar ve yeni adaylar yeniden sorgulanır. Hazır kartlarda yalnız etkilenen kodlar yenilenir. Eski v3 kayıtları okunur. Manuel kapaklar ve kaynak PDF dosyaları değiştirilmez.
- Yerel testte 303 örnek dosya, sıcak önbellek, yedi kontrolün ortancası yaklaşık 114 ms → 30 ms. Tekrar eşleştirme ve JPEG üretimi sıfır. Bu ölçüm ilk PDF oluşturma süresini ve Windows disk gecikmesini kapsamaz.
- Firebase, Rules ve Hosting değişmedi. Kurulum ayrı ortak yayınla dağıtılır.

## 25.12.2026 · Fasoncu kartları, yarım baskı ve protan renkleri

- `03edff48` tabanlı `integration/erp-compact-vendor-protan` dalı. Önceki PR #88. ERP Personel ve Yönetici ile ortak masaüstü kayıt katmanı. Diğer uygulamalar, sürüm, Hosting ve Rules değişmedi.
- Yerel listede adetli kapaklar, referans, kitap ve yüz toplamı ile ZIP durumu bulunur. Tam adlar ipucunda ve genişliğe göre dizilen ayrıntı kartlarında. SQLite şeması değişmedi.
- Katalog ve düzenleme yarım baskıyı siparişe kaydeder. Masaüstü istemcisi RTDB orders kayıtlarında isteğe bağlı boolean `half_print` alanını kullanır. Alan yoksa kapalıdır. Önceki kişisel INI görünümü ortak talimata dönüştürülmez. İki bilgisayarın da yeni istemciyi kullanması gerekir. Katalog ve ciro değişmez.
- WCAG 2.2 1.4.3 ve 1.4.11 eşikleri özgün sRGB ile ölçülür. Ek kontrol Machado vd. (2009) doğrusal sRGB protan 0,5 ve 1,0 benzetimiyle yapılır. Hazırla sarı, Kolile koyu mavi. Çizgi, sıra işareti ve metin korunur. Fiziksel ekran kalibrasyonu yapılmadı.
- Yerel Qt, sipariş kuyruğu ve sahte RTDB ile oluşturma, düzenleme ve geri okuma testleri. Canlı kayıt kullanılmadı. Ortak kurulum ayrı yayın gerektirir.

## 24.12.2026 · Sipariş penceresi ve fasoncu yönetimi

- `058664f5` tabanlı `feature/erp-track-tabs-vendors`. ERP Personel ve Yönetici. Önceki PR #87. Diğer uygulamalara ve Suite sürümüne bağımlılık yok.
- Takip penceresinin başlık satırında kapatılabilir sekmeler yer alır. Ana kapatma ayrılmış pencereleri de kapatır. İki Tümü kutusu aynı filtrelenmiş seçimi yönetir. PDF açma ve yerel ZIP akışı korunur.
- Aktif siparişin yarım baskı görünümü cihazdaki `erp_view_preferences.ini` içinde sipariş kimliği ve tarihiyle saklanır. Hesap her kopya için ayrı yuvarlanır. Yerel derlemede kayıtlı yarım baskı tercihi kullanılır.
- Fasoncu sekmesinde sağ tıkla ad ve tarife düzenlenir veya silme onaylanır. Ad ve tarife değişikliği aktif işleri günceller. Silme aktif işleri varsayılan tarifeyle Atanmadı grubuna alır. Eski ZIP dosyaları ve tamamlanmış kayıtlar korunur. Artık bulunmayan bir fasoncuya bağlı iş tekrar açılırsa ataması kaldırılır.
- Qt ekran testleri çevrimdışı örnek verilerle çalıştırıldı. Firebase, Hosting ve diğer uygulamalar değişmedi. Setup ortak yayın sürecinde hazırlanır.

## 24.12.2026 · Ortak sipariş numarası, renk körlüğü ve fason tarifeleri

- `fae08446` tabanlı `integration/erp-order-number-vendor`. Kapsam ERP Personel ve Yönetici. Sürüm, Hosting ve Rules değişmez.
- Eşitlemeden sonra ortak numara kart, arama, sıralama, takip, çıktı ve muhasebe bağlantılarında kullanılır. Yerel id seçim, veri ilişkileri, işlem kuyruğu ve düzenleme için korunur. D numaraları ayrıdır.
- Hazırlama ve kolileme mavi/altın, çizgi deseni ve sıra işareti ile ayrılır. Üç tema ve modun açık ekranda değişmesi kontrol edilir.
- Yerel SQLite tarifeleri yeni kayıtta [SB, RNK, [[alt, üst, kuruş], ...]] biçimindedir. Üst 0 açık uçtur. Eski 6 ve 9 değerli listeler okunur. Yeni tarifeler önceki sürümde desteklenmez. Tarife dışı kitaplarda maliyet ve kâr gösterilmez.
- Çevrimdışı iki cihaz benzetimi ve Qt testleri. Canlı müşteri kayıtları kullanılmadı.

## 24.12.2026 · Açık tema denetimi

PR #84 sonrası v2.6.0 yayın kontrolünde açık temada sayfa başlığı ve bekleyen iş filtrelerinin renkleri düzeltildi. Yerel kontrol 720, 1100 ve 1800 piksel genişlikte yapıldı. Kapsam ERP tema katmanıdır.

## 24.12.2026 · Sipariş takibi ve spiral tarifeleri

- Üretim tabanı `587cab80` (PR #83), dal `feature/erp-spiral-tracking`. Merkezi v2.6.0 yayını istendi.
- Fasoncu başına üç dahil üst sınır ve açık uçlu dördüncü aralık. Eski altı ücretli tarifeler 300, 400, 499 sınırlarıyla okunur. Tamamlanan işler kayıtlı fiyat ve sınırları korur.
- Takip ekranında seçime bağlı işlem grupları, baskı filtreleri, geri alma onayı, dar pencerede satır düzeni. Katalog sayfalama ve derleme araç çubuğu düzeltmeleri.
- Canlı Firebase, diğer uygulamaların iş mantığı ve ortak kurulum bu özellik dalında değişmez.

## 24.12.2026 · Yerel derleme havuzu ve sipariş kaydı

- Üretim tabanı `196521bd` · `integration/erp-fason-20261224`. Kapsam ERP ve yerel SQLite. `database.py` kapsam denetiminde entegrasyon dosyasıdır.
- Kod/adres ve pozitif ciro kontrolü, açık Telafi istisnası, kayıt hatasında sepet koruması, eşitleme bekleme bildirimi.
- Kapaklı özetler, fasoncu sekmeleri, ayrı SB/RNK ve dört spiral ücreti. Aktif işler güncel tarifeyi, bitenler kayıtlı tarifeyi kullanır. Eski kayıtlar Atanmadı grubunda kalır.
- Masaüstünde fasoncu başına klasör ve sipariş başına ZIP. Atanmamış toplu işler Atanmadı klasörüne gider.
- Yerel regresyon ve Qt kontrolleri. Canlı RTDB, Hosting, Suite sürümü ve kurulum paketi değişmedi.

**Kod sahipliği:** `main.py`, `ekran_katalog.py`, `ekran_siparis.py`, `ekran_analitik.py`, `ekran_verimlilik.py`, `flexflow*.py`, ERP/Firebase istemcisi, analitik/muhasebe ve ilgili testler.

**Korunacaklar:** Onaylanan Katalog/Siparişler arayüzü, ortak Havuz, personel/owner rolleri, Firebase Auth/RTDB, offline işlem kuyruğu, iade/kargo/ciro hesabı, FlexFlow hareketli gün/takvim filtresi ve günlük değerlendirme.

## Son iş: Katalog kodu değişiminden sonra geçmiş sipariş kimliği · 18.12.2026
- Dal: integration/erp-historical-book-identity-20261218; üretim tabanı 2c18afa01e38a7ea0af3b506810e08a5898cfeba, Suite v2.5.8. Açık Banner PR #78'e dokunulmadı. database.py kapsam sınıflandırması nedeniyle integration dalı; değişiklikler yalnız ERP kaynakları ve testlerinde.
- Firebase sipariş satırındaki değişmez kitap adı/sayfa snapshot'ı tam çekimde, sürümü değişmemiş yerel sipariş dahil, ayrı yerel metadata olarak alınır. Ham kodlar, adet, ilerleme, ciro, tarih, bulut işlem kuyruğu ve ödeme günü imzası değişmez. Yeni katalogda tekil, tam normalize edilmiş isim (bilinen Protetik/Restoratif kısaltmaları dahil) üzerinden güncel kod/kapak/PDF gösterilir; belirsiz kodda yanlış dosya açılmaz, eşleşme bekliyor etiketi kullanılır.
- Kart, arşiv/detay, arama, aktif kitap havuzu ve raporlar birbirine karışan eski kodları ayırır. Katalog revision değişince açık/cache kartları yeniden eşleştirilir. Eski kodlu aktif satırlarda yapısal düzenleme güvenlik nedeniyle engellenir. Ham kodlar ilerleme olayları için korunur; PDF derleme yalnız doğrulanmış güncel kodu kullanır.
- Yerel regresyonlarda kod değişimi, aynı sürüm cache onarımı, katalog-only delta, kitap adı çakışması/eksikliği, eski kod silinmesi, farklı SB/RNK sayfaları, ödeme imzası ve outbox korunması test edildi. Canlı siparişler veya Windows cihazları üzerinde fiilen işletilmedi. Eksik/çok anlamlı snapshot'lar için doğrulanmış eski-yeni eşleştirme dosyası gerekir. Firebase Rules, Hosting, canlı RTDB, mobil kaynaklar ve Suite sürümü değiştirilmedi; Windows CI ayrı doğrulanacak.

## Son iş: Personel çakışma bildirimi ve protan erişilebilirliği · 18.12.2026
- Dal: fix/erp-protan-accessibility-conflict-notice-20261218; üretim tabanı 2fb31b8259bb4c719bdffe570fc72422ff58b9a2, v2.5.8. Açık Banner PR #78 ayrı kapsamda.
- Yeni çakışma bildirimi 14 saniye: oturum başında arşivdeki kayıtlar bilinen durum olarak alınır, içerik parmak izi kopyalanan kayıtların yeniden uyarılmasını önler. Yeni reddedilen işlem görünür, süre sonunda gerçek çevrimiçi/çevrimdışı/kuyruk durumuna dönülür. Yerel arşiv, reddedilen/bekleyen işlemler ve Firebase verisi değiştirilmedi.
- Kırmızı renk görme farklılığı (protanopi/protanomali) öncelikli renk körlüğü modunda üç tema için sRGB kontrast sınırları, yazılı durumlar, mavi/altın, onay işareti, odak ve seçim çerçevesi; kitap H/K sayıları, SB/RNK, takvim durum işaretleri, çizgi desenleri ve numaralı pasta dilimi/legend; katalog, envanter, popuplar ve takipte doğrudan renk kullanan bileşenler. Mevcut tercih anahtarı ve normal tema korunur; kitap kapakları değişmez.
- Araştırma: [W3C WCAG2ICT](https://www.w3.org/WAI/standards-guidelines/wcag/non-web-ict/) / WCAG 2.2 1.4.1, 1.4.3, 1.4.11; [NEI renk görme tipleri](https://www.nei.nih.gov/eye-health-information/eye-conditions-and-diseases/color-blindness/types-color-vision-deficiency); [Machado vd. 2009](https://pubmed.ncbi.nlm.nih.gov/19834201/) (protanopi simülasyonu). Kontrast hedefi küçük metinde 4.5:1, anlamlı görsel sınırda 3:1. Simülasyon klinik doğrulama veya tam WCAG uygunluk belgesi değildir.
- Yerel Linux Qt (PySide6 6.10.3): ERP regresyon 218 test, 208 başarılı, Windows'a özel 10 atlandı. Yeni arşiv, gerçek personel HUD, protanopi paleti, işaret/render ve canlı tema testleri başarılı. Windows CI ve kullanıcı cihazında kabul testi ayrı; Suite sürümü, Rules/Hosting ve diğer uygulama dosyaları değişmedi.

## Son iş: Yerel derleme Windows dosya seçicisi
- Dal: fix/erp-local-file-dialog-com-20261206; üretim tabanı 0a091a907abfb55666140c4fd99a3deebb25e37a; açık PR yok.
- Kullanıcı logunda v2.5.4 ExternalOrderDialog.pick_files satır 190 üzerinde tekrarlanan 0x80040155 (COM interface not registered). Native Windows PDF ve klasör seçimleri yerine Qt widget tabanlı seçim. Çoklu seçim, PDF filtreleme, iptal ve mevcut PDF doğrulama korunur.
- Windows regresyonuna picker seçeneği ve iptal testi eklendi. Fiziksel Windows kabuk hatası yeniden üretilmedi; eski access violation kayıtlarının kesin nedeni ve personel 422 olayı ayrı, doğrulanmadı. Firebase, diğer uygulamalar ve sürüm değişmedi.

## Önceki iş: Brüt/net ciro, ödeme farkı ve sipariş yönlendirmesi
- Dal: integration/erp-accounting-baseline-navigation-20261203; üretim v2.5.3, açık PR görülmedi.
- Brüt ciro kesinti öncesi, net ciro iadeler ve kayıtlı kargo sonrası; net karta tıklanarak döküm açılır. İade istatistiğindeki tekrarlı brüt ciro kaldırılır.
- Önceki net tahsilat yalnız toplam olarak biliniyorsa kargo farkı tahmin edilmez; geçmiş doğrulaması veya gerçek net tutarın açık kullanıcı düzeltmesi mümkündür. Kayıtlı sipariş bazlı onay korunur; ETag kontrolü devam eder. Önceden mahsup edilmiş kargo ikinci defa fark oluşturmaz. Canlı 20 Kasım tahsilatı doğrulanmadı; otomatik düzeltme yok.
- Fark kartı ilgili tamamlanan/arşiv/iade listesindeki kesin sipariş numarasına gider; kitap popup'ı otomatik açılmaz. Kayıtlı iade tutarı ile doğrulanmış ödeme farkı ayrıdır.
- Regresyon testleri eklendi; CI ve yayın ayrı doğrulanır. Firebase Rules/Hosting, diğer uygulamalar, Suite sürümü ve canlı veriler değiştirilmedi.

## Önceki iş: Eski ödeme farkı doğrulama ve hata görünürlüğü
- CI 47134374008: 210/211 test başarılı. Yeni senkron rapor testi önceden seçili tarih aralığıyla ilk refresh sırasında takvim ay/yıl alanlarının henüz kurulmadığını ortaya çıkardı. AnalitikView constructor içinde ay/yıl başlatıldı; test değiştirilmedi. Yeni CI bekleniyor.
- Dal: `integration/erp-accounting-recovery-20261203`; üretim tabanı 5cedabdc1088ea066ac374f792574f70f89d29ab; v2.5.2. Kullanıcı 20 Kasım için 35.931 TL güncel net, eski ödeme bilinmediğinden iki sıfır toplam ve AttributeError ekranı bildirdi.
- `muhasebe_veri.py`, `rtdb_owner_admin.py`: kullanıcı tarafından tetiklenen geçmiş doğrulaması; onay sonrası kaydedilmiş iade/kargo değişikliklerini tersine alır, yalnız eski tam fingerprint eşleşirse önceki net ve sipariş bazını ETag kontrollü saklar. Eksik geçmiş, başka değişiklik veya imza uyuşmazlığında hiçbir tahmin/kayıt yok; gerçek tutar girişi korunur. Ek RTDB okuması yalnız doğrulama tıklamasında.
- `ekran_analitik.py`: bilinmeyen toplamlar —, karma dönemlerde kısmi ibaresi; bilinmeyen tutarda iki ödeme düğmesi devre dışı; geçmiş doğrulama düğmesi. Erken Qt viewport olayında eksik alan kontrolü. HTML aynı ayrımı gösterir.
- `main.py`: hata kutusu ve last_error.txt gerçek satır sonları. Kullanıcının 03.12.2026 14:55:06 kaydı v2.5.2 ekran_analitik.py:730 _render_report → :960 _build_report. Kesin neden: period sözlüğü özet başlığı için metinle eziliyor, sonra period.get çağrısı AttributeError veriyor. period_balances ve period_caption ayrı değişkenler yapıldı. Windows GUI testi raporu senkron çizerek gerçek günlük tabloyu, negatif iade farkını, bilinmeyen günü ve sipariş kartı bağlantısını doğrular. Yeni CI beklenir.
- Testler: hash doğrulamalı geçmiş kurtarma, eksik/uyuşmayan geçmişte ret, belirsiz HTML tutarı. CI bekleniyor; canlı Firebase kayıtları, Rules/Hosting ve diğer uygulamalar değiştirilmedi.

## Önceki iş: Ödenmiş günlerin tutar farkı muhasebesi
- Dal: `integration/erp-accounting-adjustments-20261203`; üretim tabanı 24df88f1e34e2677f0ed12822a39a0e804654690, açık PR yok. rtdb_owner_admin.py entegrasyon sahipliği gerektirdiğinden integration dalı. Suite sürümü değişmedi.
- `muhasebe_veri.py`: onaylanan net tutar kuruş bazında ve sipariş başı mali görünüm saklanır. Güncel net eksi son onaylanan net, işaretli açık fark; iade ve sonradan kargo ücretinde negatif, yeni siparişte pozitif. Görsel gün durumu değişiklikte yeniden ödenmemiş/fark olarak gösterilir; eski tahsilat korunur. Denge: onaylanan net + açık fark = güncel net. Tamamen ödeme onayını kaldırma ayrı kullanıcı teyidi gerektirir.
- `rtdb_owner_admin.py`: eski fingerprint ile yeni fingerprint uyuşmazlığını tek başına ret nedeni yapma; onay sırasında gerçek RTDB siparişlerinin mali görünümünü, önceki muhasebe kaydını ve satır ETag'ini doğrula. Çok günlük yazımlarda ön doğrulama; eşzamanlı değişimde kısmi kayıt açıkça bildirilir. Firebase Rules/Hosting ve sipariş verileri değişmez. Canlı veri üzerinde test yapılmadı. Mevcut yetkili Yönetici cihazlarının aynı yeni sürüme geçirilmesi gerekir; eski istemci yeni alanları bilmez.
- Eski ödeme kayıtlarında net tutar bulunmuyorsa eşleşen eski fingerprint üzerinden güncel tutar doğrulanabilir, ÖDENDİ ile kalıcı baz alınır. Eşleşmeyen veya imzasız kayıtta önceki tahsilat tahmin edilmez; kullanıcı gerçek tutarı seçili gün için girer. Bu bilinmeyen günler açık/ödenmiş toplamlardan ayrılır. Eski sipariş başı baz bilinmediğinde iade/kargo kartları olası kontrol adaylarıdır, kesin fark kaynağı olarak sunulmaz.
- `ekran_analitik.py`, `main.py`, `tema.py`, `ayar_yonetimi.py`: fark günü kesikli çerçeve ve ◇, fark tutarı tooltip, günlük tablo ve HTML raporu; iade, eksik/sonradan değişen kargo ve değişen sipariş kartları normal sipariş ekranına yönlendirir. Silinmiş sipariş kartı açılamaz. Renk dışında şekil ve metin kullanılır.
- `tests/test_accounting_adjustments.py`: iade+kargo negatif fark, yeni sipariş pozitif fark, operasyonel değişiklikten etkilenmeme, yeniden onay, eski tutar girişi, eski fingerprint engelinin giderilmesi ve çakışma kontrolleri. CI beklenir. Fiziksel Windows ve canlı iki cihaz muhasebe testi yapılmadı.

## Önceki iş: Sipariş takibinde nüsha ilerleme hapçıkları ve kompakt filtre
- PR #58 Windows CI 47051581038: 202/203 test başarılı; eski kolileme özeti yalnız `adet`/`koli` içerdiğinden yeni durum çerçevesi yanlışlıkla boş kalıyordu. Kolilenmiş nüshalar hazırlık için alt sınır kabul edilir (yalnız görsel hesap; veri değişmez), mevcut normal koyu tema yeşili korunur. Kısmi kolileme için eski boş çerçeve beklentisi yeni kesikli çerçeve davranışıyla güncellendi; sıfır ilerleme ve canlı tema değişimi kontrolü korunur. Logdaki silinmiş QScrollArea/PrintFilterButtons/QLabel çağrıları için editor ve sipariş listesi layout/scroll zamanlayıcıları ilgili pencereye bağlandı; yeniden çizimde bekleyen layout iptal edilir. Yeni CI sonucu beklenir.
- Dal: `feature/erp-track-progress-pills-20261203`; üretim tabanı e7fc19e224225b2314a952eef3cd3fa507f6831f, v2.5.0, başka açık PR yok.
- `siparis_ilerleme_gostergesi.py`, `editor_siparis.py`: Hazır/Koli sayaçları ile −/+ arasında dolu/boş hapçıklar; alan yeterliyse 1–12 nüsha ayrı gösterilir, sığmayan adette oransal bar ve kesin x/y sayacı korunur. Tek widget/işlem satırı; ekstra per-copy widget yok. Mevcut hazırlama/kolileme mantığı değişmez.
- `kart_siparis.py`: yalnız aktif detay kartında 3 px kesikli (kısmi) veya düz (tam) durum çerçevesi ve hover vurgusu, normal mavi/yeşil, renk körü modunda sarı/camgöbeği. Canlı tema değişiminde gerçek ilerleme bilgisi korunur. Kapak dolum efekti ve seçim kutusu devam eder.
- `siparis_baski_filtresi.py`, `tema.py`, `ayar_yonetimi.py`: aktif detayda Tümü / ⚫ Siyah-Beyaz / 🎨 Renkli tıklamalı butonlar, önceki yerel tercih anahtarı korunur; hazırlanmayan/kolilenmeyen ile kesişim. Hepsini seç 96 px; geniş pencerede tek satır, darda iki satır. Havuz ve arşiv detayında eski açılır filtre korunur.
- GUI regresyonunda tıklama, tek seçim, mevcut karma varyant güvenliği, hapçık sayısı/oransal fallback, tam/kısmi çerçeve, canlı renk körü modu ve tercih kalıcılığı kontrolleri eklendi. CI henüz doğrulanmadı; fiziksel ekranda piksel/hover ve dar pencere ölçümü yapılmadı. Diğer uygulamalar, Firebase Rules/Hosting ve ortak sürüm değişmedi.

## Önceki iş: Baskı türü filtreleri, tarih modu ve ERP arayüz yükü
- PR #56 ilk Windows çalışması 46980420344: 203 unittest başarılı (OK), ancak Python çıkış kodu sıfır olmadığı için iş başarısız. Kesin native kapanış nedeni logda yok. GUI kaynağı ömrü riskini azaltmak için thumbnail cache QPixmap yerine CPU QImage saklar, QSettings filtre bileşenine parent edilir ve sinyal closure döngüsü kaldırılır. Yeni GUI fixture'ları DeferredDelete ile kapatılır. Hiçbir test atlanmadı; yeni CI beklenir.
- Dal: `integration/erp-print-type-filters-20261203`; başlangıç üretim SHA 7ffd577c78a9fa2e37e19c3676eb6630e8667c81, açık diğer PR yok. Suite sürümüne dokunulmadı. İlk PR #55 kapsam kontrolü database.py ortak dosyasını integration olarak sınıflandırdı; aynı değişiklikler entegrasyon dalına taşındı. Kapsam kontrolü ve test kuralları değiştirilmedi. Hedef merkezi v2.5.0.
- `editor_siparis.py`, `ekran_kitap_havuzu.py`, `siparis_baski_filtresi.py`: Tümü / ⚫ SİYAH-BEYAZ / 🎨 RENKLİ. Genel bakışta adet, ilerleme ve sipariş bağlantıları seçilen varyanttan; detayda kartlar ve varyant panelleri aynı filtreye göre gizlenir. Hazırlanmayan/kolilenmeyen filtreleriyle kesişim; bu iki ilerleme filtresi eskisi gibi birbirine alternatif. Seçim görünüm başına yerel INI dosyasında hatırlanır. `database.py`: toplu işlemler yalnız görünür seçili varyantlar; önceki API çağrıları değişmez. Filtreyle seçili kitap derlemesinde tür korunur; tüm sipariş derleme tüm PDF'leri alır.
- `ekran_siparis.py`: tamamlanan siparişlerde kayıt ve tamamlanma tarihi seçimi; tarih listesi ve takvim aynı alanı kullanır. Son üç gün/arşiv ve iade/kargo kapsamı korunur. Bilinmeyen tamamlanma tarihleri için kayıt tarihi modu kullanılabilir.
- `tema.py`, `ayar_yonetimi.py`, `kart_siparis.py`: daha büyük okunabilir takip etiketleri, nötr SB ve sıcak RNK tonları. Çok küçük liste kapaklarında mevcut kısa SB/RNK rozetleri korunur.
- Performans: `widgets.py` sınırlı ortak thumbnail cache ve kapak yolunu memoize etme; `ekran_siparis.py` yalnız değişen ilerlemeyi güncelleme, liste sırası aynıysa layout söküp takmama, görünmeyen sipariş kartlarını silme, tarih seçenekleri aynıysa yeniden üretmeme; `ekran_kitap_havuzu.py` değişmeyen kartları tekrar kullanma ve scroll koruma; detayda tek varyant indeksi ve gereksiz seçim/style taramalarını azaltma; `main.py` cloud UI coalescing 300 ms. Senkron veri yazımı, durable outbox, Firebase Rules/Hosting ve Print Surveillance kodu değiştirilmedi. Gerçek spool yükünde profil/Windows fiziksel test yapılmadı, donmaların tamamen giderildiği iddia edilmez.
- Karma varyant, güvenli toplu hazırlama/kolileme, filtre hatırlama, genel bakış kart reuse ve tamamlanan tarih modu için GUI regresyonları eklendi. CI ve yayın ayrı doğrulanacak.

## Önceki iş: Katalog tipi düzenleme kartları ve yeniden ZIP derleme
- Dal: `fix/erp-catalog-style-edit-cards-20261130`; hedef merkezi patch v2.4.1.
- `widgets.py`, `editor_siparis.py`, `ekran_derleme_havuzu.py`: normal ve yerel düzenleyicilerde aynı sabit boyutlu kapak kartı, üstte başlık/sayfa, altta SB/RNK renkli adet şeritleri; sayıyı gizleyen iç içe QSpinBox yerine katalog tipi QLabel üzerinde yazı tipi ve Qt metin yerleşiminden bağımsız 5×7 rakam deseniyle oluşturulan sayı görseli, sabit genişlikli pill, çift tıklamayla sayısal giriş ve +/-; eski RNK satırları korunur, desteklenmeyen yeni RNK gizlenir. Yerel salt okunur ayrıntı şeritleri, katalog ve takip ekranı değişmez. Dış PDF kartları PDF etiketi kullanır. Grid yeniden boyutlanırken değerler korunur.
- `tema.py`, `ayar_yonetimi.py`: yalnız yeni kart/alan seçicilerinde tema kontrastı ve padding; mevcut katalog görünümü korunur.
- `siparis_derle.py`: yeniden derlemede mevcut ZIP'e dokunmadan benzersiz dosya adı, geçici tamamlanmış arşivde dizin/talimat doğrulaması, boş hedef dosya oluşturmadan atomik yayın, küçük PDF'de zorunlu ZIP64 kaldırıldı. PDF içeriği ve yarım baskı talimatı korunur; ikinci tam CRC okuması yapılmaz. Büyük ZIP'lerde gerekliyse ZIP64 devam eder; Windows Explorer ve kullanıcının bozuk ZIP örneği fiziksel ortamda doğrulanmadı. Yeni ZIP adı sonuç penceresinde gösterilir. Gerçek yavaşlık/bozuk arşiv nedeni kesin olarak yeniden üretilemedi.
- `tests/test_gui_windows.py`, `tests/test_derleme_havuzu.py`: adet sayacının sahipli QImage piksel karşılaştırması, gerçek widget render ve geometri kontrolü, düzenleme, yerel grid, normalden yarım baskıya geçiş sonrası ikinci ZIP, CRC ve önceki arşivin korunması. CI ve yayın ayrı doğrulanır. Firebase/yerel kayıt şeması ve diğer uygulamalar değiştirilmedi.

## Önceki iş: Sipariş bazlı yarım sayfa maliyet hesabı
- Kullanıcının son kararı: serbest notlardan otomatik tahmin yapılmaz; Yönetici yerel siparişinde açık onay kutusu kullanılır. Katalog yerel kayıt, dış PDF oluşturma ve yerel düzenleme ekranlarında aynı seçenek.
- SQLite yarim_baski kolonu eski kayıtlarda 0 varsayılanıyla eklenir; eski PDF sayfaları, arşivler ve sipariş ID'leri değişmez. Her kitap nüshası için (sayfa+1)//2 baskı yüzü; SB/RNK ve spiral dilimi bu değerden hesaplanır. Toplam orijinal sayfa ayrıca gösterilir. Değişiklik eski ZIP göstergesini geçersiz kılar; yeni ZIP talimatında 2 sayfa/1 yüz ve baskı yüzü sayısı yazılır, PDF baytları değişmez.
- Önceki Windows testindeki yanlış kart sırası varsayımı kaldırıldı; adet düğmelerinin erişilebilir adıyla doğru kitap/variant tıklanır. Yeni testler yuvarlama, spiral, eski veritabanı geçişi, ZIP ve canlı PDF önizlemesi.
- Aynı PR #51 ile tüm ERP revizyonları birlikte test edilir; hedef merkezi Suite v2.4.0. Gerçek Windows ekran/ses ve büyük PDF testi yapılmadı; yeni Ozan kaydı yok, yerel Türkçe Windows TTS veya iki ton fallback kullanılır.

## Aynı PR: Dış PDF'lerden yerel sipariş oluşturma
- Aynı ERP PR #51 (`integration/erp-editor-update-alert-20261130`) genişletildi; başka iş akışı PR'ı yok. Önceki PR'ın Windows testinde 30px adet kutusu 21px'e düşüyordu; kapsamı sınırlı QSS min/max yüksekliği düzeltildi.
- `ekran_derleme_havuzu.py`: Yerel Derlemeler iç sekmelerinin yanında Dışarıdan sipariş yükle; birden çok PDF, sipariş kodu (zorunlu), ciro, not, her PDF için SB/RNK/adet, gerçek PDF sayfa sayısı ve anlık maliyet/kâr önizlemesi. Her PDF bir kitap kabul edilir. Kopyalama QThread üzerinde, iptal edilebilir; detayda dış PDF adı ve sayfası, düzenlemede baskı türü ve adet değiştirilebilir. Yeni dış PDF ekleme yalnız yeni sipariş penceresindedir.
- `siparis_derleme_havuzu.py`: UUID kimlikli dosyalar `owner_derleme/external_pdfs` içine byte-byte kopyalanır, kopyadan sayfa sayısı doğrulanır; orijinaller değişmez. Kaydetme hatasında/iptalde yeni dosyalar temizlenir, mevcut kayıtlar korunur. SQLite şeması değişmez, JSON kitap snapshot'ında dış PDF işareti bulunur. Sipariş silindiğinde dosyalar korunur. Yerel arşiv yedeği için SQLite ile birlikte external_pdfs klasörü de saklanmalı.
- `siparis_derle.py`: dış PDF arşiv kökü yalnız yerel siparişler için; güvenli kimlik ve dizin doğrulaması, katalog PDF klasörü dışarıdan alınmış sipariş için gerekmez. Katalog kitabı ile karışık siparişler mevcut kütüphaneyi de kullanır. ZIP adı D001.zip ve orijinal PDF bytes korunur.
- `tests/test_derleme_havuzu.py`, `tests/test_gui_windows.py`: gerçek Qt PDF sayfa sayımı, maliyet, düzenleme, kaynak silinse de ZIP, iptal/hata ve arşiv koruma. Fiziksel kullanıcı ekranı ve büyük PDF yükleme testi yapılmadı. Firebase, Personel, normal katalog, Suite sürüm dosyaları ve diğer uygulamalar değiştirilmedi.

## Aynı PR: Kompakt sipariş düzenleyicisi ve düzenleme anonsu
- Dal: `integration/erp-editor-update-alert-20261130` · PR: bu dalın GitHub PR'ı. ERP düzenleyicisi ve ERP Personel bildiricisi; bildirici dosyalarını mevcut kapsam kontrolü entegrasyon olarak sınıflandırdığı için tek entegrasyon PR'ı, kapsam kontrolü kuralları değiştirilmez.
- `editor_siparis.py`, `tema.py`, `ayar_yonetimi.py`: 168px sabit kartlar, 66×93 kapak, adet kontrolleri kapaktan önce; RNK seçeneği yalnız katalog destekliyorsa veya eski siparişte RNK satırı zaten varsa. Öneri listesi ilk iki karakterde anlık güncellenir, tam kod eşleşmesi öncelikli, 60 sonuç üst sınırı ve mevcut katalog eşleştirme mantığı korunur. Koyu/açık/kontrast tema.
- `alfa_rtdb.py`, `bildirim_durumu.py`, `bildirim_servisi.py`: mevcut Personel tray bildiricisi ve mevcut RTDB okuması üzerinden yalnız açık/havuz siparişinin yeni, okunmamış iş revizyonuna bir defa düzenleme anonsu. Revizyon ID'si yerel bildirim durumuna kaydedilir; ilk açılış/epoch reset geçmişi anons etmez, onay ve üretim checkbox'ları yeni ses üretmez. Yeni sipariş anonsları korunur; eşzamanlı gelişte düzenleme anonsu 6 saniye sonra çalar.
- `bildirim_sesleri.py`: ayrı Türkçe düzenleme cümlesi; isteğe bağlı yerel siparis_duzenleme.m4a/mp3/wav, yoksa Windows'ta yüklü Türkçe Qt TTS sesi; Türkçe ses yoksa iki ayrı uyarı tonu. Yeni Ozan kayıtları, ayarlar ve yeni sipariş sesleri değiştirilmez. Gerçek ses cihazı veya Türkçe ses paketi doğrulanmadı; yeni hazır Ozan kaydı bu PR'da eklenmedi.
- `tests/test_gui_windows.py`, `tests/test_notifications_and_covers.py`: anlık arama, kart/renk, revizyon tekrar engeli, reset ve ayrı anons metni. Gerçek Windows ekran/ses testi yapılmadı; CI ve merkezi Setup ayrı doğrulanır. Firebase Rules/Hosting, veriler, Suite sürüm sabitleri ve diğer uygulamalar değişmedi.

## Önceki iş: Yerel fason maliyeti ve brüt kâr
- Dal: `feature/erp-local-fason-cost-20261128` · PR: bu dalın GitHub PR'ı.
- `siparis_derleme_havuzu.py`: mevcut tarihsel kitap sayfa/adet/baskı türü snapshot'larından SB sayfa 45 kuruş, RNK sayfa 55 kuruş; her fiziksel kitap için 1–300 sayfa 30 TL, 301–400 35 TL, 401–499 40 TL, 500+ 45 TL. 300 ve 400 alt dilime, 500 son dilime dahil. Para hesabı tam sayı kuruş; brüt kâr = ciro − fason maliyeti, marj = toplam brüt kâr / toplam ciro × 100.
- `ekran_derleme_havuzu.py`: kitap/SB/RNK/toplam sayfa, ciro, maliyet ve brüt kâr sütunları; iki grubun ayrı toplamları, maliyet/kâr/marj KPI'ları, maliyet kırılımı ve tarife, düzenleme popup'ında canlı önizleme. Sayfa bilgisi eksikse maliyet/kâr/marj gösterilmez; sıfır ciroda marj yok. Kargo, vergi, diğer giderler dahil değildir.
- Tarife şu an sabittir ve eski/yeni yerel kayıtlara aynı şekilde uygulanır; geçmişe ayrı tedarikçi fiyatı ya da fiyat ayarı eklenmemiştir. SQLite şeması, siparişler, ZIP notları, Firebase, Personel ve diğer uygulamaların iş mantığı değişmez. Maliyet bilgisi fason ZIP'e aktarılmaz.
- `tests/test_derleme_havuzu.py`, `tests/test_gui_windows.py`: sınırlar, çoklu baskı, ağırlıklı marj, eksik sayfa, gruplar ve düzenleme önizlemesi. CI ve merkezi yayın ayrı doğrulanır; gerçek kullanıcı ekranı manuel test edilmedi.

## Önceki iş: Yerel Derlemeler ayrıntı, düzenleme, silme ve tek sekme
- Dal: `fix/erp-local-derleme-detail-edit-20261128` · PR: bu dalın GitHub PR'ı.
- `main.py`: üstte tek Yönetici sekmesi Yerel Derlemeler; içeride Derleme Havuzu ve Bitmiş Derleme Siparişleri geçişi, gruba özel toplamlar korunur.
- `ekran_derleme_havuzu.py`: okunamayan salt metin popup yerine mevcut kitap kapak bileşeni, yatay şerit, SB/RNK adet ve sayfa bilgisi; düzenleme ekranında referans, ciro, not, kitap arama/ekleme, kaldırma ve adet kontrolü. Tekli düzenleme, çoklu onaylı silme. Bitmiş kayıt düzenlenirse bitiş durumu korunur; baskı içeriği değiştiğinde eski ZIP göstergesi temizlenir, dosya silinmez.
- `siparis_derleme_havuzu.py`: mevcut SQLite kayıtlarını ve sayacı koruyan deleted_at kolon geçişi, atomik soft delete, snapshot korumalı edit, eski ZIP sonucunun yeni kaydı ezmesini önleyen kontrol. Eski ID'ler yeniden numaralanmaz; görünüm D001, D002... olur. Silinen kayıtlar iki listeden ve toplamdan çıkar, veritabanında saklanır; geri yükleme arayüzü eklenmedi.
- `siparis_derle.py`: yeni yerel ZIP adı D001.zip; eski ZIP dosyaları yeniden adlandırılmaz/ezilmez. Aynı isim varsa mevcut benzersiz ad mantığı korunur. Normal ERP ZIP adları aynı.
- `tema.py`, `ayar_yonetimi.py`: yerel tablo seçili satır ve adet bilgisi okunaklı; notlar mevcut tema uyumlu OrderNoteInput. Normal iş akışı, Personel ve Firebase etkilenmez.
- `tests/test_derleme_havuzu.py`, `tests/test_gui_windows.py`: SQLite migration, snapshot/edit, soft delete, yeni ZIP adı, iç sekme ve kapak/adet UI regresyonları. Gerçek Windows cihazı/ekranı manuel test edilmedi. CI ve ortak yayın ayrı doğrulanır.

## Önceki iş: Yönetici yerel derleme havuzu ve bitiş onayı
- Dal: `feature/erp-local-derleme-pool-20261128` · PR: bu dalın GitHub PR'ı.
- `siparis_derleme_havuzu.py`: ayrı `owner_derleme/siparisler.sqlite3` deposu, bağımsız D-00001 numaraları, tarihsel kitap/sayfa fiyat snapshot'ı, kuruş cinsinden ciro, açık ve bitmiş siparişler. Toplu bitiş/geri alma tek SQLite transaction ile yapılır; hazırlama ve koli alanları yoktur.
- `ekran_derleme_havuzu.py`: aynı ekranın iki alt grubu, her grubun tüm kayıtları üzerinden dört toplam, sipariş ayrıntısı, çoklu seçili ZIP derleme, son ZIP tarihi ve operatör bitiş onayı. ZIP üretimi bitiş onayı değildir. Her sipariş ayrı ZIP, mevcut orijinal PDF paketleme sistemi korunur.
- `ekran_katalog.py`, `main.py`: Yöneticiye özel yerel kaydetme düğmesi ve iki Siparişler alt sekmesi, ortak ERP sipariş oluşturma fonksiyonuna uğramaz. Personel düğme/sekme/depo oluşturmaz; yerel kayıtlar genel ciro, analitik, bildirim ve RTDB kuyruğuna dahil edilmez. Normal sipariş rotası korunur. Aynı Windows kullanıcı hesabından dosya sistemi erişimi engellenmiş değildir; bu bir şifreli kasa değildir.
- `siparis_derle.py`: yerel ZIP adı ayrı (`Derleme D-00001.zip`); orijinal normal sipariş ZIP adı değişmez. Yerel PDF kitaplık ayarları yeniden kullanılır. Bu ilk sürüm ayrıntıyı salt okunur gösterir; yerel kayıt düzenleme/silme ve buluta aktarım eklenmedi.
- `tests/test_derleme_havuzu.py`, `tests/test_gui_windows.py`: kalıcılık, bağımsız toplamlar, atomik onay, ZIP'in tamamlamaması, Personel yalıtımı ve normal ERP oluşturma fonksiyonunu atlama testleri. Gerçek kullanıcı bilgisayarı ve canlı Firebase testi yapılmadı.
- Özellik sürümü için merkezi hedef v2.2.0; bu PR ortak Suite sürüm dosyalarını, kurulum sistemini veya canlı veriyi değiştirmez. Yerel verinin yedeği ayrı SQLite dosyasıdır; normal sipariş JSON yedeğine dahil edilmez.

## Önceki iş: Sipariş düzenleme kartları, arama ve kare HUD
- Dal: `fix/erp-order-editor-grid-hud-20261127` · PR: bu dalın GitHub PR'ı.
- `editor_siparis.py`: iç miktar editörü ayrı stil, sabit boyut ve sıfır iç boşluk; mevcut +/- ve doğrudan yazma korunur. Kartlar mevcut miktar widget'ları kaybedilmeden viewport genişliğine göre soldan sağa yerleşir.
- Kitap önerileri 6 karakterden sonra 150 ms gecikmeyle mevcut katalog arama mantığıyla filtrelenir, en fazla 60 sonuç gösterilir. Tam kitap kodu (# ile veya olmadan) doğrudan eklenebilir. SB/RNK doğrulaması ve sipariş kayıt mekanizması korunur.
- `main.py`, `tema.py`, `ayar_yonetimi.py`: Personel/Yönetici ortak 48×48 vektör ikonlu HUD, tema uyumlu arama/adet kontrolü. Bulut durum etiketi ayrı 110×48; diğer uygulamaların iş mantığı değişmez.
- `tests/test_gui_windows.py`: yeni regresyon senaryoları eklendi; Windows CI sonucu PR üzerinden doğrulanmalı. Yerel/gerçek Windows ekran ve canlı Firebase testi yapılmadı.
- Veri, canlı Firebase Rules/Hosting ve ortak Suite sürüm dosyaları değiştirilmedi. Patch sürümü v2.1.3 ayrı merkezi release PR'ı ile, kalite kapıları geçtikten sonra hazırlanabilir.

## Önceki iş: v2.1.1 HUD sadeleştirme ve Qt ampersand düzeltmesi
- Dal: `fix/erp-hud-single-update-mnemonic`. Tek Duyurular ve Güncelleme Merkezi düğmesi, daha geniş 48×38 kontroller, 110 px bulut göstergesi; Personel hata bildirimi korunur.
- Qt QPushButton literal ampersand için `&&` kullanır; kullanıcıya Bildirimler & Cihazlar görünür. Yönetici/Personel smoke testleri güncellendi.
- Yeni Suite sürümü bu PR'da yükseltilmez; canlı veriler ve diğer uygulamalar değişmez.

### GitHub erişimi / yeni sohbet başlangıcı
- Doğrudan bağlı GitHub araçlarıyla depo, gerçek üretim dalı `firebase-rtdb-final`, latest release ve açık PR'ları kontrol et. Varsayılan `main` kullanılmaz.
- GitHub bağlayıcısının okuma/yazma, branch ve PR işlemlerini önce keşfet ve gerçek repo yanıtındaki izinleri doğrula. Genel web veya git clone erişim hatası tek başına bağlayıcının yetkisiz olduğu anlamına gelmez.
- Erişim yok demeden önce bağlı GitHub araçlarıyla dene, gerçek hata kodunu belirt. Başarılı olmayan commit/merge/release için tamamlandı deme.

## Önceki iş: Çalışma ayarları, birleşik cihaz/bildirim sekmesi ve HUD

- v2.1.0 kullanıcı ekran görüntülerine göre PDF ve Excel eş hizalı kartlar; ortak görünüm kartı, eş yükseklikte pillbox gezinme ve temaya uyumlu HUD.
- Yönetici ve Personel: Bildirimler & Cihazlar; sol dört gerçek Ozan anonsunun ayrı dinleme düğmeleri ve rastgele dinleme, sağ Yönetici cihaz yönetimi veya Personel kendi cihazı. Güncelleme merkezi üst HUD'da, cihaz kalkanıyla ayarlar yanında; küçük ekranlarda ana gezinme ikinci satıra iner.
- Otomatik Personel anonsu yalnız dört Ozan kaydından rastgele biri. Eski ses seçenekleri ve Windows TTS/ton fallback kaldırıldı; eski ayarlar otomatik yeni moda geçer. Yönetici önizleme sipariş oluşturmadan çalışır. Başka uygulama, Firebase, canlı veriler ve Suite sürüm numarası değiştirilmez.
- Ayrı entegrasyon PR'ı; otomatik kontroller ve Setup yayını ayrı doğrulanır.

## Önceki iş: Canva Ozan M4A yerel anons desteği (v2.1.0)

- Canva Türkçe Ozan sesinin indirilen M4A dosyaları doğrudan desteklenir; `ozan_1.m4a`–`ozan_4.m4a` tercih edilir. WAV ve MP3 alternatifleri de korunur. Qt Multimedia yerel oynatma, asenkron hata sonrası WAV/Windows Türkçe ses/ton fallback'i ve oynatıcı ömrü yönetimi eklendi.
- Personel, Yönetici ve AlfaBildirim paketlerine Qt Multimedia ve assets dahil edilir; ElevenLabs bağlantısı geri eklenmez. Dört gerçek Canva Ozan M4A çıktısı kullanıcı tarafından depoya eklendi; boyutları ve SHA-256 değerleri özgün dosyalarla birebir eşleşiyor.
- Mevcut canlı Firebase Rules değiştirilmedi. Yayındaki Suite v2.0.53, merkezi 2.1.0 taslak PR #37 henüz yayınlanmadı. Bu değişiklik ayrı entegrasyon PR'ıyla birleştirilip sürüm adayına dahil edilir.

## Önceki iş: v2.1.0 Yönetici / Personel sadeleştirme ve kararlılık
**Dal:** `integration/erp-v210-admin-refurb` · ERP + ortak Rules/kurulum hazırlığı içeren entegrasyon PR'ı. Mobil, Banner ve Print iş mantığı değiştirilmez.

- Kullanıcı isteğiyle geçmiş checkout notlarının otomatik kurtarması tamamen kaldırıldı. Yeni mobil siparişlerde `order_note`, 2000 karakter ve ilk uyarı davranışı korunur. Mevcut siparişler ve geçmiş notlar yeniden yazılmaz. ETag sayaç/revision çakışmasının tekrarı 503 geçici durumudur; iş kuyruğu kalıcı reddedilmiş sayılmaz.
- Hata Merkezi: çoklu seçim, arama, filtre, toplu inceleme/silme, görünür incelenmiş kayıtların temizlenmesi, HTTP kodu ve yeni raporlarda güvenli işlem aşaması. Eski bulut çakışma arşivi buraya taşındı. Rapor silinmeden inceleme onayı silinmez; başarısız kayıtlar HTTP koduyla gösterilir.
- Cihazlar: isim/UID araması, kısa UID, kendi cihazı etiketi, kayıt zamanı/varsa son bağlantı, yeniden adlandırma ve pasif kayıtların ETag korumalı temizlenmesi. Etkin owner rolü zorunlu, aktif cihazlar ve kendi cihazı korunur. Personel onayında mevcut owner rolü ezilmez. Repo Rules üyelik silmeyi yalnız pasif diğer üyeyle sınırlar; canlı Rules **yayımlanmadı**.
- İşlem günlüğü: tarih başlıkları, yeni/eskiden yeniye göre zaman gruplaması, aynı sipariş/cihaz/aktivitenin 120 saniyelik grupları, her hareketin gerçek zaman damgası, arama/aktivite filtresi, temaya uygun renk/hover. Erişilemeyen eski audit kaydı yeni işlem listesini bozmaz. Sistem sağlığı ekranı kaldırıldı.
- Derleme yalnız Yönetici'de: bütün ZIP kontrolleri ve giriş koruması, Personel PyInstaller paketinde `siparis_derle` modülü hariç bırakıldı. Personel PDF açma/kapak işlemleri korunur.
- Uygulama Ayarları: PDF kitaplık sol, Excel katalog sağ, temalar ve kontrast altında; ayrı Bildirimler ve Güncelleme tabı. Sağ üstte kalkan cihaz yetkisi ve en sağda ayarlar, çakışma uyarısı 14 saniye.
- ElevenLabs ağ/API ve UI entegrasyonu kaldırıldı. Dört sabit Türkçe anons metni, yerel WAV oynatma ve yüklü Windows Türkçe sesi/ton fallback'i. Canva Ozan gerçek ses varlıkları PR #38 kapsamında sonradan temin edildi. Eski şifreli dosyalar ve kullanıcı ayarları zorla silinmedi.
- **Denetim:** Başlangıçta 52 dal ve sıfır açık PR incelendi; kapatılmış PR kayıtları ve 11 seçili eski ERP/Firebase dalının ancestry/diff özeti kontrol edildi. Eski ayrışmış dallar yeniden merge edilmedi; diğer workstream'ler değiştirilmedi. Artık depoda olmayan auto_eslestir modülüne bağlı eski Personel giriş dosyası güncel, yetki ayrımlı girişe uyarlandı. Kullanıcı isteğine uygun elle test/Windows derlemesi çalıştırılmadı; otomatik PR kapıları devreye girebilir. Gerçek Firebase canlı izinleri ve kullanıcı bilgisayarları test edilmedi.
- **Yayın:** Hedef 2.1.0 ayrı merkezi release dalında hazırlanacak. PR/CI/Release ve canlı Rules onayı ayrı tutulur. Ozan M4A kaynakları PR #38'de doğrulandı; canlı yetkiler ve Setup yayını ayrıca doğrulanır.

## Önceki iş: Issue #32 — Eski mobil checkout notlarını zarar vermeden kurtarma (kaldırıldı)
**Dal:** `fix/erp-reconcile-mobile-checkout-notes-issue32` · **PR:** Bu dalın ERP PR'ı.

- **Kök neden:** Son yayımlanan Suite v2.0.52, PR #30'un not aktarımını ve PR #31'in ZIP notunu içermiyordu. Mobil PR #33 üretime birleştirildi; ERP kurulumunun güncellenmesi gerekiyor.
- `alfa_rtdb.py`: `_adopt_checkout` mevcut UUIDv5 checkout order'ı için orijinal istekte dolu not varsa ETag korumalı salt alan onarımı yapar. Sadece mevcut `id`, `workspace_id`, `client_request_id` eşleşiyorsa; `order_note` ve `order_notice` anahtarları hiç yoksa onarım yapılır. Başka not, mevcut/okunmuş uyarı, silinmiş sipariş, sahipsiz kayıt korunur.
- Kurtarılan note + `make_notice(None, order)` ile `initial_note` bir defada eklenir; sadece `version`, `updated_at` güncellenir. Mevcut sipariş numarası, kitaplar, hazırlık/koli, durum, ciro, kargo, geçmiş ve event_log dokunulmaz. ETag yarışında yeniden kontrol edilir; yinelenen order oluşturulmaz.
- Bellek içi `_checkout_notes_checked` aynı oturumda eski checkout kayıtlarının sürekli yeniden sorgulanmasını azaltır; tekrar başlatma/retry idempotenttir.
- `tests/test_checkout_note_recovery_erp.py`: önceden notsuz içe alınmış sipariş, mevcut farklı not/uyarı/okunmuş uyarı/silinmiş/mismatch kayıt, tekrar çalışma, kaynakta not yoksa onarımsız bırakma testleri.
- **Sınırlar:** Yalnız Firebase checkout isteğinde hâlâ saklı not kurtarılabilir. Kaynak checkout notu yoksa uydurulmaz. Canlı Firebase erişimi veya veri onarımı bu PR'da yapılmadı; düzeltilmiş importer ancak güncellenen Windows kurulumundan sonra çalışır. Canlı Rules ve Hosting değiştirilmez.
- Mobil PR #33 dosyalarına dokunulmaz. Merkezi Suite Release ayrı `integration/release-...` PR'ıyla yürütülür.

## Önceki iş: Sipariş notunu fason baskı talimatına ekleme
**Dal:** `fix/erp-compile-print-instruction-order-note-20261126` · **PR:** GitHub'da bu dalın PR'ı.

- `editor_siparis.py`: derleme worker'ının sipariş snapshot'ına mevcut `order_note` alanı eklenir.
- `siparis_derle.py`: `BASKI_TALIMATI.txt` önceki sipariş kodu / toplam sayfa / toplam kitap özetini korur; not varsa boş satır ve **Sipariş Notu:** başlığı altında tam metni ekler. Boş notta üç satırlık çıktı değişmez.
- `tests/test_order_compile_zip.py`: çok satırlı Türkçe notun ZIP'e aktarıldığı ve boş notun çıktıyı değiştirmediği kontrolü.
- Kapsam yalnız ERP Personel/Yönetici, yerel ZIP; Firebase, mobil katalog, diğer Suite uygulamaları, ortak sürüm ve veri kayıtları değiştirilmez.

## Önceki iş: Mobil checkout sipariş notunu ERP uyarı sistemine aktar
**Dal:** `integration/checkout-note-erp-rules-20261125` · PR: Bu dalın entegrasyon PR'ı.

- `alfa_rtdb.py::_adopt_checkout`: mobil `order_note` alanının tipini ve 0–2000 karakter sınırını doğrular, mevcut `siparis_uyari.clean_note` ile temizler. Boş not uyarı doğurmaz; dolu not siparişin `order_note` alanına ve `make_notice(None, order)` aracılığıyla `initial_note` / okunmamış `order_notice` uyarısına aktarılır.
- `firebase/database.rules.json`: checkout içinde isteğe bağlı `order_note` yalnız string, en fazla 2000 karakter. Mülkiyet doğrulaması, oluşturma-only koşulu, istenmeyen alan reddi ve diğer güvenlik kuralları aynı kalır. **Canlı Rules/Hosting yayını yapılmadı.**
- `tests/test_mobile_checkout_note_adoption.py`: notlu/notsuz sipariş, tam 2000 sınırı, geçersiz değer, ilk uyarı/onay ve tekrarlı checkout idempotensi için çevrimdışı test.
- **Bağımlılık:** mobil PR #29 açık ve mobil payload notları şu an bilerek gönderemiyor. Bu entegrasyon PR'ı mobil dosyaları değiştirmez. PR #29 mobil sahipliğinde tamamlanmalı; canlı notlu sipariş için ayrıca açık Rules dağıtım onayı ve mobil gönderimin etkinleştirilmesi gerekir.
- Suite sürümü ve kurulum dosyaları, canlı Firebase siparişleri ve diğer uygulamalar değişmez.

## Önceki iş: ZIP kitap miktarı öne alındı ve talimat özeti sadeleşti
**Dal:** `fix/erp-zip-quantity-prefix-summary-20261122` · **PR:** GitHub'da bu dalın PR'ı.

- `siparis_derle.py`: PDF adları `2 ADET - DOSYA_<rastgele>.pdf` (1 adet dahil) biçiminde; arşiv adından yalnız miktar ve rastgele kimlik okunur. Baskı talimatı yalnız **Sipariş Kodu**, **Toplam Sayfa Sayısı** ve **Toplam Kitap Sayısı** alanlarını içerir.
- Sayfa hesabı `Database._book_page_count` ile eşdeğer: sipariş satırındaki tarihsel `sayfa_birim` / `sayfa` değeri, yoksa katalogdaki sayfa sayısı. Siyah/renkli kopyalar ve tekrarlar adetle çarpılır. Tekli/seçili ZIP'in sayfa/kitap toplamı yalnız paket içindeki kitaplara aittir.
- `tests/test_order_compile_zip.py`: dosya adı başındaki 1/2/5 adet, üç satırlık özet, seçili sipariş, tarihsel sayfa ve katalog fallback testleri.
- PDF kaynak baytları olduğu gibi ZIP'e aktarılır; yeniden sıkıştırma/anonimleştirme ve Firebase aktarımı yoktur. Diğer Suite uygulamaları, sürüm ve kullanıcı verileri değişmez. Windows CI PR üzerinde kontrol edilir.

## Önceki iş: Fason ZIP derlemeyi hızlandırma (raster/anonimleştirme kaldırıldı)
**Dal:** `fix/erp-fast-raw-pdf-zip-20261121` · **PR:** Bu dalın GitHub PR'ı.

- `siparis_derle.py`: 300 DPI rasterizasyonu, PDF yeniden yazımı ve metaveri temizleme kaldırıldı. PDF kaynak baytları doğrudan ZIP'e, yeniden sıkıştırılmadan (ZIP_STORED) yazılır. Masaüstü ZIP adı ve Siyah/Renkli klasörleri, rastgele PDF adları, adet uyarıları, talimat dosyası, dosya eksikse işlem iptali korunur.
- `editor_siparis.py`: anonimleştirme yazıları kaldırıldı; sade orijinal PDF aktarımı ve dosya bazlı ilerleme görünür. Arayüz kilitlenmez.
- `tests/test_order_compile_zip.py`: ZIP içindeki PDF'nin kaynakla birebir aynı baytlardan oluştuğu, metaveri örneklerinin korunduğu, klasör/adet/iptal/eksik dosya akışı doğrulanır.
- **Bilgi:** Rastgele dosya adları gerçek kitap ismini yalnız ZIP giriş adından gizler; orijinal PDF metaverisi, içeriği, dosya içi filigranları artık olduğu gibi kalır. Kullanıcı belgeleri ve bulut verileri değiştirilmez. Suite v2.0.50 release halen ayrı merkezi sürüm olarak yönetilir.

## Önceki iş: Fason baskı için yerel anonim ZIP derleme
**Çalışma dalı:** feature/erp-local-order-anonymous-zip-20261120 · **PR:** https://github.com/alarslan12/alfa-erp/pull/23.

- editor_siparis.py: Havuz, Aktif ve Tamamlanan ayrıntılarının başlığından tüm siparişi; tek kitap kartından tek kitabı; aktif takip seçiminden seçilen kitapları tek tıkla ZIP'e derler. Uzun PDF dönüşümü QThread ile GUI dışında yapılır ve iptal/ilerleme gösterilir.
- siparis_derle.py: PDF kütüphanesini yalnız yerelde tarar; seçilen her SB/RNK türünü 300 DPI resim tabanlı yeni PDF'ye dönüştürür. Kaynak Info/XMP, gömülü ekler, form/JS/gizli metin/katmanlar, yer işaretleri ve dosya yolları ZIP'e kopyalanmaz. SB gri tonlama, RNK renkli. Baskı adetleri rastgele dosya adında ve BASKI_TALIMATI.txt içinde belirtilir. Sipariş N.zip Masaüstüne otomatik oluşturulur; önceki ZIP ezilmez.
- tests/test_order_compile_zip.py: varyant/çoklu adet, seçili kitap, özel ad, yanlış/eksik dosya, iptal, PDF kaynak metadata anonimleştirme doğrulamaları.
- Eksik/bozuk PDF varsa ZIP üretimi iptal edilir, geçici dosyalar silinir. PDF'ler sunucuya gönderilmez ve orijinaller değiştirilmez. Görünür sayfa filigranları/gizli işaretler piksel olduğu için silinemez; çıktı rasterdır, arama/vektör niteliği kaybolur ve dosya boyutu büyüyebilir.
- Suite sürüm/Setup, Firebase, diğer uygulamalar ve kullanıcı yerel geçmişi değişmez. Gerçek fason/yazıcı denemesi yapılmadı.

## Önceki iş: Analitik HTML raporu / doğrudan yazdır
**Dal:** `fix/erp-analytics-desktop-print-20261120`. **PR:** Açık PR'dan takip edilir.

- `ekran_analitik.py`: kaydetme diyaloğu kaldırıldı; rapor Windows Masaüstü konumuna benzersiz adla kaydedilir ve varsayılan tarayıcıda otomatik yazdırma diyaloğu tetiklenir.
- Yazıcıya izinsiz çıktı gönderilmez; kullanıcı tarayıcının yazdırma ekranında onaylar. Browser ayarlarına bağlı olarak otomatik yazdırma engellenebilir.
- Muhasebe/iade/kargo/Firebase/yerel veriler, diğer uygulamalar ve Suite sürüm sistemi değiştirilmedi. Donanım testi yapılmadı.

## Önceki iş: İki vardiya arasında üretim yükü dağıtımı
**Çalışma dalı:** `feature/erp-flexflow-shift-workload-allocation-20261120`.
**PR:** Bu işin PR'ı GitHub'dan doğrulanır; açık PR listesini kontrol et.

- `flexflow_emek.py`: biten siparişlere ait sayfa, SB/RNK, delme, spiral, kolileme iş yükü için teorik *standart dakika* hesabı; referans olarak tamamlanmış sayfa-bilgili siparişlerin medyan iş yükü. Günlüğü mevcut hazırlama/kolileme aşamaları olay gününe, yalnızca önceki gün aktife alınmış ve eksik zamanlı hazırlama aşamaları iki günlük vardiyaya **tahmini** dağıtılır; ideal paralel kapasite baskısı da dikkate alınır.
- `flexflow_operasyon.py`: gerçek tamamlanan siparişler değişmeden her gün için üretim eşdeğeri ve kayıtlı/tahmini katkılar; teori-mesai uyumsuzluğu açıklaması.
- `ekran_verimlilik.py`: gerçek tamamlanan sipariş ile tahmini üretim eşdeğerini ayrı renklerde gösteren ek grafik, günlük açıklama ve tablo sütunları.
- `flexflow_rapor.py`: CSV/HTML kayıtlı–tahmini iş ayrımı, devreden model dakika.
- `tests/test_flexflow_shift_workload.py`: önceki gün hazırlama kaydı, bir gün sonraki toplu kapanma, eksik sayfa, ideal kapasite aşımı, konservatif belirsizlik testleri.

**Sınırlar:** Bu bir vardiya **tahmini**; gerçek çalışan/makine telemetrisi değil. Kayıtlı aktivasyon veya olay yoksa dünkü çalışma uydurulmaz. Tamamlanan sipariş adedi ve tarihleri, Firebase, kullanıcı verileri değişmez. Print Surveillance'ı etkilemez.

**Bir sonraki adım:** PR otomatik kalite testleri ve birleştirme sonrası **merkezi release** sürecinde tek Suite v2.x sürüm yükseltmesi. Bu ERP PR'ı ortak sürüm dosyalarını değiştirmez.

Bu dosyayı yalnız ERP sohbeti kendi sonraki PR'larında günceller.

## ERP popup büyütme · 06.12.2026
- Dal: integration/erp-popup-maximize-20261206; üretim v2.5.4, taban 0a091a907abfb55666140c4fd99a3deebb25e37a. PR #66 CI başarılı ve üretime birleşti; bu PR'ın birleştirme çatışması iki değişiklik korunarak uzlaştırıldı.
- ERP sipariş takip/ayrıntı/düzenleme (ayrılmış sekmeler dahil), kitap havuzu, yerel derleme, sipariş oluşturma, envanter, duyuru/güncelleme, hata detayları ve sipariş notu/uyarı pencerelerine Windows büyütme/geri yükleme ve F11 tam ekran/geri dönüş. Tekrar açma ve sekmeye dönme büyütmeyi sıfırlamaz. Gömülü editörler, küçük sistem onayları, takvim ve sabit araç pencereleri değişmez.
- Modality/parent/close davranışı korunur; Qt testleri eklenir. Fiziksel Windows başlık çubuğu doğrulanmadı. Canlı Firebase, diğer uygulamalar, ortak sürüm ve yayın değişmez.

## Uzun çalışma süresi ve hata teşhisi · 06.12.2026
- RTDB SSE EOF okuma döngüsünün CPU'yu sürekli tüketmesi engellendi; kontrollü yeniden bağlantı ve geri çekilme. Canlı bildirimleri tek zamanlayıcıda birleştir, değişmeyen revision için tam sipariş çekme; çekim sırasında gelen yeni zorunlu uzlaştırmayı kaybetme.
- Tam sipariş görüntüsünün GUI işleme maliyetinde yinelenen katalog kopyası ve bekleyen olay taraması kaldırıldı; değişmeyen üretim geçmişi yeniden diske yazılmaz.
- 422 reddinde yalnız sabit neden sınıfı, native logda yalnız izinli hata kodu telemetriye eklenir. Rapor ekranında eski kodlarla uyumlu açıklamalar, kuyruk uyarısı ve COM teşhisi. Ham hata/stack, kimlik ve müşteri verileri yüklenmez.
- Regresyonlar: EOF ve reconnect, SSE zamanlayıcı birleştirme, kod sınıflandırma, rapor kuyruğu. Gerçek cihazda uzun süreli donmanın tek sebebi veya fiziksel COM hatasının giderildiği henüz doğrulanmadı. Firebase Rules/Hosting, yerel kayıtlar ve diğer uygulamalar korunur. Kullanıcı ortak yayını onayladı; merkezi release ayrı CI gerektirir.

## Personel sipariş düzenleme / kompakt takip · 14.12.2026
- Dal feature/erp-compact-order-tracking-20261214; üretim 8fc0ee24db84d42276886dc00600166205272136, v2.5.5. Açık PR #69 (çakışma arşivi) kapsam denetiminde başarısız; kaynakları değiştirilmedi. Bu PR ayrı, ortak ERP durum dosyasının birleşiminde iki kayıt korunmalı.
- Personel havuz/aktif siparişi kart menüsü veya detay başlığından düzenler. Mevcut not sadece Yönetici tarafından değiştirilebilir; iade, silme ve kargo gideri yetkileri aynen korunur. Mevcut veritabanı ve sürüm kontrolü kullanılır.
- Yeni not ilk açılışta zorunlu görünür, revizyon onayı kutucukla mevcut dayanıklı kuyruğa yazılır. Onaydan sonra katlanır/açılır. Diğer sipariş değişikliği onayları mevcut ayrıntılı popup'ta kalır. Eski revizyonsuz not varsayılan açık.
- Takip araç grupları 28 px, gruplar 32 px, sekme şeridi ve üst boşluklar daraltıldı; 13 px kalın yazı, ölçülen genişliğe göre satır kırılımı. Mevcut F11, PDF, hazırlama/kolileme işlemleri korunur.
- Canlı Firebase/Rules/Hosting, ortak sürüm ve diğer uygulamalar değişmez. CI ve fiziksel Windows ekran doğrulaması bekliyor.

## Personel çakışma arşivi · 10.12.2026
- Dal fix/erp-staff-conflict-archive-20261210; üretim 8fc0ee24db84d42276886dc00600166205272136, v2.5.5, açık PR yok. Her iki EXE ALFA_BUILD_WINDOWS.ps1 üzerinden main.py ile derleniyor; SSE/GUI/sınırlı rapor kuyruğu performans düzeltmeleri Personel için zaten ortak.
- Personel için son 100 incelenmemiş hata aktif listede, daha eski ve incelenen tam kayıtlar atomik, içerik adresli yerel JSON arşivine taşınır; arşivleme başarısızsa veri atılmaz. Gerçek outbox, siparişler, Firebase ve yetki politikası korunur. Arşiv saklama süresi sınırlandırılmadı; veri silinmez.
- Bulut rozeti tıklanabilir; mevcut Personel bilgisayarının hata listesi, arşiv klasörü, inceleme onayı. Tek bildirim zamanlayıcısı; toplam arşiv sayısı bekleyen işlem gibi gösterilmez. Muhasebe içeriği olmayan snapshot'ta gereksiz serileştirme kaldırıldı. Yönetici arşiv davranışı korunur.
- Testler eklendi; Windows CI ve gerçek uzun süreli cihaz testi ayrı. Sürüm ve yayın değişmedi.

## Birleşik yayın hazırlığı · 14.12.2026
- #69 kapsam sınıflandırması database.py/bulut_canli.py nedeniyle integration dalında yeniden çalıştırılır. #71 ilk CI: 220/222 başarılı; sabit satır yüksekliği ve font ölçümüne göre genişlik düzeltildi, eski 96 px sabiti kaldırıldı. Bu PR her iki değişikliği kayıpsız birleştirir; önceki PR'lar yeni CI başarılı olana kadar korunur.
- Canlı veri, diğer uygulama kaynakları, Firebase Rules ve sürüm sabitleri değişmedi. Gerçek Windows ekran/uzun süre testleri yapılmadı.

- Birleşik ilk CI: 223/225; arşiv testleri başarılı, Qt stil polish 15px yükseklik oluşturdu. Yerel sadece geometri kurallarıyla 26px içerik yüksekliği (kenarlık dahil 26–32px) sabitlendi; tema renkleri korunuyor. Testler gerçek yükseklik, font ve sınır içerme denetimini sürdürür.
