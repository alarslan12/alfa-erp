# ALFACOPYCENTER Suite v2.6.5

**Tek Windows kurulumu**, dört seçilebilir bileşen:

| Bileşen | Kaynak/çalıştırılabilir | Kurulum |
|---|---|---|
| ALFA ERP Personel | Staff/AlfaERP.exe | Seçilebilir, varsayılan |
| ALFA ERP Yönetici | Owner/AlfaERPYonetici.exe | Seçilebilir; Firebase'de yetkili owner rolü zorunlu |
| ALFA Banner Studio Pro | BannerStudio/AlfaBannerStudio.exe | Seçilebilir, varsayılan |
| ALFA Print Center | PrintSurveillance/AlfaPrintSurveillance.exe | Seçilebilir, varsayılan |
| Arka plan yardımcıları | Bildirim, PrintAgent, PrintSupervisor | Seçilen bileşene bağlı |

Kurulum: `ALFACOPYCENTER_Suite_Setup_V2_6_5.exe`. Aynı Inno Setup AppId
(`ALFACOPYCENTER.Suite`) ve kurulum yolu korundu:
`%LOCALAPPDATA%\Programs\ALFACOPYCENTER`.

## v2.6.5 — ERP kararlılığı ve katalog güncellemesi

- Excel’de boş bırakılan sayfa sayısı eski katalogdan devralınmaz. Önceki hatalı değerleri düzeltmek için güncel Excel’i bir kez yeniden aktarın. Bu işlem ortak kataloğu da günceller.
- İkinci açılışta geçerli cihaz önbelleği kullanılır. Kapak kontrolü ve pencere boyutlandırma işlemleri düzenlendi.
- Aktif yerel siparişin ayrıntılarında kitap özelliklerini değiştirip kaydedebilirsiniz. Bitmiş sipariş ayrıntıları salt okunur.
- Dosya seçimlerinde Qt pencereleri kullanılır. Windows COM hata raporları ayrıntılandırıldı.

## v2.6.4 — Yerel siparişler ve fasoncu tarifeleri

- Yerel siparişte arşiv kitapları ve dış PDF’ler birlikte eklenebilir. Dış PDF kapakları ilk sayfadan hazırlanır.
- Kitap özelliklerinden tek yönlü baskı, yarım hesap, spiralsiz üretim ve kitap notu seçilebilir. Tümü spiralsiz seçeneği tüm kitapların spiral bedelini kaldırır.
- Fasoncu tarifesinde sayfa ve spiral ücretleri doğrudan yazılabilir. Ayrı azaltma ve artırma düğmeleri ile manuel sayfa aralıkları kullanılabilir.
- ZIP durumu ayrı sütunda gösterilir. Kitaba özel talimatlar BASKI_TALIMATI.txt içinde ilgili PDF ile eşleştirilir.
- Numarası değişen yerel kitaplar benzersiz ad eşleşmesiyle bulunur. Belirsiz eşleşmede ZIP oluşturma durur.
- Seçili ERP düğmelerine fareyle üzerine gelme stili ve yerel kapak/ZIP durum kontrolleri eklendi.

PR #98 üretime birleştirildi; #92 değişiklikleri #98 içinde yer alır. Çakışmalı Banner PR #78/#82 ve bağımsız PDF araçları #93 bu pakete dahil değildir. Firebase Rules, Hosting ve mevcut kullanıcı verileri değiştirilmez.

## v2.6.3 — Banner Studio arşiv konumu, güncel önizleme ve render performansı

- Arşiv açılıp kapatıldığında son seçilen ilan, kaydırma konumu, arama filtresi ve yüklenen kart sayısı korunur.
- İlan kaydedildiğinde yeni önizleme revizyonu oluşturulur; arşivdeki değişen kart güncel görseli gösterir.
- Dosya parmak izli sınırlı kapak ve küçük JPEG önbellekleri, ETag doğrulaması ve değişen manifestlerin okunması gereksiz işlemleri azaltır.
- PNG kayıpsız sıkıştırma hızlandırıldı; PNG/JPEG dışa aktarmada çift kodlama kaldırıldı. Çıktı çözünürlüğü korunur.
- Yerel arşiv, kapaklar, taslaklar, Firebase RTDB ve diğer Suite uygulamalarının iş mantığı korunur.

## v2.6.2 — Banner Studio hızlandırma ve yerel kapak yenileme

- Banner Studio önizlemesi aynı anda yalnız bir render çalıştırır; gereksiz tekrarlar ve arka plandaki sekme işlemleri azaltıldı.
- Tasarım arşivi 48 kartlık bölümlerle açılır; yeni kartlar kullanıcı istediğinde yüklenir, açılışta tüm arşiv taranmaz.
- Yerel kapak klasörü dosya adları değişmedikçe baştan indekslenmez; Excel güncellemesinde yeni/silinen kapaklar otomatik tespit edilir.
- Excel yenilenince üzerinde çalışılan afiş ve arşiv UUID bağı korunur. Doğrulanmış kitap eşleşmeleri güncellenir, belirsiz kitaplar ve özel kapaklar silinmez.
- Önbelleğe alınan kapak eşleşme raporu ve otomatik taslak kaydı tekrar işlem üretmez. Windows dosya sistemi zaman damgası gecikmelerine karşı dosya adı değişiklikleri kontrol edilir.
- Bulut depolama, Firebase Rules, Hosting ve diğer Suite uygulama kodları değiştirilmedi. Açık Banner PR #78 ve #82 bu sürüme dahil edilmedi.

## v2.6.1 — Otomatik kapak kontrolü, sipariş takibi ve fasoncu yönetimi

- Excel kataloğu güncellenince yeni kitaplar, sayfa bilgisi eklenen kayıtlar ve eksik kapaklar kontrol edilir. PDF klasörüne eklenen dosyalar otomatik algılanır. Sağlam kapaklar ve elle eklenen görseller korunur.
- Personel ve Yönetici eşitleme sonrasında aynı ortak sipariş numarasını gösterir. Yerel derlemeler D numaralarıyla ayrı kalır.
- Sipariş sekmeleri pencere başlığına taşındı. Hazırla ve Kolile gruplarındaki Tümü kutuları görünen kitapları seçer. Ana pencerenin kapatma düğmesi tüm detay sekmelerini kapatır. ZIP işlemleri Yerel Derlemeler ekranında kalır.
- Yarım baskı sipariş oluştururken veya düzenlerken seçilir. Yalnızca seçili siparişlerde durum etiketi ve kitap başına baskı yüzü gösterilir.
- Fasoncu sekmesine sağ tıklayarak adı ve fiyatları değiştirebilir veya fasoncuyu silebilirsiniz. Spiral aralıkları ayrı ayrı ayarlanır. Aktif işler silme sonrasında Atanmadı grubuna geçer. Bitmiş işlerin tarifeleri korunur.
- Yerel derleme listesinde aynı kitabın SB ve RNK adetleri tek kapakta gösterilir. Kitaplar ayrıntı ekranında yan yana dizilir.
- Kırmızı renk körlüğü modunda hazırlama ve kolileme için sarı ve koyu mavi düğmeler, farklı çizgi desenleri ve yazılı durumlar kullanılır.

