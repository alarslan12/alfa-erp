## [v2.6.5] — 2027-01-02

- Excel’de boş bırakılan sayfa sayısı eski katalogdan devralınmaz. Önceki hatalı değerleri düzeltmek için güncel Excel’i bir kez yeniden aktarın. Bu işlem ortak kataloğu da günceller.
- İkinci açılışta geçerli cihaz önbelleği kullanılır. Kapak kontrolü ve pencere boyutlandırma işlemleri düzenlendi.
- Aktif yerel siparişin ayrıntılarında kitap özelliklerini değiştirip kaydedebilirsiniz. Bitmiş sipariş ayrıntıları salt okunur.
- Dosya seçimlerinde Qt pencereleri kullanılır. Windows COM hata raporları ayrıntılandırıldı.

## [v2.6.4] — 2026-12-29

- Yerel siparişte arşiv kitapları ve dış PDF’ler birlikte eklenebilir. Dış PDF kapakları ilk sayfadan hazırlanır.
- Kitap özelliklerinden tek yönlü baskı, yarım hesap, spiralsiz üretim ve kitap notu seçilebilir. Tümü spiralsiz seçeneği tüm kitapların spiral bedelini kaldırır.
- Fasoncu tarifesinde sayfa ve spiral ücretleri doğrudan yazılabilir. Ayrı azaltma ve artırma düğmeleri ile manuel sayfa aralıkları kullanılabilir.
- ZIP durumu ayrı sütunda gösterilir. Kitaba özel talimatlar BASKI_TALIMATI.txt içinde ilgili PDF ile eşleştirilir.
- Numarası değişen yerel kitaplar benzersiz ad eşleşmesiyle bulunur. Belirsiz eşleşmede ZIP oluşturma durur.
- Seçili ERP düğmelerine fareyle üzerine gelme stili ve yerel kapak/ZIP durum kontrolleri eklendi.

- PR #98 üretime birleştirildi; #92 değişiklikleri #98 içinde yer alır. Çakışmalı Banner PR #78/#82 ve bağımsız PDF araçları #93 bu pakete dahil değildir. Firebase Rules, Hosting ve mevcut kullanıcı verileri değiştirilmez.

## [v2.6.3] — 2026-12-29

- Arşiv açılıp kapatıldığında son seçilen ilan, kaydırma konumu, arama filtresi ve yüklenen kart sayısı korunur.
- İlan kaydedildiğinde yeni önizleme revizyonu oluşturulur; arşivdeki değişen kart güncel görseli gösterir.
- Dosya parmak izli sınırlı kapak ve küçük JPEG önbellekleri, ETag doğrulaması ve değişen manifestlerin okunması gereksiz işlemleri azaltır.
- PNG kayıpsız sıkıştırma hızlandırıldı; PNG/JPEG dışa aktarmada çift kodlama kaldırıldı. Çıktı çözünürlüğü korunur.
- Yerel arşiv, kapaklar, taslaklar, Firebase RTDB ve diğer Suite uygulamalarının iş mantığı korunur.

- PR #96 Windows regresyon ve kapsam kontrollerini geçti. Açık #78/#82/#92/#93 bu yayına dahil edilmedi; gerçek kullanıcı bilgisayarında performans testi yapılmadı.

## [v2.6.2] — 2026-12-29

- Banner Studio önizlemesi aynı anda yalnız bir render çalıştırır; gereksiz tekrarlar ve arka plandaki sekme işlemleri azaltıldı.
- Tasarım arşivi 48 kartlık bölümlerle açılır; yeni kartlar kullanıcı istediğinde yüklenir, açılışta tüm arşiv taranmaz.
- Yerel kapak klasörü dosya adları değişmedikçe baştan indekslenmez; Excel güncellemesinde yeni/silinen kapaklar otomatik tespit edilir.
- Excel yenilenince üzerinde çalışılan afiş ve arşiv UUID bağı korunur. Doğrulanmış kitap eşleşmeleri güncellenir, belirsiz kitaplar ve özel kapaklar silinmez.
- Önbelleğe alınan kapak eşleşme raporu ve otomatik taslak kaydı tekrar işlem üretmez. Windows dosya sistemi zaman damgası gecikmelerine karşı dosya adı değişiklikleri kontrol edilir.
- Bulut depolama, Firebase Rules, Hosting ve diğer Suite uygulama kodları değiştirilmedi. Açık Banner PR #78 ve #82 bu sürüme dahil edilmedi.

## [v2.6.1] — 2026-12-25

- Excel kataloğu güncellenince yeni kitaplar, sayfa bilgisi eklenen kayıtlar ve eksik kapaklar kontrol edilir. PDF klasörüne eklenen dosyalar otomatik algılanır. Sağlam kapaklar ve elle eklenen görseller korunur.
- Personel ve Yönetici eşitleme sonrasında aynı ortak sipariş numarasını gösterir. Yerel derlemeler D numaralarıyla ayrı kalır.
- Sipariş sekmeleri pencere başlığına taşındı. Hazırla ve Kolile gruplarındaki Tümü kutuları görünen kitapları seçer. Ana pencerenin kapatma düğmesi tüm detay sekmelerini kapatır. ZIP işlemleri Yerel Derlemeler ekranında kalır.
- Yarım baskı sipariş oluştururken veya düzenlerken seçilir. Yalnızca seçili siparişlerde durum etiketi ve kitap başına baskı yüzü gösterilir.
- Fasoncu sekmesine sağ tıklayarak adı ve fiyatları değiştirebilir veya fasoncuyu silebilirsiniz. Spiral aralıkları ayrı ayrı ayarlanır. Aktif işler silme sonrasında Atanmadı grubuna geçer. Bitmiş işlerin tarifeleri korunur.
- Yerel derleme listesinde aynı kitabın SB ve RNK adetleri tek kapakta gösterilir. Kitaplar ayrıntı ekranında yan yana dizilir.
- Kırmızı renk körlüğü modunda hazırlama ve kolileme için sarı ve koyu mavi düğmeler, farklı çizgi desenleri ve yazılı durumlar kullanılır.

## [v2.6.0] — 2026-12-24

- Yerel derlemede kapaklı sipariş kartları, fasoncu ataması ve her fasoncuya ayrı sekme eklendi. Toplu ZIP dosyaları masaüstünde fasoncu adına göre ayrılır.
- SB ve renkli sayfa fiyatları, dört spiral ücreti ve ilk üç aralığın son sayfası fasoncuya özel kaydedilir. Yarım baskıda kitap başına baskı yüzü sayısı kullanılır. Bitmiş işler önceki tarifesini korur.
- Ana siparişte ve yerel derlemede kod veya adres ile pozitif ciro kontrol edilir. Telafi siparişleri sıfır ciroyla kaydedilebilir. Başarısız kayıtta sepet korunur.
- Sipariş takibinde Hazırla ve Kolile ayrı düğme gruplarına taşındı. Filtre değişince seçim temizlenir. Kolilenmiş bir seçimde hazırlamayı geri almadan önce onay istenir.
- Dar ekranlarda takip araçları satırlara ayrılır. Katalogda sütun sayısı ve sayfa geçişlerinde boşluklar düzeltildi.

## [v2.5.9] — 2026-12-18

- Geçmiş siparişlerde kitap kodu değişse bile Firebase’deki orijinal ad ve sayfa bilgisi korunarak güncel katalogla güvenli eşleştirme yapılır. Kartlar, arşiv, arama, kapaklar, raporlar ve PDF derleme doğrulanmış kitap kimliğini kullanır.
- Belirsiz veya eksik eşleşmeler açıkça işaretlenir; yanlış PDF açılmaz. Eski sipariş satırları, adetler, ilerleme, ciro, ödeme imzaları ve bulut işlem kuyruğu değiştirilmez.
- Personel çakışma uyarısı 14 saniye sonra normal bağlantı/kuyruk durumuna döner; hata arşivi ve bekleyen işlemler korunur.
- Renk körlüğü modunda protanopi/protanomali öncelikli kontrast, yazılı durumlar, şekil ve desenler, mavi/altın renk ayrımı ve klavye odağı iyileştirildi. Normal tema ve kitap kapakları korunur.
- ERP PR #79 ve #80 kapsam ve Windows regresyon kontrollerini geçti. Canlı siparişler, fiziksel kullanıcı cihazları ve klinik erişilebilirlik kabul testi yapılmadı.

## [v2.5.8] — 2026-12-16

- Banner Studio, Protetik ve Restoratif gibi kısaltılmış ders adlarını eski kapak başlıklarıyla güvenli biçimde eşleştirir.
- Yerel doğrulanmış kitap kimliği ve alternatif başlıklar kapak aramasına dahil edilir; yayınevi, seri ve cilt ayrımları korunur.
- Güncel kodu ve doğrulanmış başlığı aynı olan JPG/PNG adaylarında en yeni kapak seçilir; çakışan eski kapaklar incelemeye bırakılır. Arşivdeki özel kapaklar korunur.
- PR #76 otomatik kapsam ve Windows regresyon testlerini geçti; kullanıcının gerçek yerel kapak klasörü üzerinde doğrulama yapılmadı.

## [v2.5.7] — 2026-12-16

- Banner Studio arşiv kitaplarını değişen kodlar yerine doğrulanmış kitap kimliği veya benzersiz başlık üzerinden eşleştirir.
- Eşleşmeyen eski kitaplar silinmez; arşivde dondurulmuş kapaklar, kitap sırası, ayarlar ve özel etiketler korunur.
- Eski kodla yanlış kapak seçimi engellenir. Yalnız numaralı veya çakışan kapaklar manuel kontrol gerektirir.
- PR #74 kapsam ve Windows regresyon kontrollerini geçti. Kullanıcı bilgisayarındaki yerel arşiv taşıma işlemi ve fiziksel kullanım testi henüz doğrulanmadı.

## [v2.5.6] — 2026-12-14

- Personel havuz ve aktif siparişlerin kitap adetlerini, gönderi bilgilerini, ciro ve sipariş türünü düzenleyebilir. Mevcut not değişikliği, iade, silme ve kargo gideri Yönetici yetkisinde kalır.
- Sipariş takip araçları yaklaşık 28 piksel yüksekliğinde, 13 piksel kalın metinli; ekran genişliğine göre satırlara yerleşir. Sekmeler ve üst boşluklar inceltildi, kitaplara daha fazla alan açıldı.
- Yeni sipariş notu onaya kadar açık ve zorunlu; revizyon onayı mevcut eşitleme kuyruğuna yazılır. Onaylanan not açılıp kapatılabilir. Diğer güncellemeler ayrıntılı onay ekranında kalır.
- Personel son 100 incelenmemiş çakışmayı gösterir; daha eski ve incelenen tam kayıtlar yerel arşive taşınır. Bulut rozetiyle inceleme; gerçek bekleyen işlemler silinmez. Tek bildirim zamanlayıcısı ve daha az gereksiz veri işleme.
- Birleşik ERP PR #72, önceki #69 ve #71 değişikliklerini içerir. Kapsam denetimi ile 225 regresyon + 4 ek test başarılı. Fiziksel ekran ve iki cihazlı canlı eşitleme testi yapılmadı. Firebase Rules/Hosting, canlı veriler ve diğer uygulamaların iş mantığı değiştirilmedi.

## [v2.5.5] — 2026-12-07

- Uzun çalışma kararlılığı: Firebase SSE bağlantısı kapandığında boş okuma döngüsü durdurulur; kontrollü yeniden bağlantı ve geri çekilme uygulanır. Bildirimler birleştirilir, gereksiz tam sipariş çekimleri ve arşiv yazımları azaltılır.
- Hata teşhisi: 422 hazırlama/kolileme nedenleri ve bilinen Windows COM/native hata kodları güvenli sınıflarla gösterilir; rapor uyandırma kuyruğu sınırlıdır. Ham hata mesajı veya müşteri verisi yüklenmez.
- Sipariş detayları, ayrılmış sekmeler, kitap havuzu, yerel derlemeler ve diğer geniş ERP pencerelerinde büyütme, geri yükleme ve F11 tam ekran. Tekrar açılışta pencere durumu korunur.
- Yerel derleme PDF ve klasör seçimi Qt üzerinden yapılır; Windows native COM seçici kaynaklı riski azaltır. Çoklu seçim ve iptal korunur.
- ERP PR #66 ve #67 birleşti; 221 regresyon ve 4 ek test başarılı. Gerçek cihazda saatler süren donma ve Windows COM hatası yeniden üretilmedi. Firebase Rules/Hosting, canlı veriler ve diğer uygulamaların iş mantığı değiştirilmedi.

## [v2.5.4] — 2026-12-03

- Brüt ciro kesinti öncesi, net ciro iade ve kayıtlı kargo giderleri sonrası gösterilir. Net ciro kartında açılır kesinti dökümü; iade istatistiklerinde tekrarlı brüt ciro kaldırıldı.
- Önceden ödenmiş kargo tekrar açık fark oluşturmaz. Yalnız toplam tutarı bulunan eski ödeme kayıtları, gerçek net tahsilat girişi veya doğrulanmış geçmişle düzeltilebilir; tahmini kargo farkı gösterilmez.
- Fark kartları, ilgili siparişin tamamlanan/arşiv/iade listesindeki kesin kaydına yönlendirir.
- ERP PR #64: 213 regresyon testi ve 4 ek test başarılı. Canlı 20 Kasım tahsilatı ve iki cihazlı manuel doğrulama yapılmadı; Firebase Rules/Hosting ve kullanıcı verileri değişmedi.

## [v2.5.3] — 2026-12-03

- Günlük muhasebe tablosunda tarih başlığı ile bakiye sözlüğü ayrıldı; AttributeError giderildi. Takvim ay/yıl alanları ilk rapordan önce başlatılır.
- Eski ödeme tutarı, kayıtlı iade ve kargo değişiklikleri geriye alınarak yalnız özgün fingerprint (hash) kesin eşleşirse kurtarılır. Doğrulanamazsa gerçek önceki tutar manuel girilir; tahmin yapılmaz.
- Belirsiz ödeme tutarları sıfır yerine — veya kısmi toplam olarak gösterilir; HTML raporu aynı ayrımı korur.
- Hata kaydında gerçek satır sonları kullanılır. Tam analitik rapor, negatif iade farkı, bilinmeyen bakiye ve sipariş kartı bağlantısı regresyon testine dahil edildi.
- ERP PR #62 kapsam ve Windows regresyon testleri başarılı. Canlı Firebase muhasebe yazımı ve iki cihazlı manuel test yapılmadı. Firebase Rules/Hosting, kullanıcı arşivleri ve diğer uygulama iş mantığı değiştirilmedi.

## [v2.5.2] — 2026-12-03

- Ödenmiş günün son onaylanan net tutarı korunur; iade ve sonradan eklenen kargo gideri negatif fark, yeni satış pozitif fark olarak ödenmemiş bakiyeye yansır.
- Fark oluşan günler takvimde kesikli çerçeve ve işaretle ayrılır. İade, eksik kargo ve değişen sipariş kartlarından normal sipariş detayına geçilir; HTML raporu aynı muhasebe tutarlarını kullanır.
- Önceki tutar bilinmeyen eski ödeme kayıtları için gerçek tutar bir defa manuel girilir; tahmini tutar kullanılmaz. Eski imzası eşleşen günler ÖDENDİ ile tutar bazlı onaya geçirilir.
- Güncel mali görünüm ve önceki muhasebe kaydı doğrulanarak yeniden onay verilir; eşzamanlı kayıtlar için ETag kontrolü. Mevcut Yönetici cihazlarının tümü yeni sürüme geçirilmelidir.
- ERP PR #60: 208 regresyon testi ve 4 ek kontrol başarılı. Canlı Firebase muhasebe yazımı ve iki cihazlı manuel test yapılmadı. Firebase Rules/Hosting, kullanıcı arşivleri ve diğer uygulama iş mantığı değiştirilmedi.