## v2.6.0 — Fasoncu tarifeleri ve sipariş takibi

- Yerel derlemede kapaklı sipariş kartları, fasoncu ataması ve her fasoncuya ayrı sekme eklendi. Toplu ZIP dosyaları masaüstünde fasoncu adına göre ayrılır.
- SB ve renkli sayfa fiyatları, dört spiral ücreti ve ilk üç aralığın son sayfası fasoncuya özel kaydedilir. Yarım baskıda kitap başına baskı yüzü sayısı kullanılır. Bitmiş işler önceki tarifesini korur.
- Ana siparişte ve yerel derlemede kod veya adres ile pozitif ciro kontrol edilir. Telafi siparişleri sıfır ciroyla kaydedilebilir. Başarısız kayıtta sepet korunur.
- Sipariş takibinde Hazırla ve Kolile ayrı düğme gruplarına taşındı. Filtre değişince seçim temizlenir. Kolilenmiş bir seçimde hazırlamayı geri almadan önce onay istenir.
- Dar ekranlarda takip araçları satırlara ayrılır. Katalogda sütun sayısı ve sayfa geçişlerinde boşluklar düzeltildi.

## v2.5.9 — Geçmiş sipariş kitap eşleştirmesi ve erişilebilirlik

- Geçmiş siparişlerde kitap kodu değişse bile Firebase’deki orijinal ad ve sayfa bilgisi korunarak güncel katalogla güvenli eşleştirme yapılır. Kartlar, arşiv, arama, kapaklar, raporlar ve PDF derleme doğrulanmış kitap kimliğini kullanır.
- Belirsiz veya eksik eşleşmeler açıkça işaretlenir; yanlış PDF açılmaz. Eski sipariş satırları, adetler, ilerleme, ciro, ödeme imzaları ve bulut işlem kuyruğu değiştirilmez.
- Personel çakışma uyarısı 14 saniye sonra normal bağlantı/kuyruk durumuna döner; hata arşivi ve bekleyen işlemler korunur.
- Renk körlüğü modunda protanopi/protanomali öncelikli kontrast, yazılı durumlar, şekil ve desenler, mavi/altın renk ayrımı ve klavye odağı iyileştirildi. Normal tema ve kitap kapakları korunur.
- ERP PR #79 ve #80 kapsam ve Windows regresyon kontrollerini geçti. Canlı siparişler, fiziksel kullanıcı cihazları ve klinik erişilebilirlik kabul testi yapılmadı.

## v2.5.8 — Banner Studio alternatif kapak adları

- Banner Studio, Protetik ve Restoratif gibi kısaltılmış ders adlarını eski kapak başlıklarıyla güvenli biçimde eşleştirir.
- Yerel doğrulanmış kitap kimliği ve alternatif başlıklar kapak aramasına dahil edilir; yayınevi, seri ve cilt ayrımları korunur.
- Güncel kodu ve doğrulanmış başlığı aynı olan JPG/PNG adaylarında en yeni kapak seçilir; çakışan eski kapaklar incelemeye bırakılır. Arşivdeki özel kapaklar korunur.
- PR #76 otomatik kapsam ve Windows regresyon testlerini geçti; kullanıcının gerçek yerel kapak klasörü üzerinde doğrulama yapılmadı.

## v2.5.7 — Banner Studio katalog ve arşiv eşleşmesi

- Banner Studio arşiv kitaplarını değişen kodlar yerine doğrulanmış kitap kimliği veya benzersiz başlık üzerinden eşleştirir.
- Eşleşmeyen eski kitaplar silinmez; arşivde dondurulmuş kapaklar, kitap sırası, ayarlar ve özel etiketler korunur.
- Eski kodla yanlış kapak seçimi engellenir. Yalnız numaralı veya çakışan kapaklar manuel kontrol gerektirir.
- PR #74 kapsam ve Windows regresyon kontrollerini geçti. Kullanıcı bilgisayarındaki yerel arşiv taşıma işlemi ve fiziksel kullanım testi henüz doğrulanmadı.

## v2.5.6 — Personel sipariş düzenleme, kompakt takip ve çakışma arşivi

- Personel havuz ve aktif siparişlerin kitap adetlerini, gönderi bilgilerini, ciro ve sipariş türünü düzenleyebilir. Mevcut not değişikliği, iade, silme ve kargo gideri Yönetici yetkisinde kalır.
- Sipariş takip araçları yaklaşık 28 piksel yüksekliğinde, 13 piksel kalın metinli; ekran genişliğine göre satırlara yerleşir. Sekmeler ve üst boşluklar inceltildi, kitaplara daha fazla alan açıldı.
- Yeni sipariş notu onaya kadar açık ve zorunlu; revizyon onayı mevcut eşitleme kuyruğuna yazılır. Onaylanan not açılıp kapatılabilir. Diğer güncellemeler ayrıntılı onay ekranında kalır.
- Personel son 100 incelenmemiş çakışmayı gösterir; daha eski ve incelenen tam kayıtlar yerel arşive taşınır. Bulut rozetiyle inceleme; gerçek bekleyen işlemler silinmez. Tek bildirim zamanlayıcısı ve daha az gereksiz veri işleme.
- Birleşik ERP PR #72, önceki #69 ve #71 değişikliklerini içerir. Kapsam denetimi ile 225 regresyon + 4 ek test başarılı. Fiziksel ekran ve iki cihazlı canlı eşitleme testi yapılmadı. Firebase Rules/Hosting, canlı veriler ve diğer uygulamaların iş mantığı değiştirilmedi.

## v2.5.5 — Uzun çalışma kararlılığı, hata teşhisi ve tam ekran

- Uzun çalışma kararlılığı: Firebase SSE bağlantısı kapandığında boş okuma döngüsü durdurulur; kontrollü yeniden bağlantı ve geri çekilme uygulanır. Bildirimler birleştirilir, gereksiz tam sipariş çekimleri ve arşiv yazımları azaltılır.
- Hata teşhisi: 422 hazırlama/kolileme nedenleri ve bilinen Windows COM/native hata kodları güvenli sınıflarla gösterilir; rapor uyandırma kuyruğu sınırlıdır. Ham hata mesajı veya müşteri verisi yüklenmez.
- Sipariş detayları, ayrılmış sekmeler, kitap havuzu, yerel derlemeler ve diğer geniş ERP pencerelerinde büyütme, geri yükleme ve F11 tam ekran. Tekrar açılışta pencere durumu korunur.
- Yerel derleme PDF ve klasör seçimi Qt üzerinden yapılır; Windows native COM seçici kaynaklı riski azaltır. Çoklu seçim ve iptal korunur.
- ERP PR #66 ve #67 birleşti; 221 regresyon ve 4 ek test başarılı. Gerçek cihazda saatler süren donma ve Windows COM hatası yeniden üretilmedi. Firebase Rules/Hosting, canlı veriler ve diğer uygulamaların iş mantığı değiştirilmedi.