## [v2.5.1] — 2026-12-03

- Hazır ve Koli sayaçları yanında dolu/boş nüsha hapçıkları, büyük adetlerde oransal ilerleme çubuğu.
- Kısmi ve tam ilerlemede kalın kesikli/düz durum çerçeveleri ve hover vurgusu; renk körü modunda sarı/camgöbeği.
- Aktif sipariş detayında hatırlanan Tümü / Siyah-Beyaz / Renkli tıklamalı filtreleri ve kompakt Hepsini seç düğmesi. Dar pencerede araçlar iki satıra sığar.
- Eski kolileme özetleriyle uyumluluk, pencereye bağlı gecikmeli yerleşim ve kaydırma zamanlayıcıları. Sipariş verileri ve iş kuralları korunur.
- ERP PR #58 kapsam ve Windows regresyon testleri başarılı. Fiziksel ekran ve yoğun spooling yükü manuel doğrulanmadı. Firebase Rules/Hosting ve diğer uygulama iş mantığı değişmedi.

## [v2.5.0] — 2026-12-03

- Sipariş detayında ve genel bakışta ⚫ SİYAH-BEYAZ / 🎨 RENKLİ belirteçleri ve daha okunabilir etiketler.
- Baskı türü filtreleri yerelde hatırlanır; hazırlanmayan ve kolilenmeyen filtreleriyle birlikte çalışır. Toplu ilerleme işlemleri seçili görünür baskı türleriyle sınırlıdır.
- Tamamlanan siparişlerde kayıt tarihi veya tamamlanma tarihi seçilebilir.
- Sınırlı QImage kapak önbelleği, değişmeyen kartların yeniden kullanımı, gereksiz arayüz yenilemelerinin azaltılması ve bulut güncellemelerinin birleştirilmesi. Qt kaynaklarının kapanış yaşam döngüsü düzeltildi.
- ERP PR #56 kapsam ve Windows regresyon testleri başarılı. Gerçek spooling yükünde stres testi yapılmadı. Firebase Rules/Hosting, kalıcı sipariş kayıtları ve diğer uygulamaların iş mantığı değiştirilmedi.

## [v2.4.1] — 2026-11-30

- Normal sipariş ve Yerel Derlemeler düzenleyicilerinde katalog tarzı yan yana kapak kartları, sabit boyutlu SB/RNK adet sayaçları, artı/eksi ve çift tıklamayla adet girişi. Rakamlar yazı tipi ve tema metin yerleşiminden bağımsız çizilir.
- Katalogda renkli baskısı olmayan kitaplarda RNK seçeneği gizlenir; mevcut eski renkli satırlar korunur.
- Yarım baskı seçeneği sonradan değiştirildiğinde yeniden ZIP derleme: tamamlanmış arşiv doğrulanır, boş hedef dosya oluşturulmadan kaydedilir, küçük PDF'lerde zorunlu ZIP64 kaldırılır. Önceki ZIP ve PDF içerikleri korunur; yeni ZIP adı gösterilir.
- ERP PR #53 kapsam ve Windows regresyon testleri başarılı. Gerçek kullanıcı bilgisayarında ekran görünümü, bozuk ZIP örneği ve derleme performansı doğrulanmadı. Firebase Rules/Hosting, yerel kayıt şeması ve diğer Suite uygulamalarının iş mantığı değişmedi.

## [v2.4.0] — 2026-11-30

- Personel ve Yönetici sipariş düzenleyicisinde kompakt kitap kartları, okunabilir adet kontrolleri ve anlık kitap arama önerileri; desteklenmeyen RNK seçeneği gizlenir, mevcut renkli sipariş satırları korunur.
- Personel için yeni bekleyen sipariş revizyonlarında ayrı sesli uyarı: Windows Türkçe TTS veya iki tonlu yedek uyarı. Mevcut yeni sipariş Ozan kayıtları korunur.
- Yönetici Yerel Derlemeler bölümünde dışarıdan PDF siparişi yükleme; sipariş kodu, ciro, not, SB/RNK, adet ve gerçek PDF sayfa sayısı. Dosyalar yerel arşive kopyalanır.
- Yerel sipariş oluşturma ve düzenlemede 'Sayfa sayısını yarım hesapla' kutusu: her kitap nüshasında (sayfa + 1) // 2 baskı yüzü üzerinden baskı ve spiral maliyeti, brüt kâr ve marj hesaplanır.
- Orijinal sayfa sayısı ve PDF baytları korunur. Eski siparişlerde yarım baskı varsayılan olarak kapalıdır; yeni ZIP baskı talimatında 2 sayfa/1 yüz bilgisi yer alır.
- ERP PR #51 kapsam ve Windows regresyon testleri başarılı. Gerçek kullanıcı bilgisayarında manuel ekran, ses ve büyük PDF testi yapılmadı. Firebase Rules/Hosting ve diğer Suite uygulamalarının iş mantığı değiştirilmedi.

## [v2.3.0] — 2026-11-28

- Yönetici Yerel Derlemeler tablosunda toplam kitap, SB/RNK sayfa, toplam sayfa, ciro, fason maliyeti ve brüt kâr.
- Otomatik tarife: SB 0,45 TL/sayfa, RNK 0,55 TL/sayfa; her fiziksel kitap için 1–300 sayfa 30 TL, 301–400 sayfa 35 TL, 401–499 sayfa 40 TL, 500+ sayfa 45 TL spiral.
- Açık ve bitmiş gruplarda ayrı maliyet, brüt kâr ve ciro ağırlıklı kâr marjı; düzenleme ekranında anlık önizleme ve maliyet kırılımı.
- Sayfa bilgisi eksikse maliyet ve kâr, ciro sıfırsa marj hesaplanmaz. Kargo, vergi ve diğer giderler hariçtir. Mevcut ve yeni yerel siparişlerde aynı tarife kullanılır.
- ERP PR #49 kapsam ve Windows regresyon testleri başarılı. SQLite kayıtları, ZIP içeriği, Firebase, Personel ve diğer uygulama iş mantığı korunur. Gerçek kullanıcı ekranında manuel test yapılmadı.

## [v2.2.1] — 2026-11-28

- Yönetici Siparişler üst barında tek Yerel Derlemeler sekmesi; açık ve bitmiş gruplar içeride, ayrı toplamları korunur.
- Sipariş ayrıntıları kapaklı yatay kitap şeritleri, SB/RNK adet ve sayfa bilgileriyle gösterilir; tema kontrastı düzeltilir.
- Referans, ciro, not ve kitaplar düzenlenebilir; kitap ekleme/çıkarma ve adet kontrolü. Onaylı silme kayıtları listeden kaldırır, SQLite geçmişini korur.
- D001, D002 numaraları ve D001.zip dosya adları; mevcut kimlikler ve eski ZIP dosyaları korunur. Baskı içeriği değişirse eski ZIP göstergesi temizlenir.
- ERP PR #47 kapsam ve Windows regresyon testleri başarılı; canlı Firebase, Personel iş akışı ve diğer uygulamaların iş mantığı değiştirilmedi. Gerçek kullanıcı bilgisayarında manuel ekran testi yapılmadı.

## [v2.2.0] — 2026-11-28

- Yönetici kataloğundan normal sipariş yerine bağımsız yerel Derleme Havuzu'na kayıt.
- Derleme Havuzu ve Bitmiş Derleme Siparişleri gruplarında ayrı toplam ciro, sayfa, kitap ve sipariş sayısı.
- Fason baskı tamamlanınca operatör onayı; yanlış onayda havuza geri alma. Hazırlandı/Kolilendi aşamaları yok.
- Tekli/çoklu ZIP, bağımsız D-00001 numaralandırması ve son ZIP zamanı. ZIP üretimi bitiş onayı sayılmaz.
- Yerel SQLite; Firebase, Personel, genel ciro ve analitik dışında. Normal siparişler ve diğer uygulama iş mantığı korunur.
- ERP PR #45 kapsam ve Windows regresyon testleri başarılı. Gerçek kullanıcı bilgisayarında manuel test yapılmadı.

## [v2.1.3] — 2026-11-28

- Sipariş düzenleme adet kutularının sayı görünürlüğü ve +/- hizalaması düzeltildi.
- Kitap adıyla aramada 6 karakterden sonra 150 ms gecikmeli filtrelenen öneriler; tam kitap koduyla doğrudan ekleme korunur.
- Kitap kartları pencere genişliğine uyarlanan soldan sağa kompakt grid kullanır.
- Personel ve Yönetici ortak 48×48 vektör ikonlu HUD ve 110×48 bulut durumu göstergesi.
- ERP PR #43 kapsam ve Windows regresyon testleri başarılı. Canlı Firebase Rules, Hosting, kullanıcı verileri ve diğer uygulamaların iş mantığı değişmedi.

## [v2.1.2] — 2026-11-27

- Personel ve Yönetici üst araç çubuğunda mükerrer duyuru/güncelleme düğmesi kaldırıldı; tek Duyurular ve Güncelleme Merkezi kaldı.
- Üst kontroller 48×38, bulut göstergesi 110×38; ortak kapsül içindeki boşluklar ve hizalama düzenlendi.
- Bildirimler & Cihazlar sekmesinde Qt ampersand gösterimi düzeltildi.
- PR #41 kapsam ve Windows regresyon testleri başarılı. Canlı Firebase Rules, Hosting, siparişler ve diğer Suite uygulamalarının iş mantığı korunur.

## [v2.1.1] — 2026-11-26

- PDF kitaplık, Excel katalog ve görünüm kartlarının hizası; çalışma ayarlarında eş yükseklikte pillbox gezinme.
- Bildirimler & Cihazlar ortak bölümü: solda dört Ozan kaydının önizlemeleri, sağda Yönetici cihaz yönetimi veya Personel kendi cihazı.
- Personel sipariş anonslarında yalnız dört özgün yerel Ozan kaydı rastgele oynatılır. Eski sesler ve TTS/uyarı tonu kaldırıldı; dört ayrı ve rastgele dinleme düğmesi.
- Güncelleme denetimi, cihaz yetkisi, ayarlar ve diğer üst araçlar eş boyutlu ikonlar; bağlantı durumu renkli ve dar ekranlarda uyarlanabilir.
- Yönetici cihaz panelinin Windows QSplitter yerleşimi düzeltildi; PR #39 Windows regresyon ve kapsam kontrolleri başarılı.
- Canlı Firebase Rules, Hosting ve kullanıcı verileri değiştirilmedi; diğer Suite uygulamalarının iş mantığı korundu.

## [v2.1.0] — 2026-11-26 (sürüm adayı)

- Yönetici Hata Merkezi: filtreler, toplu inceleme/silme, HTTP hata kodları, işlem aşaması ve açıklamalı ayrıntılar.
- Bağlı Bilgisayarlar: UID, arama, özel cihaz adı, koşullu pasif cihaz temizleme. Canlı Rules dağıtımı ayrı ve owner onayına bağlı.
- İşlem günlüğü: tarih başlıkları, gerçek zaman damgaları, 120 saniyelik gruplama ve aktivite filtreleri.
- PDF/Excel/görünüm ortak Uygulama Ayarları sayfası; sistem sağlığı kaldırıldı.
- Sipariş derleme yalnız Yönetici. Geçmiş checkout not kurtarma kaldırıldı; yeni mobil not aktarımı ve baskı talimatı notları korunur.
- Bulut uyarıları 14 saniyede normale döner; sayaç yarışları geçici hata olarak sırada tutulur.
- ElevenLabs kaldırıldı; dört özgün Türkçe Canva Ozan M4A anonsu gömülü ve çevrimdışı oynatılır. Kaynak dosyaların SHA-256 değerleri doğrulandı; Windows Türkçe ses/uyarı tonu alternatif olarak korunur.
- Diğer Suite bileşenlerinin iş mantığı, canlı veri ve Hosting değiştirilmedi.

## [v2.0.53] — 2026-11-26