## v2.5.4 — Brüt/net ciro ve muhasebe farkları

- Brüt ciro kesinti öncesi, net ciro iade ve kayıtlı kargo giderleri sonrası gösterilir. Net ciro kartında açılır kesinti dökümü; iade istatistiklerinde tekrarlı brüt ciro kaldırıldı.
- Önceden ödenmiş kargo tekrar açık fark oluşturmaz. Yalnız toplam tutarı bulunan eski ödeme kayıtları, gerçek net tahsilat girişi veya doğrulanmış geçmişle düzeltilebilir; tahmini kargo farkı gösterilmez.
- Fark kartları, ilgili siparişin tamamlanan/arşiv/iade listesindeki kesin kaydına yönlendirir.
- ERP PR #64: 213 regresyon testi ve 4 ek test başarılı. Canlı 20 Kasım tahsilatı ve iki cihazlı manuel doğrulama yapılmadı; Firebase Rules/Hosting ve kullanıcı verileri değişmedi.

## v2.5.3 — Analitik kararlılığı ve doğrulanabilir eski ödeme tutarları

- Günlük muhasebe tablosunda tarih başlığı ile bakiye sözlüğü ayrıldı; AttributeError giderildi. Takvim ay/yıl alanları ilk rapordan önce başlatılır.
- Eski ödeme tutarı, kayıtlı iade ve kargo değişiklikleri geriye alınarak yalnız özgün fingerprint (hash) kesin eşleşirse kurtarılır. Doğrulanamazsa gerçek önceki tutar manuel girilir; tahmin yapılmaz.
- Belirsiz ödeme tutarları sıfır yerine — veya kısmi toplam olarak gösterilir; HTML raporu aynı ayrımı korur.
- Hata kaydında gerçek satır sonları kullanılır. Tam analitik rapor, negatif iade farkı, bilinmeyen bakiye ve sipariş kartı bağlantısı regresyon testine dahil edildi.
- ERP PR #62 kapsam ve Windows regresyon testleri başarılı. Canlı Firebase muhasebe yazımı ve iki cihazlı manuel test yapılmadı. Firebase Rules/Hosting, kullanıcı arşivleri ve diğer uygulama iş mantığı değiştirilmedi.

## v2.5.2 — Muhasebe ödeme farkları ve güvenli yeniden onay

- Ödenmiş günün son onaylanan net tutarı korunur; iade ve sonradan eklenen kargo gideri negatif fark, yeni satış pozitif fark olarak ödenmemiş bakiyeye yansır.
- Fark oluşan günler takvimde kesikli çerçeve ve işaretle ayrılır. İade, eksik kargo ve değişen sipariş kartlarından normal sipariş detayına geçilir; HTML raporu aynı muhasebe tutarlarını kullanır.
- Önceki tutar bilinmeyen eski ödeme kayıtları için gerçek tutar bir defa manuel girilir; tahmini tutar kullanılmaz. Eski imzası eşleşen günler ÖDENDİ ile tutar bazlı onaya geçirilir.
- Güncel mali görünüm ve önceki muhasebe kaydı doğrulanarak yeniden onay verilir; eşzamanlı kayıtlar için ETag kontrolü. Mevcut Yönetici cihazlarının tümü yeni sürüme geçirilmelidir.
- ERP PR #60: 208 regresyon testi ve 4 ek kontrol başarılı. Canlı Firebase muhasebe yazımı ve iki cihazlı manuel test yapılmadı. Firebase Rules/Hosting, kullanıcı arşivleri ve diğer uygulama iş mantığı değiştirilmedi.

## v2.5.1 — Sipariş takibinde görünür ilerleme ve kompakt filtreler

- Hazır ve Koli sayaçları yanında dolu/boş nüsha hapçıkları, büyük adetlerde oransal ilerleme çubuğu.
- Kısmi ve tam ilerlemede kalın kesikli/düz durum çerçeveleri ve hover vurgusu; renk körü modunda sarı/camgöbeği.
- Aktif sipariş detayında hatırlanan Tümü / Siyah-Beyaz / Renkli tıklamalı filtreleri ve kompakt Hepsini seç düğmesi. Dar pencerede araçlar iki satıra sığar.
- Eski kolileme özetleriyle uyumluluk, pencereye bağlı gecikmeli yerleşim ve kaydırma zamanlayıcıları. Sipariş verileri ve iş kuralları korunur.
- ERP PR #58 kapsam ve Windows regresyon testleri başarılı. Fiziksel ekran ve yoğun spooling yükü manuel doğrulanmadı. Firebase Rules/Hosting ve diğer uygulama iş mantığı değişmedi.

## v2.5.0 — Baskı türü filtreleri ve sipariş ekranı performansı

- Sipariş detayında ve genel bakışta ⚫ SİYAH-BEYAZ / 🎨 RENKLİ belirteçleri ve daha okunabilir etiketler.
- Baskı türü filtreleri yerelde hatırlanır; hazırlanmayan ve kolilenmeyen filtreleriyle birlikte çalışır. Toplu ilerleme işlemleri seçili görünür baskı türleriyle sınırlıdır.
- Tamamlanan siparişlerde kayıt tarihi veya tamamlanma tarihi seçilebilir.
- Sınırlı QImage kapak önbelleği, değişmeyen kartların yeniden kullanımı, gereksiz arayüz yenilemelerinin azaltılması ve bulut güncellemelerinin birleştirilmesi. Qt kaynaklarının kapanış yaşam döngüsü düzeltildi.
- ERP PR #56 kapsam ve Windows regresyon testleri başarılı. Gerçek spooling yükünde stres testi yapılmadı. Firebase Rules/Hosting, kalıcı sipariş kayıtları ve diğer uygulamaların iş mantığı değiştirilmedi.

## v2.4.1 — Sipariş kartları, adet sayaçları ve ZIP güvenliği

- Normal sipariş ve Yerel Derlemeler düzenleyicilerinde katalog tarzı yan yana kapak kartları, sabit boyutlu SB/RNK adet sayaçları, artı/eksi ve çift tıklamayla adet girişi. Rakamlar yazı tipi ve tema metin yerleşiminden bağımsız çizilir.
- Katalogda renkli baskısı olmayan kitaplarda RNK seçeneği gizlenir; mevcut eski renkli satırlar korunur.
- Yarım baskı seçeneği sonradan değiştirildiğinde yeniden ZIP derleme: tamamlanmış arşiv doğrulanır, boş hedef dosya oluşturulmadan kaydedilir, küçük PDF'lerde zorunlu ZIP64 kaldırılır. Önceki ZIP ve PDF içerikleri korunur; yeni ZIP adı gösterilir.
- ERP PR #53 kapsam ve Windows regresyon testleri başarılı. Gerçek kullanıcı bilgisayarında ekran görünümü, bozuk ZIP örneği ve derleme performansı doğrulanmadı. Firebase Rules/Hosting, yerel kayıt şeması ve diğer Suite uygulamalarının iş mantığı değişmedi.

## v2.4.0 — Sipariş düzenleme, sesli uyarı ve yerel yarım baskı