- **Issue #32:** PR #30 ve PR #31'de üretime alınmış fakat v2.0.52 Setup'ta bulunmayan mobil sipariş notu aktarımı ve ZIP baskı talimatındaki not alanı ortak Windows kurulumuna eklendi.
- UUIDv5 checkout siparişlerinde geçmiş not eksikse kaynakta saklı not ile koşullu ETag onarımı yapılır. Sadece id/workspace/request eşleşen, hiç not veya uyarı kaydı olmayan, silinmemiş siparişler güncellenir; mevcut not ve uyarı asla ezilmez (PR #34).
- Güncel mobil PR #33 kaynakları Suite üretim dalında; Hosting ve Firebase Rules yayını yapılmaz. Kaynak checkout'ta not yoksa onarılamaz.
- Mevcut siparişler, sipariş numarası/durumu, üretim/koli durumu, kitaplar, Firebase veritabanı ve kullanıcı arşivleri korunur.
- Tek kurulumda Personel, Yönetici, Banner Studio ve Print Surveillance sürümleri birlikte güncellendi.

## [v2.0.52] — 2026-11-22

- Fason sipariş ZIP PDF dosya adları, baskı adedi önde olacak şekilde düzenlendi: `2 ADET - DOSYA_XXXXXXXXXXXX.pdf`.
- `BASKI_TALIMATI.txt` yalnız sipariş kodu, toplam sayfa sayısı ve toplam kitap sayısını içerir.
- Sayfa hesabı siparişin tarihsel sayfa bilgisini, yoksa katalog verisini kullanır; SB/RNK nüshaları dahildir. Tek kitap ve seçili kitap ZIP'inde yalnız seçilenlerin toplamı hesaplanır.
- Yerel PDF dosyaları birebir korunur, yeniden sıkıştırma veya anonimleştirme yoktur; Firebase ve diğer Suite uygulamaları değiştirilmez.
- Kaynak ERP PR #27, tek Suite Setup ve mevcut güncelleme kanalı korunur.

## [v2.0.51] — 2026-11-21

- Siparişi Derle işlemi hızlandırıldı: 300 DPI rasterizasyon, PDF içeriği/metaveri temizleme ve yeniden oluşturma kaldırıldı.
- Kaynak PDF baytları, yeniden sıkıştırma yapılmadan (ZIP_STORED) Siyah/Renkli alt klasörlerine yazılıyor. Dosya isimleri rastgele, adet uyarıları ve BASKI_TALIMATI.txt korunuyor.
- Kaynak PDF'lerin metaverisi, görünür filigranları ve tüm PDF içeriği birebir taşınır; dosya adına dayalı maskeleme tam anonimlik değildir.
- Hatalı/eksik PDF varsa eksik ZIP bırakılmaz; kaynaklar ve mevcut Masaüstü ZIP arşivleri değiştirilmez.
- PR #25; Firebase, canlı siparişler, cihaz yetkileri, diğer uygulamalar ve tek Suite Setup korunur.

## [v2.0.50] — 2026-11-21

- ERP Personel/Yönetici Sipariş detaylarına **Siparişi Derle** eklendi. Tam sipariş, tek kitap veya seçili kitaplar bir ZIP olarak Windows Masaüstüne kaydedilir.
- Yerel PDF kaynakları yeniden rasterize edilerek 300 DPI yeni PDF'lere dönüştürülür; kaynak metadata, gizli metin, ekler ve PDF nesneleri aktarılmaz. SB gri tonlama, RNK renkli olarak ayrı klasörlerde hazırlanır.
- PDF'ler rastgele adlarla kaydedilir; birden fazla baskı adedi dosya adında ve `BASKI_TALIMATI.txt` içinde belirtilir. Eksik/bozuk PDF için tamamlanmamış ZIP yayınlanmaz; orijinal belgeler korunur.
- Normal Analitik HTML raporu Masaüstüne otomatik kaydedilir ve tarayıcı yazdırma penceresi tetiklenir.
- Belgedeki görsel filigranlar/anlatımsal kişisel bilgiler görüntüde kalabilir. PDF dönüştürme çevrimdışı yapılır; Firebase, yerel geçmiş, cihazlar ve diğer Suite uygulamaları değiştirilmez.
- Kaynak PR'lar: #22 ve #23. Tek ortak Windows Suite Setup ve sürüm kanalı korunur.

## [v2.0.49] — 2026-11-20

- Banner Studio: Excel/kapak dosyaları ve JSON yedeği Ayarlar → Uygulama Yönetimi'ne taşındı.
- Tek Dışa Aktar penceresinde PNG, JPG ve A4 PDF; Standart/HD/Ultra HD; Masaüstüne doğrudan kayıt veya dosya konumu seçimi sunuldu.
- Afiş dosyaları bütün arşivin doğal A–Z sırası ve kayıt adıyla, ör. `0001_TasarimAdi.png`, numaralandırılır; toplu PNG indirmeleri de aynı sırayı korur.
- Swap iptal, kare kırpma, proje aç ve ayrı JPG/PNG butonları kaldırıldı.
- Tasarım dilleri Vintage Koleksiyon / Minimal Premium; kapak dizilimleri Akıllı / Dengeli Sıralar seçeneklerine indirildi. Kapak ölçeği en çok %100.
- Varsayılan fiyat farkı rozeti ve kapak üstü katalog kodları kaldırıldı; kitaba özel etiketler sağ tıkla düzenlenir, fiyat etiketi tek satırda kalır.
- Uygulamanın sol üstüne ALFACOPYCENTER logosu yerleştirildi.
- Yerel tasarım/kapak arşivi, Firebase, ERP ve Print Surveillance veri ve işlevleri korunur.

## [v2.0.48] — 2026-11-20

- FlexFlow'da gerçek tamamlanma sayıları değiştirilmeden ayrıca iki vardiya arasında dağıtılan tahmini standart üretim yükü grafiği eklendi.
- SB/RNK baskı, delme, manuel spiral ve kolileme kapasitesinden teorik dakika yükü oluşturulur. Tamamlanmış siparişlerin medyan iş yükü referans alınarak standart sipariş eşdeğeri hesaplanır.
- Kaydedilmiş hazırlandı/kolilendi olayları gerçek gününe bağlanır. Kaydı olmayan hazırlama aşaması, yalnız bir önceki gün aktivasyonu kayıtlıysa iki vardiyanın mesai süreleri ve ideal paralel kapasite varsayımıyla tahmini bölünür.
- Ertesi gün toplu tamamlanma zirvelerinde kapasite uyumsuzluğu ve olası devreden iş günlük değerlendirmede işaretlenir; gerçek çalışma saati veya geçmiş işlem iddiasında bulunulmaz.
- Günlük tablolar, CSV ve HTML raporları üretim eşdeğerini, veri eksiğini ve dünden devreden model dakikalarını açıkça ayırır.
- Katalog/Siparişler, Firebase kuralları, muhasebe, Banner Studio, mobil katalog ve Print Surveillance verileri korunur.

## [v2.0.47] — 2026-11-20

- Banner Studio Tasarım Arşivi'nde “Düzenle” ile açılan tasarımın kimliği korunur; “Değişiklikleri Kaydet” mevcut kaydın üzerine yazar, kopya üretmez.
- Ayrı tasarım oluşturmak için “Farklı Kaydet” seçeneği eklendi. Yeni kayıtta isim çakışırsa eski tasarımın üzerine yazma onayı istenir.
- PNG/JPG indirmeleri düzenlenen tasarımın kaydını günceller; kare önizleme orijinal arşiv görselini değiştirmez.
- Arşiv tarihleri kayıtlı UTC verisi değiştirilmeden Europe/Istanbul saat diliminde, Türkçe gün/ay/yıl ve saat olarak gösterilir.
- Yerel arşiv, kapaklar, Excel katalogu, diğer Suite bileşenlerinin iş akışları ve Firebase verileri korunur.

## [v2.0.46] — 2026-11-19

- FlexFlow'un Son 7/14/30 gün QComboBox'ı kaldırıldı. Yerine Siparişler'deki `AlfaTemaliCombo` ile gerçek üretim hareketi (aktife alınma, tamamlanma, kayıtlı hazırlama/kolileme) bulunan gün listesi geldi.
- Aynı `TarihPopup` bileşeni üzerinden tek gün veya Shift+tık tarih aralığı seçilebiliyor. Gün seçimi saatlik/günlük metrikleri, grafik ve tabloları, CSV/HTML dışa aktarımı etkiliyor.
- FlexFlow en üstünde seçili tarihin gerçek tamamlanan sipariş/kitap/sayfa rakamları, kayıtlı ilerlemeler, geçmiş üretim günü ortalaması, güncel açık işler ve operasyon önceliği/riskinin yer aldığı değerlendirme paneli eklendi.
- Geçmiş tarih verileri ile **şu anki** aktif/havuz kuyruğu ayrı tanımlanır; eksik hareket ve sayfa kayıtları asla ölçülmüş sıfırmış gibi gösterilmez.
- Küresel görünümde grafikler yalnız hareketli günleri, günlük tablolar yalnız hareket kaydı bulunan günleri listeler. Veri okuma Firebase'de ek sorgu oluşturmaz.
- Katalog/Siparişler, Firebase güvenlik kuralları ve mevcut ödeme/iade/kargo hesaplamaları değiştirilmedi.

## [v2.0.45] — 2026-11-18

- FlexFlow baştan operasyonel yönetim paneline dönüştürüldü; makine hızı/delme/spiral katsayıları yalnız hesaplama çekirdeğinde kaldı.
- Bugün tamamlanan sipariş, gerçek zaman damgalı hazırlama/kolileme hareketleri (nüsha/sipariş), açık iş sayısı ve vardiya saatine göre tamamlanma temposu kartları.
- Son 7/14/30 gün çizgi grafikleri, seçilen günün saatlik aktife alınan/tamamlanan sayıları, hazırlanma/kolileme hareketleri ve günlük rapor tablosu.
- Önceki üretim günlerinin saatlik ortalamasına göre tempo değişimi; keyfî 0-1 verimlilik skoru yok.
- Buluttaki mevcut işlem günlüklerinden yalnız anonimleştirilmiş işlem/adet/tarih özetleri aynı senkronizasyonda alınır; ek Firebase okuma yok. Yerel, küçük bir 90 günlük olay özeti çevrimdışı kullanım için saklanır.
- Saatlik olay geçmişi olmayan günler 'Kayıt yok' olarak gösterilir, geçmişe dönük uydurma çalışma saatleri üretilmez.
- CSV ve HTML rapor dışa aktarımı eklendi; Katalog/Siparişler, Normal Analitik, iade/kargo muhasebesi ve Firebase Rules değişmedi.

## [v2.0.44] — 2026-11-18

- Kullanıcı tarafından onaylanan Analitik tasarımına göre grafikler ve kart yerleşimi düzenlendi.
- Grafikte QPainter'ın aktif dolgu fırçası nedeniyle oluşan üçgen alanlar giderildi: çizgiler yalnızca kontur ve hafif nokta işaretleriyle çizilir.
- Sol Y ekseni sayısal etiketleri geri getirildi; veri noktasının gerçek tarihi ve değeri sadece hover'da gösterilir.
- Bulut durumu araç ipucunun ana pencereye verilmesi kaldırıldı; artık yalnız bağlantı göstergesinde, grafiklerin hover ipucunu örtmez.
- Platforma göre gelir donut grafiği bir grafik kartı genişliğinde; yanında gerçek verilerle Net Ciro, Basılan Sayfa, Kitap Adedi, SB/RNK özet göstergeleri düzenlendi.
- Hayali büyüme yüzdesi eklenmedi. Katalog, Siparişler, FlexFlow ve Firebase/finans modeli değiştirilmedi.

## [v2.0.43] — 2026-11-18

- Normal Analitik'e satış platformlarının iade sonrası ciro yüzdesini gösteren interaktif halka (pasta) grafiği eklendi. Hover'da platform adı, tutar ve yüzde; yanında renkli açıklama listesi.
- Gelir payı hesabı sipariş adedini değil gerçek satış cirosunu kullanır; iade edilen satışları ve sıfır cirolu telafi siparişlerini dilimlere katmaz. Kargo, ayrı finans kartlarında düşülmeye devam eder.
- Çizgi grafiklerinin altı doldurulmaz; sol dikey eksendeki sabit sayısal etiketler ve tepeye yapıştırılmış sürekli değerler kaldırıldı.
- Grafikteki veri noktalarının sayısal değerleri sadece fareyle üzerine gelince gösterilir.
- Normal Analitik/FlexFlow yerleşimi, siparişler, kargo ve iade muhasebesi korunur.

## [v2.0.42] — 2026-11-18

- Analitik artık **Normal Analitik** ve tek, popup olmayan **FlexFlow** sayfası olarak iki sekme içerir. Kapasite grafikleri, zaman aşamaları, sayısal kartlar ve iş yükü tablosu eklenmiştir.
- Sayfa açılışı/yenilemeleri gecikmeli birleştirilir; grafikler her boyut değişiminde tekrar kurulmaz.
- Çizgi grafiklerinin sayısal sol ekseni, hover noktaları ve tepe işaretleri iyileştirildi.
- Ödenmeyen ciro, iade ve kaydedilmiş kargo giderleri düşüldükten sonraki tutarı gösterir; HTML raporu aynı yöntemi kullanır.
- İade sebebi dialogu açık/koyu temalarda okunabilir; kitap başına ciro eklenmiş, kitap/sayfa/SB/RNK istatistikleri birleştirilmiştir.
- İstenmeyen ödeme kapsama, aktif açık adres kargo göstergesi ve alt sipariş tablosu kaldırılmıştır.
- Katalog, Siparişler ve Firebase güvenlik kuralları korunmuştur.

## [v2.0.41] — 2026-11-18

- Yönetici → Analitik → Verimlilik (FlexFlow): gerçek cihaz hızları, delme, elle spiralleme ve kolileme süreleriyle sayısal üretim kapasitesi.
- Aktif üretim, havuz ve tamamlanan dönem için baskı sayfaları, standart manuel kişi-saatleri, darboğaz ve vardiya risk değerlendirmesi.
- Sayfa sayısı bilinmeyen kitaplarda eksik tahmin açıkça gösterilir. Bu rakamlar yazıcı telemetrisi veya ölçülmüş personel verimliliği değildir.
- Personel, Katalog, Siparişler, Firebase veri modeli ve güvenlik kuralları değiştirilmedi; Suite yükseltme yoluyla kurulur.

## [v2.0.40] — 2026-11-17

- Banner Studio: son tarayıcı sekmesi kapatıldığında güvenli server shutdown; yeniden yükleme ve birden fazla sekme destekli oturum sayacı.
- Windows tek-örnek mutex; ikinci çalıştırma mevcut stüdyoyu açar, yeni arka plan EXE'si bırakmaz.
- Çökmüş tarayıcı ve hiç açılamamış pencere için zaman aşımıyla kendini kapatma; localhost origin/host kontrolleri.
- Tasarım arşivi, siparişler, Firebase ve diğer Suite bileşenleri değişmedi.

## [v2.0.39] — 2026-11-17

- Banner Studio Tasarım Arşivi: anlık Türkçe uyumlu arama, filtreli seçim, sonuç sayacı, silme/yeniden adlandırmada konum koruma.
- Yönetici Tamamlananlar > İade Edildi: zorunlu iade sebebi, düzenleme, sipariş kartı altında açıklama; Firebase owner-only senkronizasyon.
- Personel/Yönetici: bulut yenileme sinyalleri birleştirildi, gizli sekmelerin sipariş kartları gereksiz yenilenmiyor.
- Yerel kayıt ve Firebase güvenlik kuralları, dört uygulamalı tek Setup, kargo/analitik ve önceki sürüm özellikleri korunur.

# ALFA ERP · Sürüm Geçmişi

## [v2.0.38] — Kargo takibi ve iade yönetimi

- Tamamlanan siparişlerde Yönetici iade işareti, ayrı iade listesi, kargo takibi ve iade sonrası muhasebe.

## [v2.0.37] — 2026-11-15

- Telafi siparişleri kartında 0 TL yerine TELAFİ SİPARİŞ etiketi; satış cirosu 0 TL olarak korunur.
- Normal siparişlerin ciro etiketi, Firebase ve muhasebe işleyişi değişmez.

## [v2.0.36] — 2026-11-15 (ön izleme)

- Tamamlanan siparişlerde 20 kayıtlık sayfalar, üç takvim günü ve arşiv ayrımı.
- Statik tamamlanma görünümü ve kapak tikleri.
- Açık adres kargo gideri düzenleme, analitik yansıması.
- Renk körlüğü paleti, adet düğmeleri ve kitap değişikliği ipucu.

## [v2.0.35] — Renk körlüğü modu (ön izleme)

- Personel ve Yönetici için temadan bağımsız yüksek görünürlük ayarı.
- Kolileme/tamamlanma cyan, uyarılar ve hazırlama sarı; güçlü kenar ve hover.
- Önceki işlevler ve Firebase kuralları korunur.

## [v2.0.34] — 2026-11-14 (ön izleme)

- Aktif siparişlerde kalan kitap, basılacak kitap/sayfa ve kolilemeye hazır kitap göstergeleri.
- Toplam adet, SB/RNK, koli ilerlemesi, sayfa ve ciro düzenli, uyarlanabilir kartlarda.
- Üretim toplamları tüm aktif siparişleri kapsar; filtre sonucu ayrıca gösterilir.
- Önceki işlevler ve Firebase kuralları korunur.

## [v2.0.33] — 2026-11-14 (ön izleme)

- Not alanı tema uyumu; ilk not ile gerçek sipariş güncellemesi ayrımı.
- Kalıcı yerel okundu kuyruğu, revizyon doğrulaması ve ayrı tıklama akışları.
- Popup'a bağlı ağ işçisi kaldırıldı. Yeşil koli kartları ve Firebase kuralları korundu.

## [v2.0.32] — 2026-11-14 (ön izleme)

- Yalnız tüm kopyaları kolilenmiş kitaplara yarı şeffaf yeşil kart ve yeşil hover.
- Genel bakış ve açık detay kartları koli güncellemelerine göre yenilenir.
- v2.0.31 işlevleri ve Firebase kuralları korunur.

## [v2.0.31] — 2026-11-14 (ön izleme)

- Opsiyonel sipariş notları, Yönetici düzenleme alanı ve revizyon bazlı okundu bildirimi.
- Kart uyarısı; kitap değişiklikleri eski/yeni adetleriyle, kapak hover önizlemesiyle sunulur.
- Hazırlama/kolileme ve onay işlemleri okunmamış revizyonlarda uygulama düzeyinde kilitlenir.
- Firebase güvenlik kuralları değiştirilmedi. v2.0.30 kararlı kullanımda kalır.

## [v2.0.30] — 2026-11-14

- v2.0.28 tabanına dönüş; v2.0.29 kargo fişi iptal.
- Güncelleme indirme ve ilerleme olayları optimize edildi.
- Değişmeyen bildirim durumunun gereksiz yerel yazımı kaldırıldı.
- Firebase, katalog ve sipariş işlevleri korunur.

## [v2.0.29] — İptal

- Kargo fişi güncellemesi üretimde kullanılmamalıdır.

## [v2.0.28] — 2026-11-14

- Sipariş kapaklarında siyah toplam adet rozeti kaldırıldı; yalnızca SB/RNK etiketleri gösterilir.
- Personel ve Yönetici ortak kart bileşeni güncellendi.
- Katalog araması ve diğer işlevler korunur.


## [v2.0.27] — 2026-11-14

- Aktif sipariş ve havuz kapaklarında toplam adet ve SB/RNK etiketleri geri getirildi.
- Tek nüsha ve dar kapaklarda etiketler uyarlanır.
- Katalogda seri numarası ve kitap kodu ayrıştırılır; TUSDATA 24, 24 TUSDATA ve TUS 24 aramaları desteklenir.
- Personel ve Yönetici ortak kodu güncellendi.
- PDF, kapak önbelleği ve Firebase işleyişi korunur.


## [v2.0.26] — 2026-11-14

- TUSDATA Konu kitaplarının PDF adlarında kelime sırası ve Cilt 1/II farkları desteklendi.
- Seri, ders ve cilt numarası korunarak yanlış kapak eşleşmesi önlenir.
- Gerçekte eşleşmeyen PDF adları ayrıca raporlanır; katalogda PDF'si olmayan kitaplar işleme hatası sayılmaz.
- Sayfa sayısı olmayan kitaplar Katalog'da varsayılan gizlidir. İlk açılış ve Personel/Yönetici tercihleri düzeltilmiştir.
- Firebase kitap/siparişleri, çalışan kapak önbelleği ve manuel kapaklar korunur.


## [v2.0.25] — 2026-11-13

- DUSDATA 33 (katalog 117–130) ve DENTTEST (131–136) için benzersiz tam PDF adı eşleştirmesi.
- Kitap kodu yerine seri/cilt numarası yanlışlıkla eşleşmez; manuel ve mevcut kodlu kapaklar korunur.
- Sayfa bilgisi olmayan kitapları göster/gizle tercihi eklendi; varsayılan açık, sadece katalog görüntüsünü etkiler.
- Personel/Yönetici ortak kodu güncellendi; Firebase ve Excel verisi değişmez.


## [v2.0.24] — 2026-11-13

- v2.0.20–v2.0.23 kapak/Excel/PDF gerilemelerini geri alır; v2.0.19 çalışan koduna döner.
- Kapak JPEG'leri tekrar görünür (eski manifest filtrelemesi kaldırılmıştır).
- Firebase/Excel sayfa sayılarının daha önce değiştirilmesi otomatik geri alınmaz; veriler korunur.
- Kullanıcı verileri, siparişler, envanter ve cihaz yetkileri silinmez.
- Windows Suite sürüm numarası v2.0.24 olarak artırılır.


## [v2.0.24] — 2026-11-13

- Analitik'te en önemli dört rakam (Toplam Ciro, Kargo Sonrası
  Ciro, Ödenen Ciro, Ödenmeyen Ciro) belirgin ve açıklamalı tek finans
  panelinde toplandı; küçük ortalama/verimlilik KPI'ları ayrı gruba geçti.