- Personel ve Yönetici sipariş düzenleyicisinde kompakt kitap kartları, okunabilir adet kontrolleri ve anlık kitap arama önerileri; desteklenmeyen RNK seçeneği gizlenir, mevcut renkli sipariş satırları korunur.
- Personel için yeni bekleyen sipariş revizyonlarında ayrı sesli uyarı: Windows Türkçe TTS veya iki tonlu yedek uyarı. Mevcut yeni sipariş Ozan kayıtları korunur.
- Yönetici Yerel Derlemeler bölümünde dışarıdan PDF siparişi yükleme; sipariş kodu, ciro, not, SB/RNK, adet ve gerçek PDF sayfa sayısı. Dosyalar yerel arşive kopyalanır.
- Yerel sipariş oluşturma ve düzenlemede 'Sayfa sayısını yarım hesapla' kutusu: her kitap nüshasında (sayfa + 1) // 2 baskı yüzü üzerinden baskı ve spiral maliyeti, brüt kâr ve marj hesaplanır.
- Orijinal sayfa sayısı ve PDF baytları korunur. Eski siparişlerde yarım baskı varsayılan olarak kapalıdır; yeni ZIP baskı talimatında 2 sayfa/1 yüz bilgisi yer alır.
- ERP PR #51 kapsam ve Windows regresyon testleri başarılı. Gerçek kullanıcı bilgisayarında manuel ekran, ses ve büyük PDF testi yapılmadı. Firebase Rules/Hosting ve diğer Suite uygulamalarının iş mantığı değiştirilmedi.

## v2.3.0 — Yerel Derlemeler: fason maliyeti ve brüt kâr analizi

- Yönetici Yerel Derlemeler tablosunda toplam kitap, SB/RNK sayfa, toplam sayfa, ciro, fason maliyeti ve brüt kâr.
- Otomatik tarife: SB 0,45 TL/sayfa, RNK 0,55 TL/sayfa; her fiziksel kitap için 1–300 sayfa 30 TL, 301–400 sayfa 35 TL, 401–499 sayfa 40 TL, 500+ sayfa 45 TL spiral.
- Açık ve bitmiş gruplarda ayrı maliyet, brüt kâr ve ciro ağırlıklı kâr marjı; düzenleme ekranında anlık önizleme ve maliyet kırılımı.
- Sayfa bilgisi eksikse maliyet ve kâr, ciro sıfırsa marj hesaplanmaz. Kargo, vergi ve diğer giderler hariçtir. Mevcut ve yeni yerel siparişlerde aynı tarife kullanılır.
- ERP PR #49 kapsam ve Windows regresyon testleri başarılı. SQLite kayıtları, ZIP içeriği, Firebase, Personel ve diğer uygulama iş mantığı korunur. Gerçek kullanıcı ekranında manuel test yapılmadı.

## v2.2.1 — Yerel Derlemeler: kapaklı ayrıntı, düzenleme ve sade numaralandırma

- Yönetici Siparişler üst barında tek Yerel Derlemeler sekmesi; açık ve bitmiş gruplar içeride, ayrı toplamları korunur.
- Sipariş ayrıntıları kapaklı yatay kitap şeritleri, SB/RNK adet ve sayfa bilgileriyle gösterilir; tema kontrastı düzeltilir.
- Referans, ciro, not ve kitaplar düzenlenebilir; kitap ekleme/çıkarma ve adet kontrolü. Onaylı silme kayıtları listeden kaldırır, SQLite geçmişini korur.
- D001, D002 numaraları ve D001.zip dosya adları; mevcut kimlikler ve eski ZIP dosyaları korunur. Baskı içeriği değişirse eski ZIP göstergesi temizlenir.
- ERP PR #47 kapsam ve Windows regresyon testleri başarılı; canlı Firebase, Personel iş akışı ve diğer uygulamaların iş mantığı değiştirilmedi. Gerçek kullanıcı bilgisayarında manuel ekran testi yapılmadı.

## v2.2.0 — Yönetici yerel derleme havuzu ve fason baskı takibi

- Yönetici kataloğundan normal sipariş yerine bağımsız yerel Derleme Havuzu'na kayıt.
- Derleme Havuzu ve Bitmiş Derleme Siparişleri gruplarında ayrı toplam ciro, sayfa, kitap ve sipariş sayısı.
- Fason baskı tamamlanınca operatör onayı; yanlış onayda havuza geri alma. Hazırlandı/Kolilendi aşamaları yok.
- Tekli/çoklu ZIP, bağımsız D-00001 numaralandırması ve son ZIP zamanı. ZIP üretimi bitiş onayı sayılmaz.
- Yerel SQLite; Firebase, Personel, genel ciro ve analitik dışında. Normal siparişler ve diğer uygulama iş mantığı korunur.
- ERP PR #45 kapsam ve Windows regresyon testleri başarılı. Gerçek kullanıcı bilgisayarında manuel test yapılmadı.

## v2.1.3 — Sipariş düzenleme, akıllı kitap arama ve kare HUD

- Sipariş düzenleme adet kutularının sayı görünürlüğü ve +/- hizalaması düzeltildi.
- Kitap adıyla aramada 6 karakterden sonra 150 ms gecikmeli filtrelenen öneriler; tam kitap koduyla doğrudan ekleme korunur.
- Kitap kartları pencere genişliğine uyarlanan soldan sağa kompakt grid kullanır.
- Personel ve Yönetici ortak 48×48 vektör ikonlu HUD ve 110×48 bulut durumu göstergesi.
- ERP PR #43 kapsam ve Windows regresyon testleri başarılı. Canlı Firebase Rules, Hosting, kullanıcı verileri ve diğer uygulamaların iş mantığı değişmedi.

## v2.1.2 — Üst çubuk sadeleştirme ve sekme etiketi düzeltmesi

- Personel ve Yönetici üst araç çubuğunda mükerrer duyuru/güncelleme düğmesi kaldırıldı; tek Duyurular ve Güncelleme Merkezi kaldı.
- Üst kontroller 48×38, bulut göstergesi 110×38; ortak kapsül içindeki boşluklar ve hizalama düzenlendi.
- Bildirimler & Cihazlar sekmesinde Qt ampersand gösterimi düzeltildi.
- PR #41 kapsam ve Windows regresyon testleri başarılı. Canlı Firebase Rules, Hosting, siparişler ve diğer Suite uygulamalarının iş mantığı korunur.

## v2.1.1 — Ayar kartları, cihaz paneli ve bildirim iyileştirmeleri

- PDF kitaplık, Excel katalog ve görünüm kartlarının hizası; çalışma ayarlarında eş yükseklikte pillbox gezinme.
- Bildirimler & Cihazlar ortak bölümü: solda dört Ozan kaydının önizlemeleri, sağda Yönetici cihaz yönetimi veya Personel kendi cihazı.
- Personel sipariş anonslarında yalnız dört özgün yerel Ozan kaydı rastgele oynatılır. Eski sesler ve TTS/uyarı tonu kaldırıldı; dört ayrı ve rastgele dinleme düğmesi.
- Güncelleme denetimi, cihaz yetkisi, ayarlar ve diğer üst araçlar eş boyutlu ikonlar; bağlantı durumu renkli ve dar ekranlarda uyarlanabilir.
- Yönetici cihaz panelinin Windows QSplitter yerleşimi düzeltildi; PR #39 Windows regresyon ve kapsam kontrolleri başarılı.
- Canlı Firebase Rules, Hosting ve kullanıcı verileri değiştirilmedi; diğer Suite uygulamalarının iş mantığı korundu.

## v2.1.0 — ERP Yönetici ve Personel yenilemesi

- Yönetici Hata Merkezi: filtreler, toplu inceleme/silme, HTTP hata kodları, işlem aşaması ve açıklamalı ayrıntılar.
- Bağlı Bilgisayarlar: UID, arama, özel cihaz adı, koşullu pasif cihaz temizleme. Canlı Rules dağıtımı ayrı ve owner onayına bağlı.
- İşlem günlüğü: tarih başlıkları, gerçek zaman damgaları, 120 saniyelik gruplama ve aktivite filtreleri.
- PDF/Excel/görünüm ortak Uygulama Ayarları sayfası; sistem sağlığı kaldırıldı.
- Sipariş derleme yalnız Yönetici. Geçmiş checkout not kurtarma kaldırıldı; yeni mobil not aktarımı ve baskı talimatı notları korunur.
- Bulut uyarıları 14 saniyede normale döner; sayaç yarışları geçici hata olarak sırada tutulur.
- ElevenLabs kaldırıldı; dört özgün Türkçe Canva Ozan M4A anonsu gömülü ve çevrimdışı oynatılır. Kaynak dosyaların SHA-256 değerleri doğrulandı; Windows Türkçe ses/uyarı tonu alternatif olarak korunur.
- Diğer Suite bileşenlerinin iş mantığı, canlı veri ve Hosting değiştirilmedi.

## v2.0.53 — Mobil sipariş notları ve güvenli eski checkout kurtarma