- Ödenen/ödenmeyen tutarların müşteri bazlı banka tahsilatı değil,
  **Ödendi** işaretlenmiş tamamlanma günleriyle ilişkili olduğu açıklanıyor.
- Telafi siparişlerinde yeni kayıt ve düzenleme sırasında ciro zorunlu
  olarak sıfır; fiyat alanı gösterilmiyor. Eski yanlış telafi tutarları
  muhasebe raporu ve analitikte satış cirosu olarak sayılmıyor.
- Telafi ve açık adres kargoları tamamlanırken ayrı sorulmaya devam
  ediyor, genel kargo giderine bir kez eklenip cirodan düşülüyor.
- Kargo sonrası ciro **net kâr değildir**; formül ekranda açıklandı.
- Yatay PDF kapaklar artık +90° döndürülür; yeni otomatik kapak
  önbelleği mevcut manuel kapakları korur.
- Kitaplara Genel Bakış seçimlerinde yeni temalı açılır menü kullanılır;
  alttaki beyaz Qt listesi/şerit sorunu giderildi.
- Firebase, sipariş ve kullanıcı dosyaları, dört bileşenli Suite,
  Windows bildirim ajanı ve ortak Güncelleme Merkezi korunur.


## [v2.0.18] — 2026-11-13

- Sipariş grupları sayısal kitap koduna göre, veriyi değiştirmeden sıralanır.
- Sipariş takibi hazırlanmayanlar/kolilenmeyenler tek pillbox içinde ayrı filtrelenir.
- Sipariş sekme çubuğu yatay taşmayı kaydırır; sekmeler ayrı pencereye
  sürüklenebilir, geri sürüklenebilir veya 'Sekmeye geri al' ile kenetlenir.
- Katalog kartı başlık yüksekliği kısaldı, iki satırlı ad korundu;
  SB ve RNK sayaçları 27 piksele büyütüldü, ortadaki çizgi kaldırıldı.
- Dolap kodlarında son dört rakam ayrı blokta gösterilir.
- Sipariş bildirici Windows oturum açılışında zamanlanmış görev olarak
  başlar; Personel penceresi kapalıyken de görev çalışmaya devam eder.
- Doğal Windows sesleri ve isteğe bağlı şifreli ElevenLabs A/B uyarıları.
- Yatay PDF ilk sayfası 270 derece döndürülerek kapak olarak kaydedilir.
- Firebase, mevcut siparişler, ayrı yönetici yetkileri ve Suite bileşenleri korunur.


## [v2.0.17] — 2026-11-13

- Firebase kitap kodları Excel'deki benzersiz kodla eşleşir;
  eski 508/509/510 TIPDEMY kaymaları giderilebilecek şekilde düzeltildi.
- Buluta katalog yazmadan önce yedek, yazdıktan sonra aktif kitap
  ve mobil katalog readback doğrulaması yapılıyor.
- Sayfa sayıları yeni Personel/Yönetici siparişlerinde Firebase anlık
  görüntülerine ekleniyor. Eski 0 sayfalı görüntüler doğru katalog
  üzerinden toparlanıyor.
- Firebase katalog revizyonu sonrası mobil sipariş kataloğu önbelleği
  ve sipariş sayfa toplamları tazeleniyor.
- Cloud Shell kuru çalışma/fark kontrolü, operatör onaylı veri onarma.
- v2.0.16 Analitik PIN NativeCrash riskine karşı Qt iş parçacığı
  düzeltmesi ve dört bileşenli Suite korunuyor.
- Sipariş, cihaz yetkisi ve arşivler silinmiyor.


## [v2.0.16] — 2026-11-13

- Personel PIN doğrulama iş parçacığı tamamlandığında arayüze
  Qt GUI-thread slotları üzerinden dönülüyor; pencere ve thread kapanış
  sırasındaki yarış durumu önleniyor.
- Analitik ekranında yeniden boyutlandırma sırasında reentrant rapor
  inşasına karşı koruma eklendi.