- Mobil checkout `order_note` (en fazla 2000 karakter) mevcut ERP havuz siparişine ve `Yeni sipariş notu` uyarısına aktarılır (PR #30).
- Önceki Windows importer'ın notsuz oluşturduğu checkout siparişleri, kaynak checkout'ta not duruyorsa UUIDv5 / istek kimliği doğrulanarak ETag (CAS) ile onarılır (Issue #32, PR #34). Mevcut not/uyarı, silinmiş veya uyuşmayan sipariş asla ezilmez; aynı sipariş iki kez oluşturulmaz.
- `Siparişi Derle` ZIP içindeki `BASKI_TALIMATI.txt` dosyasına not varsa mevcut 3 satırın ardından `Sipariş Notu` ve notun tamamı eklenir (PR #31).
- Mobil PR #33 entegrasyon kodu üretimde. Canlı Firebase Rules ve Hosting bu Windows release tarafından değiştirilmez; gerçek geçmiş not kurtarma yalnız checkout kaynağında not bulunuyorsa mümkündür.

## v2.0.52 — Fason ZIP adet etiketleri ve üç satırlık baskı talimatı

- `Siparişi Derle` ZIP'inde PDF dosya adının başında baskı miktarı gösterilir: `2 ADET - DOSYA_XXXXXXXXXXXX.pdf` (1 adet için de).
- `BASKI_TALIMATI.txt` yalnız sipariş kodu, toplam basılacak sayfa sayısı ve toplam kitap sayısı içerir.
- Sipariş sayfa toplamında kayıtlı tarihsel sayfa bilgisi önceliklidir; yoksa katalog bilgisi kullanılır. Tekli/seçili ZIP özetleri yalnız paketteki kitapları kapsar.
- Kaynak PDF'ler değiştirilmez, sıkıştırılmaz ve Firebase'e yüklenmez. Siyah/Renkli klasörleri, rastgele adlar ve tek Windows Suite kurulumu korunur.

## v2.0.51 — Hızlı fason sipariş ZIP

- **Siparişi Derle**: Kaynak PDF'ler 300 DPI yeniden oluşturulmadan, birebir ZIP'e aktarılır. Zaman kaybettiren anonimleştirme ve yeniden sıkıştırma kaldırıldı.
- Tekli/seçili/tüm sipariş, Siyah/Renkli klasörleri, rastgele PDF isimleri, baskı adet talimatı ve Masaüstüne tek ZIP korunur.
- **Önemli:** Kaynak PDF'nin metadata bilgisi, filigranı ve içerikleri artık değiştirilmez; yalnız ZIP içindeki dosya adı rastgeleleştirilir. Siyah/Renkli klasörleri baskı talimatıdır, PDF renkleri dönüştürülmez.
- Firebase, yerel siparişler, cihazlar, diğer Suite bileşenleri ve tek Windows kurulum korunur.

## v2.0.50 — Fason baskı derleme ve Analitik yazdırma

- Personel/Yönetici: Sipariş detaylarında **Siparişi Derle**. Yerel kitap PDF'leri, kaynak metadata/gizli PDF objeleri taşınmadan 300 DPI sayfa görüntülerinden yeni dosyalara dönüştürülür.
- Tekli/seçili/tüm kitap derlemesi, Siyah/Renkli klasörleri, rastgele PDF adları, baskı adet talimatı; `Sipariş N.zip` otomatik Masaüstüne kaydedilir.
- Analitik HTML raporu doğrudan Masaüstüne kaydedilir, varsayılan tarayıcının yazdırma ekranı açılır.
- Arşiv, kullanıcı belgeleri, Firebase verileri ve cihaz yetkileri korunur. Görsel filigranlar görüntüye gömülüyse kalır; dosyaları üçüncü taraflara göndermeden önce gözden geçirin.

## v2.0.49 — Banner Studio

- Tek dışa aktarma: PNG/JPG/A4 PDF, üç kalite seviyesi, Windows Masaüstüne doğrudan kayıt.
- Arşivdeki A–Z sıra numarası ve kayıt adıyla dosya isimleri; sadeleştirilmiş tasarım paneli.
- Kullanıcı arşivi ve diğer Suite bileşenlerinin işlevleri korunur.

## Güncelleme Merkezi

Personel, Yönetici, Banner Studio ve Print Center **aynı kararlı Suite
sürümünü** kontrol eder. Yalnız `v2.x` Suite GitHub Releases ve gerçek
`ALFACOPYCENTER_Suite_Setup_Vx_y_z.exe` + `SHA256SUMS.txt` birlikte
yayımlandıysa güncelleme sunulur. Diğer geçmiş ERP v1/v6 yayınları Suite
güncellemesi sayılmaz.

Paket indirildikten sonra SHA-256 doğrulanır. Onaylanan güncelleme sırasında
uygulama kapanır, mevcut Suite'in seçili bileşenleri korunur ve aynı
uygulama yeniden başlatılır. ERP işlem kuyruğu doluysa ERP güncellemesi
engellenir. Print Center, yerel ERP kuyruğunu ayrıca kontrol eder.
Banner Studio kendi yerel web Güncelleme Merkezi'ne sahiptir.

Güncelleme **otomatik kontrol** ve **kullanıcı onaylı kurulum** yapar;
kullanıcı izni olmadan uygulama değiştirilmez.

## Firebase ve çevrimdışı mod

Personel ve Yönetici bulutta Firebase Authentication + Realtime Database
kullanır. Firebase cihaz kimlikleri Windows DPAPI ile korunur.
Başarılı ilk eşitlemeden sonra internet kesintisinde sipariş kuyruğu yerelde
kalır; doğru çalışma alanı yeniden doğrulanmadan buluta gönderilmez.
Firebase SSE etkin bildirim kullanır, kaçırılan olaylar periyodik denetlenir.
Gardrops satışında girilen tutarın **%100'ü** saklanır.

Açılış splash ekranında yerel dosyalar, kuyruk, katalog, cihaz kimliği ve
Firebase durumu ayrı gösterilir. İnternet olmaması uygulamayı süresiz
bekletmez. Mevcut Katalog ve Siparişler ekran tasarımı korunur.

## Veriler korunur

**Aşağıdaki kullanıcı klasörlerini silmeyin:**

- `%LOCALAPPDATA%\AlfaERP`: siparişler, kuyruk, Firebase kimlikleri,
  bildirimler ve Print Center geçmişi.
- `%LOCALAPPDATA%\ALFA_Banner_Studio_Pro`: afiş tasarımları, kapaklar,
  fiyatlar ve çalışma arşivi.

Yeni sürüm önceki Suite v2.x kurulumuna yükseltme olarak uygulanır.
İlk geçişte eski v1 ERP kurulumuyla yan yana bulunabilir; eski kısayolu
yeniden kullanmayın.

## Derleme ve doğrulama

Tek dağıtım komutu: `ALFA_BUILD_SUITE_WINDOWS.ps1`.
Tek dağıtım manifesti: `ALFACOPYCENTER_Suite.iss`.
Tek Windows kalite kapısı: `.github/workflows/alfacopycenter-suite.yml`.
Eski tekil ERP Setup betikleri yeni derlemeden çıkarılmıştır.

Yerel/CI testleri, gerçek Firebase hesap onayı ve fiziksel yazıcı
hatalarını tek başına doğrulamaz. Uçtan uca iki-PC senkronizasyon ve
fiziksel çıktı güvenilirliği ayrı operatör doğrulaması gerektirir.

[Suite yayınları](https://github.com/alarslan12/alfa-erp/releases) ·
[Firebase kurulum rehberi](firebase/RTDB_KURULUM.md)

## Yönetici kurulumu ve Cloud Shell

Suite kurulumunda **Yönetici** bileşeni seçildiğinde güçlü bir yerel kurulum
şifresi sorulur. Uygulama kaynak kodunda veya kuruluma eklenen dosyalarda
şifrenin kendisi bulunmaz; yalnız rastgele tuzla oluşturulmuş doğrulama
özeti vardır. Parola yalnız kurulum engelidir; Firebase owner yetkisini
**asla** kendi başına vermez.

Owner Firebase UID yetkisi, yetkili proje operatörü tarafından Google Cloud
Shell'de `tools/rtdb_authorize.py` ile onaylanır. Kurulum ve onaylama adımları
`firebase/RTDB_KURULUM.md` dosyasındadır.

## v2.0.24: Excel / Firebase katalog eşleştirme onarımı

Katalogda kitap kodları veya sayfa bilgileri yanlışsa doğru Excel'i
Yönetici uygulamasındaki Excel kataloğu bölümünden buluta yeniden yükleyin.
Kaynak kodu kitapları satır sırasına göre numaralandırmaz: Excel'deki kod
esas alınır. Firebase'deki eski kitap verileri yükleme öncesi otomatik
yedeklenir; yazılan kitaplar ve mobil katalog sunucudan doğrulanır.
Personel uygulamasında onaylı cihazlara Excel Katalog seçeneği de vardır.

Yetki reddi yaşanırsa Cloud Shell araçları ile salt-okunur karşılaştırma
ve kontrollü düzeltme yapılabilir (firebase/RTDB_KURULUM.md).
Yeni Suite kurulumu canlı Firebase katalogunu tek başına değiştirmez.

## v2.0.24: Sipariş sekmeleri ve bildirim ajanı

Sipariş detayları sayısal kitap koduyla sıralanır. 'Hazırlanmayanlar'
ve 'Kolilenmeyenler' filtreleri tek buton alanını paylaşır. Sekme çubuğunda
sekme dışarı sürüklenerek ayrı pencere yapılır; pencerenin üstünden
sekme çubuğuna geri sürüklenebilir ya da 'Sekmeye geri al' kullanılır.

Ayarlar → Bildirim sesi içinde ücretsiz Windows konuşma sesleri ve
isteğe bağlı ElevenLabs sesleri bulunur. Personel kurulunca zamanlanmış
görev `ALFA_ERP_OrderNotifications` kullanıcının oturumu açıldığında
bildirim ajanını başlatır. ERP kapatılsa da ajan sistem tepsisinde kalır.
Windows kullanıcı oturumu açık ve Firebase cihazı onaylı olmalıdır.

Yatay ilk PDF sayfaları 270° döndürülür. Kapaklar için Ayarlar →
Tara ve kapakları güncelle kullanılabilir. Manuel kapaklara dokunulmaz.

## Suite v2.0.24 — finans paneli ve telafi muhasebesi

Analitik sayfasında en önemli dört ciro göstergesi kendi panelinde
birbirine yakın ve açıklamalı görünür. Ödeme değerleri tamamlanma günü
bazlı 'Ödendi' işaretinden hesaplanır; doğrudan banka tahsilatı değildir.

Telafi siparişinde fiyat girilmez ve tüm yerel yeni/düzenle işlemleri
0 TL ciro kaydeder. Kargo bedeli yalnız tamamlanırken sorulup
Analitik'te Telafi/Açık Adres olarak ayrı gösterilir. Kargo sonrası
cirodan baskı, işçilik veya diğer giderler düşülmediği için net kâr
değildir. Önceden yanlış ciro yazılmış telafi kayıtları raporda satış
görülmez; geçmiş sipariş verileri otomatik olarak değiştirilmez.

Yatay ilk PDF kapaklar artık ters yöne değil +90° döndürülür; kapakları
yenilemek için Ayarlar → Kapakları tara / güncelle kullanılabilir.


## v2.0.24: Önceki çalışan sürüm kaynaklarına dönüş

PDF/kapak/Excel/katalog kodları v2.0.19 sürümüne geri alındı. Yerel otomatik JPEG kapaklar manifest yüzünden gizlenmeyecek. Firebase verileri otomatik değiştirilmez. Kurulumdan önce `%LOCALAPPDATA%\AlfaERP` klasörünü ve Excel/PDF arşivini yedekleyin. Sayfa sayıları Firebase'de zaten sıfırlanmışsa eski Excel veya `catalog_backups` dosyalarıyla ayrıca geri yüklenmelidir.

## v2.0.25: DUSDATA 33 ve DENTTEST PDF kapakları

Çalışan v2.0.24 sistemi korunur. Tam ve benzersiz kitap adından PDF eşleştirilir; DUSDATA 33 / DENTTEST seri sayıları kitap koduyla karışmaz. Var olan kapaklar ve Firebase verileri değişmez. Ayarlar → Görünüm'de sayfa bilgisi boş kitapların gösterimi isteğe bağlıdır (varsayılan açık). Personel ve Yönetici aynı ortak PDF ve ayar kodunu kullanır.

## v2.0.26 — TUSDATA Konu kapakları ve sayfasız kitaplar

TUSDATA Konu kapakları sırası değişmiş veya `Cilt 1` eklenmiş PDF dosya adlarıyla benzersiz eşleştirilir; diğer serilere veya cilt numaralarına ait PDF seçilmez. Eşleşmeyen gerçek dosya adları `alfa_pdf_eslestirme_raporu.json` dosyasına kaydedilir. Katalog kartlarında sayfa sayısı boş/0 kitaplar varsayılan gizli; Personel/Yönetici aynı ayarı kullanır. Firebase verileri ve eski kapaklar korunur.

## v2.0.27 — Sipariş etiketi ve seri araması

Aktif sipariş ve havuz kapaklarında toplam nüsha, SB/RNK adetleri görünür. Katalogda TUSDATA 24, 24 TUSDATA, TUS 24 gibi aramalar tam sayı eşleşmesi ve seri adını kullanır. Personel ve Yönetici ortak kodu güncellenmiştir. Firebase ve PDF eşleştirme korunur.

## v2.0.28 — Sade sipariş etiketleri

Kapaklarda yalnızca mevcut SB/RNK adetleri sağ üstte gösterilir; siyah toplam rozeti kaldırıldı. Diğer işleyiş korunur.


# ALFACOPYCENTER Suite v2.0.30 — Stabilite ve optimizasyon

- Doğrudan v2.0.28 çalışan kaynak ağacı esas alınmıştır. İptal edilen v2.0.29 kargo fişi özelliği dahil değildir.
- Güncelleme indirmeleri 512 KiB bloklarla yapılır; arayüz ilerleme bildirimleri saniyede yaklaşık 10 ile sınırlandırılır, son ilerleme her zaman bildirilir. SHA-256 ve kurulum öncesi eşitleme kontrolleri korunur.
- İptal edilen v2.0.29 yeni güncelleme merkezinde aday olarak değerlendirilmez.
- Sipariş bildirimi servisinde durum değişmediyse gereksiz yerel JSON yazımı yapılmaz; yeni sipariş tespiti ve ses davranışı korunur.
- Personel, Yönetici, Banner Studio ve Print Center aynı Suite paketindedir.
- Firebase güvenlik kuralları, veri modeli, kullanıcı yetkileri, Katalog ve Siparişler kodu v2.0.28 ile aynıdır. Yeni kural yayımlamak gerekmez.
- Daha önce canlı kargo fişi kuralları yayımlandıysa, aktif siparişleri tamamlamadan önce durum ayrıca doğrulanmalıdır.


# ALFACOPYCENTER Suite v2.0.31 — Sipariş notu ve değişiklik onayı (ön izleme)

- Sipariş oluştururken isteğe bağlı not alanı; boş not için soru veya popup yok.
- Yönetici, havuz/aktif siparişlerin notlarını ve mevcut düzenlenebilir bilgilerini güncelleyebilir.
- Yeni not veya iş alanı/kitap varyantı değiştiğinde sipariş kartı sarı/turuncu uyarı verir. Hazırlama/kolileme sayacı veya normal durum geçişi revizyon üretmez.
- Sipariş detayına veya karttaki uyarıya basınca detaylı eski/yeni değerler, eklenen/çıkarılan kitap kodları, SB/RNK ve miktarlar gösterilir. Kitap kodu hover'ında yerel kapak ve isim görünür.
- Okudum, anladım işaretinden sonra mevcut revizyon bulutta koşullu olarak onaylanır. Onay sipariş/revizyon başına ortaktır, onaylayan cihaz kayıtlıdır. Yeni revizyon yeni onay ister.
- Aktife alma, hazırlama/kolileme ve tamamlama mevcut revizyon okunana kadar yeni istemcide engellenir. Eski kuyruk revizyonu buluta yazılmadan reddedilir; çevrimdışı önbellek anlık olarak eski görünebilir.
- Firebase kuralları değiştirilmedi. Uygulama düzeyi kontroller, eski sürümler veya doğrudan yetkili Firebase istekleri için sunucu kuralı garantisi değildir. Üretimde her cihazda yeni istemci ve gerekiyorsa ayrıca güvenlik kuralı doğrulaması gereklidir.
- v2.0.30 kararlı kanalda kalır; bu paket ön sürümdür. Canlı veritabanı, cihaz kayıtları veya mevcut siparişler dağıtım sırasında değiştirilmez.


# ALFACOPYCENTER Suite v2.0.32 — Kolilenen kitapların görsel ayrımı (ön izleme)

- Yalnız bütün SB ve RNK kopyaları kolilenmiş kitapların kartı hafif şeffaf yeşil, kenarı yeşil ve hover sırasında daha belirgin yeşil olur.
- Sipariş detayları, aktif sipariş kapakları, siparişlere genel bakış ve arşivdeki gerçekten kolilenmiş kitaplar aynı görsel durumu kullanır.
- Hazır ama tamamen kolilenmemiş kitaplar tam yeşile dönmez. Koli geri alınınca normal görünüm anında geri gelir.
- Halihazırda açık takip pencereleri, cihaz eşitlemesi ve genel bakıştaki koli değişikliklerinde mevcut kartları günceller.
- SB/RNK adet rozetleri, sipariş güncelleme uyarıları, mevcut filtreler, PDF erişimi ve veri işlemleri korunur.
- v2.0.31 sipariş notu ve revizyon onayı özelliklerini içerir. Firebase kuralları ve canlı veriler değiştirilmez; v2.0.30 kararlı kanalda kalır.


# ALFACOPYCENTER Suite v2.0.33 — Sipariş notu ve okundu akışı düzeltmesi (ön izleme)

- Katalog ve yönetici not alanları koyu/açık/kontrast temada okunabilir; isteğe bağlı not alanı açılıp kapanabilir.
- Yeni oluşturulan notlu siparişte "Siparişin notunu incele" uyarısı; popup yalnızca notu gösterir. Sonradan yapılan değişiklikler gerçek eski/yeni değerlerle gösterilir.
- Okuduğunu onaylamak ağ işlemini beklemez: önce mevcut kalıcı yerel kuyruğa yazılır, pencere kapanır. Mevcut Sync worker onayı daha sonra gönderir.
- Yeni sipariş veya bekleyen düzenleme önce buluta işlenir; sonra tam revizyonun onayı, ardından hazırlama/kolileme ve durum hareketleri sırayla gönderilir. Eski revizyon reddedilirse uyarı yeniden gösterilir.
- Uyarı düğmesinden açılırsa onay yalnız popup'ı kapatır; Sipariş detayı düğmesinden açılırsa onaydan sonra detay açılır.
- Popup'a ait QThread kaldırıldı ve takip ekranında eski widget referansları temizlendi. Bildirilen kapanma hatasının kesin kaynağına ait crash trace sağlanmamıştı.
- ÖNEMLİ: v2.0.32 yeşil kolileme görselleri ve not/yenileme sistemi korunur. Firebase kuralları değişmedi; yeni istemcilerde yerel okundu onayı optimistiktir. Çevrimdışı eski revizyonla yapılan işlemler sunucuda reddedilebilir. Tüm cihazlar aynı sürüme yükseltilmeden kilit garantisi yoktur.
- v2.0.30 kararlı kanalda kalır. Bu paket önce ön sürüm olarak yayımlanır.


# ALFACOPYCENTER Suite v2.0.34 — Aktif sipariş üretim özeti (ön izleme)

- Aktif siparişlerin üst kısmında altı kompakt, tema uyumlu gösterge: aktif sipariş sayısı, toplam kitap/SB/RNK, kalan kitap, basılacak kitap/sayfa, kolilemeye hazır kitap, toplam ciro/sayfa.
- Kalan kitap = toplam - kolilenen; basılacak kitap = toplam - hazır; kolilemeye hazır = hazır - kolilenen.
- Kalan sayfa sayısı sipariş satırındaki gerçek nüsha ve sayfa bilgisiyle hesaplanır. Eksik sayfa bilgisi varsa belirtilir.
- Üretim toplamları filtrelerden bağımsız tüm aktif siparişleri kapsar. Filtrelenmiş sipariş sayısı ayrı gösterilir. İşlem ve seçim düğmeleri ayrı bir satırda kalır. Dar ekranda göstergeler iki satıra yerleşir.
- Mevcut sipariş hazırlama/kolileme, not sistemi, katalog, Firebase kuralları ve canlı veriler değiştirilmez. v2.0.33 özellikleri korunur; v2.0.30 kararlı kanalda kalır.


# ALFACOPYCENTER Suite v2.0.35 — Yüksek görünürlük / renk körlüğü modu (ön izleme)

- Personel ve Yönetici > Ayarlar > Görünüm altında isteğe bağlı Renk körlüğü modu. Cihazın mevcut tema ayarından bağımsız, yerelde kalıcıdır.
- Tam kolili kitapların kartları ve kapakları yoğun cyan/mavi tint, 3 px belirgin kenar, güçlü hover ve mevcut tik ile ayrılır. Kolileme geri alınınca normal kart geri gelir.
- Tamamlanan sipariş kartları, durum rozetleri, koli ilerleme çubuğu ve paketleme göstergeleri cyan; hazırlama çubuğu sarı.
- Okunmamış not ve güncelleme uyarılarında yüksek kontrastlı parlak sarı, sürekli görünür çerçeve ve yavaş renk geçişi. Eski/çıkarılan değerler sarı, yeni/eklenen değerler cyan; metinsel açıklamalar korunur.
- Mod kapatıldığında önceki renkler geri gelir. Açık, koyu ve kontrast temasının üzerinde uygulanır; mevcut kartları yeniden oluşturmaz.
- Sipariş verileri, Firebase güvenlik kuralları, katalog ve v2.0.34 üretim özeti korunur. Kararlı kanal v2.0.30 olarak kalır; yeni sürüm ön izleme.


# ALFACOPYCENTER Suite v2.0.36 — Sipariş arşivi ve arayüz düzeltmeleri (ön izleme)

- Tamamlanan sipariş kartları ve kapaklarda hareketli hover rengi kaldırıldı; tamamlanma tiki ve sabit koli rengi korundu.
- Tamamlananlar ve Arşiv ekranı 20'şer kayıtlık önceki/sonraki sayfalara ayrıldı. Son üç takvim günü (bugün ve önceki iki gün) güncel sekmede; eski kayıtlar arşiv görünümünde. Siparişler silinmez ve veritabanında taşınmaz.
- Yönetici, aktif veya tamamlanmış açık adres siparişinin kart menüsünden kargo ücretini ekleyebilir/düzenleyebilir; mevcut yerel kuyruk ve koşullu bulut yazımı kullanılır. Siparişin ilk eşitlemesi tamamlanmış olmalı.
- Analitik'te tüm aktif açık adres kargoları ayrı gösterilir; tamamlananlar tamamlanma tarihine göre mevcut kargo ve kargo sonrası ciro hesaplarına dahil edilir. Böylece çift sayım yapılmaz.
- Renk körlüğü modu ortak tema paletindeki kırmızı/yeşil tonlarını sarı/maviye dönüştürür; özel sipariş/kitap durumları ve analitik çizimleri de uyarlanır. Kitap kapağı görselleri değiştirilmez.
- Sipariş düzenlemede daha görünür ayrı eksi/artı adet düğmeleri. Kitap eklendi/çıkarıldı bildirimlerinde başlığın altında özel kapak önizleme ipucu; diğer bildirimlerde ipucu yok.
- Firebase kuralları ve canlı veriler değiştirilmedi. Yöneticiye özgü yeni işlem istemci ve rol doğrulamasıyla sınırlıdır; doğrudan Firebase istekleri için yeni sunucu kuralı uygulanmadı.
- v2.0.35 kararlı kanalda kalır; v2.0.36 Windows kalite kapısından sonra ön sürüm olarak yayımlanır.


## v2.0.37 — Telafi sipariş etiketi

Telafi siparişleri havuz, aktif, tamamlanan ve arşiv kartlarında 0 TL yerine **TELAFİ SİPARİŞ** gösterir. Finansal değerler, kargo giderleri ve Firebase verileri değiştirilmez.


## v2.0.40

Yönetici kargo ücretlerini takip eder, tamamlanan siparişleri iade olarak işaretler veya geri alır. İadeler tamamlanma dönemindeki cirodan düşülür. Firebase durum enum ve kuralları değişmez.


## v2.0.40 — Banner arşivi, iade sebebi ve performans

Banner Studio tasarım arşivine arama ve silme/ad değiştirme/seçim sonrasında kaydırma konumu koruması eklendi. Yönetici iade sebebini zorunlu kaydeder, sonradan düzenler; kartın altında görüntülenir. Senkronizasyon kaynaklı gereksiz görünmeyen ekran yenilemeleri birleştirildi. Firebase yetki kuralları ve 4 programın tek Setup kurulumu korunur.


## v2.0.40 — Banner Studio arka plan süreçleri

Tarayıcı sekmesi kapatıldığında Banner Studio yerel sunucusu sonlandırılır. İkinci kez açma yeni bir sunucu oluşturmaz, mevcut oturumu açar. Sekme beklenmedik biçimde kapanırsa 15 dakikalık heartbeat kaybı sonunda sahipsiz sunucu temizlenir. Kullanıcı tasarım arşivi değişmez.