- PIN doğrulaması başarılı Personel/Analitik açılışı ve grafik
  yeniden boyutlandırma Windows kalite kontrolüne dahil edildi.
- Firebase oturumları, siparişler, Suite kurulum şifresi ve diğer dört
  bileşenin dağıtım düzeni değişmedi.


## [v2.0.15] — 2026-11-13

- **Duyurular / Güncelleme Merkezi:** Personel ve Yönetici sürümlerinin
  önceki v1.x ve v2.x revizyon notları internet olmadan da okunabiliyor.
- **Personel Excel:** Ayarlar → Excel Katalog; onaylı Firebase staff/owner
  cihazından ortak kitap kataloğuna kullanıcı onaylı Excel güncellemesi.
- **Yönetici cihazları:** Aktif cihazlar önde, pasifler gizli; iptal edilen
  cihazların eski üyeliklerini kalıcı temizleme (owner onayı gerekir).
- **Yönetici Hata Merkezi:** Seçili hata raporunu silme ve yalnız incelenmiş
  raporları toplu temizleme; her iki işlem onaylıdır.
- **Firebase Security Rules:** Onaylı staff için kitap katalog güncellemesi,
  owner için iptal edilen cihaz ve hata onay kayıtlarını silme izni.
  GitHub değişikliği tek başına canlı Rules deploy etmez.
- Mevcut Suite Setup, owner kurulum parolası, sipariş kuyruğu,
  sipariş/katalog ekran görünümü, Banner/Print arşivleri korunur.


## [v1.1.1] — 2026-11-06

Güncelleme Merkezi güvenilirlik düzeltmesi · Tek Windows kurulum paketi.

- **Ana pencere kapanışı:** Güncelleme komutu modal pencerenin içinden
  çağrılsa da gerçek Yönetici/Personel ana penceresini bulur ve
  güncellemeden önce kapatır. Windows kurulum yardımcısı eski EXE açıkken
  üzerine yazmaya çalışmaz.
- **Bekleyen sipariş güvenliği:** Güncelleme Duyurular popup'ı içinden
  açıldığında bile ana uygulamanın gerçek bekleyen bulut işlemleri
  denetlenir; eşitleme sürüyorsa güncelleme engellenir.
- **Yeniden başlatma:** Kurulum başarıyla bitince doğru Personel/Yönetici
  EXE'si yalnızca bir kez açılır. Yönetici kurulum parolası geçerlidir.
- **Sorun raporu:** Kurulum yardımcısının bekleme, SHA-256, Windows
  yükleme ve yeniden başlatma aşamaları yerel durum dosyasına yazılır.
  Hata oluşursa sebep Güncelleme Merkezi'nin sonraki açılışında gösterilir.
  Tanı kayıtları Firebase'e yüklenmez.
- **Geçiş notu:** v1.0 ve v1.1'deki güncelleyici bu hatayı içerdiği
  için **v1.1.1 ilk kez GitHub'ın resmî Setup.exe dosyasından manuel
  kurulmalıdır**. Sonraki v1.x güncellemeleri uygulama içinden yapılabilir.
- Siparişler, envanter, maliyet geçmişi, Firebase Rules ve cihaz
  kimlikleri değiştirilmez. Otomatik işlev testleri çalıştırılmadı;
  Windows derleme, paketleme ve SHA-256 doğrulaması uygulanır.


## [v1.1.0] — 2026-11-05

İlk resmi güncelleme · Firebase Realtime Database · Windows 11 · tek Setup.exe.

### Envanter ve muhasebe
- **Yönetici satış iptali:** Satış analitiğinde ilgili satış seçilip gerekçe girilir.
  Firebase'de tek ETag kontrollü ürün güncellemesi orijinal satın alma
  partisinin stokunu geri yükler. Satış kaydı silinmez; `cancelled_at`,
  `cancelled_by` ve `cancel_reason` ile korunur. Tekrar iptal stokları
  iki defa artırmaz.
- **Katalog arşivleme:** Ürünler etkin katalogdan kaldırılıp daha sonra
  geri getirilebilir. Satış geçmişi, stok ve alış partileri silinmez.
- Satış ekranı bölünmüş pillbox/özet formu; açık/koyu/kontrast renkleri.
- İptal edilen satışlar net satış adet, ciro, brüt kâr ve grafiklerden
  çıkarılır; geçmiş tablosunda iptal kaydı görünür.
- Eski bağımsız `inventory/sales` göç kayıtları, partiyle güvenli bağ
  doğrulanamadığı için otomatik iptale açılmaz; manuel inceleme gerekir.

### Sipariş ve eşitleme
- Sipariş silindikten sonra henüz ulaşmamış eski Firebase yanıtının
  siparişi havuza anlık geri eklemesini önleyen yerel tombstone koruması.
- ETag yarışında tüm denemelerin tükenmesi artık **geçici** sayılır:
  başarılı olmayan işlem kanıtı / durable outbox korunur, kalıcı
  karantinaya yanlışlıkla atılmaz.
- Başka cihaz tarafından zaten hedef duruma alınmış siparişler
  tekrar çakışma yaratmadan onaylanır.
- Gerçek iş kuralı çakışmalarında (örneğin yetersiz stok, uygunsuz
  durum geçişi) başarısız işlem otomatik uygulanmaz; kullanıcı incelemesi
  için geçmiş hata arşivinde tutulur. Kayıtlar silinmez.

### Arayüz ve duyurular
- Üst sol panelde **ALFA ERP Yönetici / Personel v1.1.0** ayrımı.
- Personel Ayarlar düğmesi kaldırıldı; üst panelde açık/koyu tema anahtarı.
- Personelde bulut bağlantısı yanında **Hata Bildir**: yalnız seçilen
  teknik kategoriyi gönderir. Serbest metin ve kişisel müşteri verisi
  toplanmaz; internet yoksa rapor yerel sırada saklanır.
- **Duyurular** paneli ve sürüm notları; ilk kurulumda tek seferlik
  neler değişti penceresi.
- En fazla 24 saatte bir GitHub kararlı sürüm sorgusu ve yeni sürüm
  bulunduğunda popup; indirme ve kurulum yine kullanıcının onayıyla.
- Siparişlere Genel Bakış, Firebase Cihaz Yetkisi ve Yeni Sipariş
  popuplarında tam açık tema / yüksek kontrast desteği.

### Dağıtım ve veri güvenliği
- Tek `ALFA_ERP_Setup_V1_1_0.exe`: kurulum sırasında yalnızca seçilen
  Personel ya da Yönetici sürümü kurulur. Yönetici kurulum parolası
  ve Firebase owner rol doğrulaması sürer.
- `SHA256SUMS.txt` ile kurulum paketi doğrulanır. Güncelleme Merkezi
  kurulumdan önce buluta gitmemiş sipariş varsa yükseltmeyi engeller.
- Firebase veri şeması veya kuralları değiştirilmedi; ek ücretli
  Google Cloud servisi gerekmiyor.
- Önceki v1.0.0 kararlı Release ve tüm sipariş/stok geçmişi korunur.
- Otomatik davranış testleri kullanıcının hız tercihi nedeniyle
  **çalıştırılmaz**; yayın iş akışında sözdizimi, bağımlılık, paketleme,
  EXE ve SHA-256 kontrolleri yapılır.

## [v1.0.0] — 2026-11-05

İlk birleşik Windows kurulum paketi. Personel/Yönetici seçim ekranı,
Yönetici kurulum parolası, Firebase RTDB ortak sipariş havuzu,
Hata Merkezi, güncelleme mekanizması ve SHA-256 doğrulanan GitHub
Release dağıtımı.

[Download/Release v1.0.0](https://github.com/alarslan12/alfa-erp/releases/tag/v1.0.0)
