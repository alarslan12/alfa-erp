"""Offline embedded ALFACOPYCENTER Suite release history.

This is shipped inside every ERP EXE so notes are available without GitHub
or Firebase connectivity. Exact historical release pages remain accessible at
https://github.com/alarslan12/alfa-erp/releases.
"""

_RELEASES = [
    ("2.6.5", "ERP kararlılığı ve katalog güncellemesi", [
        "Excel’de boş bırakılan sayfa sayısı eski katalogdan devralınmaz. Önceki hatalı değerleri düzeltmek için güncel Excel’i bir kez yeniden aktarın. Bu işlem ortak kataloğu da günceller.",
        "İkinci açılışta geçerli cihaz önbelleği kullanılır. Kapak kontrolü ve pencere boyutlandırma işlemleri düzenlendi.",
        "Aktif yerel siparişin ayrıntılarında kitap özelliklerini değiştirip kaydedebilirsiniz. Bitmiş sipariş ayrıntıları salt okunur.",
        "Dosya seçimlerinde Qt pencereleri kullanılır. Windows COM hata raporları ayrıntılandırıldı.",
    ]),
    ("2.6.4", "Yerel siparişler ve fasoncu tarifeleri", [
        "Yerel siparişte arşiv kitapları ve dış PDF’ler birlikte eklenebilir. Dış PDF kapakları ilk sayfadan hazırlanır.",
        "Kitap özelliklerinden tek yönlü baskı, yarım hesap, spiralsiz üretim ve kitap notu seçilebilir. Tümü spiralsiz seçeneği tüm kitapların spiral bedelini kaldırır.",
        "Fasoncu tarifesinde sayfa ve spiral ücretleri doğrudan yazılabilir. Ayrı azaltma ve artırma düğmeleri ile manuel sayfa aralıkları kullanılabilir.",
        "ZIP durumu ayrı sütunda gösterilir. Kitaba özel talimatlar BASKI_TALIMATI.txt içinde ilgili PDF ile eşleştirilir.",
        "Numarası değişen yerel kitaplar benzersiz ad eşleşmesiyle bulunur. Belirsiz eşleşmede ZIP oluşturma durur.",
        "Seçili ERP düğmelerine fareyle üzerine gelme stili ve yerel kapak/ZIP durum kontrolleri eklendi.",
    ]),
    ("2.6.3", "Banner Studio arşiv konumu, güncel önizleme ve render performansı", [
        "Arşiv açılıp kapatıldığında son seçilen ilan, kaydırma konumu, arama filtresi ve yüklenen kart sayısı korunur.",
        "İlan kaydedildiğinde yeni önizleme revizyonu oluşturulur; arşivdeki değişen kart güncel görseli gösterir.",
        "Dosya parmak izli sınırlı kapak ve küçük JPEG önbellekleri, ETag doğrulaması ve değişen manifestlerin okunması gereksiz işlemleri azaltır.",
        "PNG kayıpsız sıkıştırma hızlandırıldı; PNG/JPEG dışa aktarmada çift kodlama kaldırıldı. Çıktı çözünürlüğü korunur.",
        "Yerel arşiv, kapaklar, taslaklar, Firebase RTDB ve diğer Suite uygulamalarının iş mantığı korunur.",
    ]),
    ("2.6.2", "Banner Studio hızlandırma ve yerel kapak yenileme", [
        "Banner Studio önizlemesi aynı anda yalnız bir render çalıştırır; gereksiz tekrarlar ve arka plandaki sekme işlemleri azaltıldı.",
        "Tasarım arşivi 48 kartlık bölümlerle açılır; yeni kartlar kullanıcı istediğinde yüklenir, açılışta tüm arşiv taranmaz.",
        "Yerel kapak klasörü dosya adları değişmedikçe baştan indekslenmez; Excel güncellemesinde yeni/silinen kapaklar otomatik tespit edilir.",
        "Excel yenilenince üzerinde çalışılan afiş ve arşiv UUID bağı korunur. Doğrulanmış kitap eşleşmeleri güncellenir, belirsiz kitaplar ve özel kapaklar silinmez.",
        "Önbelleğe alınan kapak eşleşme raporu ve otomatik taslak kaydı tekrar işlem üretmez. Windows dosya sistemi zaman damgası gecikmelerine karşı dosya adı değişiklikleri kontrol edilir.",
        "Bulut depolama, Firebase Rules, Hosting ve diğer Suite uygulama kodları değiştirilmedi. Açık Banner PR #78 ve #82 bu sürüme dahil edilmedi.",
    ]),
    ("2.6.1", "Otomatik kapak kontrolü, sipariş takibi ve fasoncu yönetimi", [
        "Excel kataloğu güncellenince yeni kitaplar, sayfa bilgisi eklenen kayıtlar ve eksik kapaklar kontrol edilir. PDF klasörüne eklenen dosyalar otomatik algılanır. Sağlam kapaklar ve elle eklenen görseller korunur.",
        "Personel ve Yönetici eşitleme sonrasında aynı ortak sipariş numarasını gösterir. Yerel derlemeler D numaralarıyla ayrı kalır.",
        "Sipariş sekmeleri pencere başlığına taşındı. Hazırla ve Kolile gruplarındaki Tümü kutuları görünen kitapları seçer. Ana pencerenin kapatma düğmesi tüm detay sekmelerini kapatır. ZIP işlemleri Yerel Derlemeler ekranında kalır.",
        "Yarım baskı sipariş oluştururken veya düzenlerken seçilir. Yalnızca seçili siparişlerde durum etiketi ve kitap başına baskı yüzü gösterilir.",
        "Fasoncu sekmesine sağ tıklayarak adı ve fiyatları değiştirebilir veya fasoncuyu silebilirsiniz. Spiral aralıkları ayrı ayrı ayarlanır. Aktif işler silme sonrasında Atanmadı grubuna geçer. Bitmiş işlerin tarifeleri korunur.",
        "Yerel derleme listesinde aynı kitabın SB ve RNK adetleri tek kapakta gösterilir. Kitaplar ayrıntı ekranında yan yana dizilir.",
        "Kırmızı renk körlüğü modunda hazırlama ve kolileme için sarı ve koyu mavi düğmeler, farklı çizgi desenleri ve yazılı durumlar kullanılır.",
    ]),
    ("2.6.0", "Fasoncu tarifeleri ve sipariş takibi", [
        "Yerel derlemede kapaklı sipariş kartları, fasoncu ataması ve her fasoncuya ayrı sekme eklendi. Toplu ZIP dosyaları masaüstünde fasoncu adına göre ayrılır.",
        "SB ve renkli sayfa fiyatları, dört spiral ücreti ve ilk üç aralığın son sayfası fasoncuya özel kaydedilir. Yarım baskıda kitap başına baskı yüzü sayısı kullanılır. Bitmiş işler önceki tarifesini korur.",
        "Ana siparişte ve yerel derlemede kod veya adres ile pozitif ciro kontrol edilir. Telafi siparişleri sıfır ciroyla kaydedilebilir. Başarısız kayıtta sepet korunur.",
        "Sipariş takibinde Hazırla ve Kolile ayrı düğme gruplarına taşındı. Filtre değişince seçim temizlenir. Kolilenmiş bir seçimde hazırlamayı geri almadan önce onay istenir.",
        "Dar ekranlarda takip araçları satırlara ayrılır. Katalogda sütun sayısı ve sayfa geçişlerinde boşluklar düzeltildi.",
    ]),
    ("2.5.9", "Geçmiş sipariş kitap eşleştirmesi ve erişilebilirlik", [
        "Geçmiş siparişlerde kitap kodu değişse bile Firebase’deki orijinal ad ve sayfa bilgisi korunarak güncel katalogla güvenli eşleştirme yapılır. Kartlar, arşiv, arama, kapaklar, raporlar ve PDF derleme doğrulanmış kitap kimliğini kullanır.",
        "Belirsiz veya eksik eşleşmeler açıkça işaretlenir; yanlış PDF açılmaz. Eski sipariş satırları, adetler, ilerleme, ciro, ödeme imzaları ve bulut işlem kuyruğu değiştirilmez.",
        "Personel çakışma uyarısı 14 saniye sonra normal bağlantı/kuyruk durumuna döner; hata arşivi ve bekleyen işlemler korunur.",
        "Renk körlüğü modunda protanopi/protanomali öncelikli kontrast, yazılı durumlar, şekil ve desenler, mavi/altın renk ayrımı ve klavye odağı iyileştirildi. Normal tema ve kitap kapakları korunur.",
        "ERP PR #79 ve #80 kapsam ve Windows regresyon kontrollerini geçti. Canlı siparişler, fiziksel kullanıcı cihazları ve klinik erişilebilirlik kabul testi yapılmadı.",
    ]),
    ("2.5.8", "Banner Studio alternatif kapak adları", [
        "Banner Studio, Protetik ve Restoratif gibi kısaltılmış ders adlarını eski kapak başlıklarıyla güvenli biçimde eşleştirir.",
        "Yerel doğrulanmış kitap kimliği ve alternatif başlıklar kapak aramasına dahil edilir; yayınevi, seri ve cilt ayrımları korunur.",
        "Güncel kodu ve doğrulanmış başlığı aynı olan JPG/PNG adaylarında en yeni kapak seçilir; çakışan eski kapaklar incelemeye bırakılır. Arşivdeki özel kapaklar korunur.",
        "PR #76 otomatik kapsam ve Windows regresyon testlerini geçti; kullanıcının gerçek yerel kapak klasörü üzerinde doğrulama yapılmadı.",
    ]),
    ("2.5.7", "Banner Studio katalog ve arşiv eşleşmesi", [
        "Banner Studio arşiv kitaplarını değişen kodlar yerine doğrulanmış kitap kimliği veya benzersiz başlık üzerinden eşleştirir.",
        "Eşleşmeyen eski kitaplar silinmez; arşivde dondurulmuş kapaklar, kitap sırası, ayarlar ve özel etiketler korunur.",
        "Eski kodla yanlış kapak seçimi engellenir. Yalnız numaralı veya çakışan kapaklar manuel kontrol gerektirir.",
        "PR #74 kapsam ve Windows regresyon kontrollerini geçti. Kullanıcı bilgisayarındaki yerel arşiv taşıma işlemi ve fiziksel kullanım testi henüz doğrulanmadı.",
    ]),
    ("2.5.6", "Personel sipariş düzenleme, kompakt takip ve çakışma arşivi", [
        "Personel havuz ve aktif siparişlerin kitap adetlerini, gönderi bilgilerini, ciro ve sipariş türünü düzenleyebilir. Mevcut not değişikliği, iade, silme ve kargo gideri Yönetici yetkisinde kalır.",
        "Sipariş takip araçları yaklaşık 28 piksel yüksekliğinde, 13 piksel kalın metinli; ekran genişliğine göre satırlara yerleşir. Sekmeler ve üst boşluklar inceltildi, kitaplara daha fazla alan açıldı.",
        "Yeni sipariş notu onaya kadar açık ve zorunlu; revizyon onayı mevcut eşitleme kuyruğuna yazılır. Onaylanan not açılıp kapatılabilir. Diğer güncellemeler ayrıntılı onay ekranında kalır.",
        "Personel son 100 incelenmemiş çakışmayı gösterir; daha eski ve incelenen tam kayıtlar yerel arşive taşınır. Bulut rozetiyle inceleme; gerçek bekleyen işlemler silinmez. Tek bildirim zamanlayıcısı ve daha az gereksiz veri işleme.",
        "Birleşik ERP PR #72, önceki #69 ve #71 değişikliklerini içerir. Kapsam denetimi ile 225 regresyon + 4 ek test başarılı. Fiziksel ekran ve iki cihazlı canlı eşitleme testi yapılmadı. Firebase Rules/Hosting, canlı veriler ve diğer uygulamaların iş mantığı değiştirilmedi.",
    ]),
    ("2.5.5", "Uzun çalışma kararlılığı, hata teşhisi ve tam ekran", [
        "Uzun çalışma kararlılığı: Firebase SSE bağlantısı kapandığında boş okuma döngüsü durdurulur; kontrollü yeniden bağlantı ve geri çekilme uygulanır. Bildirimler birleştirilir, gereksiz tam sipariş çekimleri ve arşiv yazımları azaltılır.",
        "Hata teşhisi: 422 hazırlama/kolileme nedenleri ve bilinen Windows COM/native hata kodları güvenli sınıflarla gösterilir; rapor uyandırma kuyruğu sınırlıdır. Ham hata mesajı veya müşteri verisi yüklenmez.",
        "Sipariş detayları, ayrılmış sekmeler, kitap havuzu, yerel derlemeler ve diğer geniş ERP pencerelerinde büyütme, geri yükleme ve F11 tam ekran. Tekrar açılışta pencere durumu korunur.",
        "Yerel derleme PDF ve klasör seçimi Qt üzerinden yapılır; Windows native COM seçici kaynaklı riski azaltır. Çoklu seçim ve iptal korunur.",
        "ERP PR #66 ve #67 birleşti; 221 regresyon ve 4 ek test başarılı. Gerçek cihazda saatler süren donma ve Windows COM hatası yeniden üretilmedi. Firebase Rules/Hosting, canlı veriler ve diğer uygulamaların iş mantığı değiştirilmedi.",
    ]),
    ("2.5.4", "Brüt/net ciro ve muhasebe farkları", [
        "Brüt ciro kesinti öncesi, net ciro iade ve kayıtlı kargo giderleri sonrası gösterilir. Net ciro kartında açılır kesinti dökümü; iade istatistiklerinde tekrarlı brüt ciro kaldırıldı.",
        "Önceden ödenmiş kargo tekrar açık fark oluşturmaz. Yalnız toplam tutarı bulunan eski ödeme kayıtları, gerçek net tahsilat girişi veya doğrulanmış geçmişle düzeltilebilir; tahmini kargo farkı gösterilmez.",
        "Fark kartları, ilgili siparişin tamamlanan/arşiv/iade listesindeki kesin kaydına yönlendirir.",
        "ERP PR #64: 213 regresyon testi ve 4 ek test başarılı. Canlı 20 Kasım tahsilatı ve iki cihazlı manuel doğrulama yapılmadı; Firebase Rules/Hosting ve kullanıcı verileri değişmedi.",
    ]),
    ("2.5.3", "Analitik kararlılığı ve doğrulanabilir eski ödeme tutarları", [
        "Günlük muhasebe tablosunda tarih başlığı ile bakiye sözlüğü ayrıldı; AttributeError giderildi. Takvim ay/yıl alanları ilk rapordan önce başlatılır.",
        "Eski ödeme tutarı, kayıtlı iade ve kargo değişiklikleri geriye alınarak yalnız özgün fingerprint (hash) kesin eşleşirse kurtarılır. Doğrulanamazsa gerçek önceki tutar manuel girilir; tahmin yapılmaz.",
        "Belirsiz ödeme tutarları sıfır yerine — veya kısmi toplam olarak gösterilir; HTML raporu aynı ayrımı korur.",
        "Hata kaydında gerçek satır sonları kullanılır. Tam analitik rapor, negatif iade farkı, bilinmeyen bakiye ve sipariş kartı bağlantısı regresyon testine dahil edildi.",
        "ERP PR #62 kapsam ve Windows regresyon testleri başarılı. Canlı Firebase muhasebe yazımı ve iki cihazlı manuel test yapılmadı. Firebase Rules/Hosting, kullanıcı arşivleri ve diğer uygulama iş mantığı değiştirilmedi.",
    ]),
    ("2.5.2", "Muhasebe ödeme farkları ve güvenli yeniden onay", [
        "Ödenmiş günün son onaylanan net tutarı korunur; iade ve sonradan eklenen kargo gideri negatif fark, yeni satış pozitif fark olarak ödenmemiş bakiyeye yansır.",
        "Fark oluşan günler takvimde kesikli çerçeve ve işaretle ayrılır. İade, eksik kargo ve değişen sipariş kartlarından normal sipariş detayına geçilir; HTML raporu aynı muhasebe tutarlarını kullanır.",
        "Önceki tutar bilinmeyen eski ödeme kayıtları için gerçek tutar bir defa manuel girilir; tahmini tutar kullanılmaz. Eski imzası eşleşen günler ÖDENDİ ile tutar bazlı onaya geçirilir.",
        "Güncel mali görünüm ve önceki muhasebe kaydı doğrulanarak yeniden onay verilir; eşzamanlı kayıtlar için ETag kontrolü. Mevcut Yönetici cihazlarının tümü yeni sürüme geçirilmelidir.",
        "ERP PR #60: 208 regresyon testi ve 4 ek kontrol başarılı. Canlı Firebase muhasebe yazımı ve iki cihazlı manuel test yapılmadı. Firebase Rules/Hosting, kullanıcı arşivleri ve diğer uygulama iş mantığı değiştirilmedi.",
    ]),
    ("2.5.1", "Sipariş takibinde görünür ilerleme ve kompakt filtreler", [
        "Hazır ve Koli sayaçları yanında dolu/boş nüsha hapçıkları, büyük adetlerde oransal ilerleme çubuğu.",
        "Kısmi ve tam ilerlemede kalın kesikli/düz durum çerçeveleri ve hover vurgusu; renk körü modunda sarı/camgöbeği.",
        "Aktif sipariş detayında hatırlanan Tümü / Siyah-Beyaz / Renkli tıklamalı filtreleri ve kompakt Hepsini seç düğmesi. Dar pencerede araçlar iki satıra sığar.",
        "Eski kolileme özetleriyle uyumluluk, pencereye bağlı gecikmeli yerleşim ve kaydırma zamanlayıcıları. Sipariş verileri ve iş kuralları korunur.",
        "ERP PR #58 kapsam ve Windows regresyon testleri başarılı. Fiziksel ekran ve yoğun spooling yükü manuel doğrulanmadı. Firebase Rules/Hosting ve diğer uygulama iş mantığı değişmedi.",
    ]),
    ("2.5.0", "Baskı türü filtreleri ve sipariş ekranı performansı", [
        "Sipariş detayında ve genel bakışta ⚫ SİYAH-BEYAZ / 🎨 RENKLİ belirteçleri ve daha okunabilir etiketler.",
        "Baskı türü filtreleri yerelde hatırlanır; hazırlanmayan ve kolilenmeyen filtreleriyle birlikte çalışır. Toplu ilerleme işlemleri seçili görünür baskı türleriyle sınırlıdır.",
        "Tamamlanan siparişlerde kayıt tarihi veya tamamlanma tarihi seçilebilir.",
        "Sınırlı QImage kapak önbelleği, değişmeyen kartların yeniden kullanımı, gereksiz arayüz yenilemelerinin azaltılması ve bulut güncellemelerinin birleştirilmesi. Qt kaynaklarının kapanış yaşam döngüsü düzeltildi.",
        "ERP PR #56 kapsam ve Windows regresyon testleri başarılı. Gerçek spooling yükünde stres testi yapılmadı. Firebase Rules/Hosting, kalıcı sipariş kayıtları ve diğer uygulamaların iş mantığı değiştirilmedi.",
    ]),
    ("2.4.1", "Sipariş kartları, adet sayaçları ve ZIP güvenliği", [
        "Normal sipariş ve Yerel Derlemeler düzenleyicilerinde katalog tarzı yan yana kapak kartları, sabit boyutlu SB/RNK adet sayaçları, artı/eksi ve çift tıklamayla adet girişi. Rakamlar yazı tipi ve tema metin yerleşiminden bağımsız çizilir.",
        "Katalogda renkli baskısı olmayan kitaplarda RNK seçeneği gizlenir; mevcut eski renkli satırlar korunur.",
        "Yarım baskı seçeneği sonradan değiştirildiğinde yeniden ZIP derleme: tamamlanmış arşiv doğrulanır, boş hedef dosya oluşturulmadan kaydedilir, küçük PDF'lerde zorunlu ZIP64 kaldırılır. Önceki ZIP ve PDF içerikleri korunur; yeni ZIP adı gösterilir.",
        "ERP PR #53 kapsam ve Windows regresyon testleri başarılı. Gerçek kullanıcı bilgisayarında ekran görünümü, bozuk ZIP örneği ve derleme performansı doğrulanmadı. Firebase Rules/Hosting, yerel kayıt şeması ve diğer Suite uygulamalarının iş mantığı değişmedi.",
    ]),
    ("2.4.0", "Sipariş düzenleme, sesli uyarı ve yerel yarım baskı", [
        "Personel ve Yönetici sipariş düzenleyicisinde kompakt kitap kartları, okunabilir adet kontrolleri ve anlık kitap arama önerileri; desteklenmeyen RNK seçeneği gizlenir, mevcut renkli sipariş satırları korunur.",
        "Personel için yeni bekleyen sipariş revizyonlarında ayrı sesli uyarı: Windows Türkçe TTS veya iki tonlu yedek uyarı. Mevcut yeni sipariş Ozan kayıtları korunur.",
        "Yönetici Yerel Derlemeler bölümünde dışarıdan PDF siparişi yükleme; sipariş kodu, ciro, not, SB/RNK, adet ve gerçek PDF sayfa sayısı. Dosyalar yerel arşive kopyalanır.",
        "Yerel sipariş oluşturma ve düzenlemede 'Sayfa sayısını yarım hesapla' kutusu: her kitap nüshasında (sayfa + 1) // 2 baskı yüzü üzerinden baskı ve spiral maliyeti, brüt kâr ve marj hesaplanır.",
        "Orijinal sayfa sayısı ve PDF baytları korunur. Eski siparişlerde yarım baskı varsayılan olarak kapalıdır; yeni ZIP baskı talimatında 2 sayfa/1 yüz bilgisi yer alır.",
        "ERP PR #51 kapsam ve Windows regresyon testleri başarılı. Gerçek kullanıcı bilgisayarında manuel ekran, ses ve büyük PDF testi yapılmadı. Firebase Rules/Hosting ve diğer Suite uygulamalarının iş mantığı değiştirilmedi.",
    ]),
    ("2.3.0", "Yerel Derlemeler: fason maliyeti ve brüt kâr analizi", [
        "Yerel derlemelerde ayrı SB/RNK sayfalar, otomatik fason maliyeti ve spiral tarifesi.",
        "Ciro, brüt kâr, kâr marjı ve düzenleme ekranında canlı maliyet önizlemesi.",
        "Mevcut yerel siparişler ve Firebase korunur; diğer giderler hesaba dahil değildir.",
    ]),
    ("2.2.1", "Yerel Derlemeler: kapaklı ayrıntı, düzenleme ve sade numaralandırma", [
        "Tek Yerel Derlemeler sekmesi; açık ve bitmiş gruplar içeride.",
        "Kapaklı yatay kitap şeritleri, tema düzeltmesi, sipariş ve kitap düzenleme/silme.",
        "D001 numarası ve D001.zip; mevcut yerel kayıtlar ve eski ZIP dosyaları korunur.",
    ]),
    ("2.2.0", "Yönetici yerel derleme havuzu ve fason baskı takibi", [
        "Yöneticiye özel yerel derleme siparişleri, ayrı açık ve bitmiş gruplar.",
        "Her grubun ciro, sayfa, kitap ve sipariş toplamı; fason bitiş onayı ve geri alma.",
        "Tekli/çoklu ZIP ve bağımsız D- numarası; Firebase ve genel analitik dışında.",
    ]),
    ("2.1.3", "Sipariş düzenleme, akıllı kitap arama ve kare HUD", [
        "Adet kutularında sayı görünürlüğü ve +/- hizalaması düzeltildi.",
        "Altı karakterden sonra kitap önerileri, tam kodla doğrudan ekleme.",
        "Sipariş kartları dinamik kompakt grid, üst araçlar kare vektör ikonlar.",
    ]),
    ("2.1.2", "Üst çubuk sadeleştirme ve sekme etiketi düzeltmesi", [
        "Tek Duyurular ve Güncelleme Merkezi; mükerrer düğme kaldırıldı.",
        "Üst kontroller genişletildi, bulut göstergesi daraltıldı ve kapsül düzenlendi.",
        "Bildirimler & Cihazlar sekmesindeki ampersand gösterimi düzeltildi.",
    ]),
    ("2.1.1", "Ayar kartları, cihaz paneli ve bildirim iyileştirmeleri", [
        "PDF, Excel ve görünüm kartları hizalandı; ayar sekmeleri pillbox görünümünde.",
        "Bildirimler & Cihazlar ortak ekranı: Yönetici cihaz listesi, Personel kendi cihazı.",
        "Otomatik bildirimde yalnız dört özgün Ozan anonsu rastgele; ayrı ve rastgele dinleme düğmeleri.",
        "Güncelleme denetimi üst çubuğa taşındı; eş boyutlu ikonlar ve kompakt bulut durumu.",
        "Yönetici cihaz panelinin Windows yerleşimi düzeltildi; mevcut kullanıcı verileri korunur.",
    ]),
    ("2.1.0", "Yönetici ve Personel çalışma alanı yenilemesi", [
        "Hata Merkezi toplu inceleme ve silme, arama, hata kodu ve ayrıntı görünümü.",
        "Bağlı Bilgisayarlar UID, özel ad ve güvenli pasif cihaz temizliği.",
        "İşlem günlüğü tarih ve 120 saniyelik aktivite grupları; filtre ve zaman damgaları.",
        "PDF, Excel ve görünüm tek Uygulama Ayarları sayfasında; sistem sağlığı kaldırıldı.",
        "Derleme yalnız Yönetici; geçmiş not kurtarma kaldırıldı, yeni mobil notlar korunuyor.",
        "Bulut çakışma uyarısı 14 saniye; ElevenLabs kaldırıldı, dört özgün Canva Ozan M4A anonsu eklendi.",
    ]),
    ("2.0.53", "Mobil not havuz aktarımı ve güvenli eski checkout onarımı", [
        "Mobil checkout sipariş notları masaüstü havuz siparişine ve ilk not uyarısına aktarılır.",
        "Eski sürümden notsuz kalan siparişler, kaynak checkout notu mevcutsa güvenli koşullu yazmayla kurtarılır.",
        "Mevcut sipariş notları, okunmuş veya bekleyen uyarılar ve diğer sipariş verileri değiştirilmez.",
        "Fason ZIP baskı talimatına kayıtlı sipariş notu varsa eklenir.",
        "Firebase canlı Rules/Hosting yayını yapılmaz; tüm Suite uygulamaları tek Setup içinde güncellenir.",
    ]),
    ("2.0.52", "Fason ZIP adet etiketi ve sade baskı talimatı", [
        "Siparişi Derle PDF dosyalarının başına 1 ADET, 2 ADET gibi baskı miktarı ekler.",
        "Baskı talimatı yalnız sipariş kodu, toplam sayfa sayısı ve toplam kitap sayısını içerir.",
        "Sayfa toplamında tarihsel sipariş sayfa kaydı, yoksa katalog sayfa sayısı esas alınır.",
        "Tekli veya seçili kitap ZIP'lerinde toplamlar yalnız paketteki kitaplara aittir.",
        "PDF içerikleri aynen korunur; Firebase, yerel kullanıcı kayıtları ve diğer Suite uygulamaları değişmez.",
    ]),
    ("2.0.51", "Fason sipariş ZIP'inde hızlı orijinal PDF aktarımı", [
        "Siparişi Derle PDF'leri yeniden görüntüleyip oluşturmadan ZIP'e doğrudan ekler.",
        "PDF yeniden sıkıştırması kaldırıldı; kaynak dosyalar, baskı çözünürlüğü ve görünüm birebir korunur.",
        "Rastgele PDF adı, Siyah/Renkli klasörleri, tekrar adedi ve baskı talimatı korunur.",
        "PDF içindeki orijinal metaveri ve filigranlar artık temizlenmez; yalnız dosya adı değiştirilir.",
        "Eksik belgede ZIP oluşturulmaz; Firebase, diğer Suite bileşenleri ve kullanıcı verileri değişmez.",
    ]),
    ("2.0.50", "Yerel fason sipariş derlemesi ve Analitik yazdırma", [
        "Personel/Yönetici Sipariş detayından tüm siparişi, tek kitabı veya seçili kitapları anonim ZIP'e derler.",
        "PDF sayfaları 300 DPI görüntü olarak yeniden oluşturulur; kaynak PDF metadata, gizli nesneler ve ek dosyalar taşınmaz.",
        "Siyah/Renkli klasörleri, rastgele PDF adları, tekrar adedi uyarıları ve BASKI_TALIMATI.txt içerir.",
        "Sipariş numarasıyla ZIP Windows Masaüstüne otomatik kaydedilir; önceki arşivler ezilmez.",
        "Analitik HTML raporu Masaüstüne kaydedilir ve tarayıcı yazdırma penceresi açılır.",
        "Yalnız yerel dosyalar kullanılır; Firebase ve önceki siparişler değişmez. Görsel filigranlar PDF sayfalarında kalabilir.",
    ]),
    ("2.0.49", "Banner Studio tek dışa aktarma ve arayüz sadeleştirme", [
        "Veri kaynakları ve JSON yedeği Ayarlar > Uygulama Yönetimi alanına taşındı.",
        "Tek PNG/JPG/A4 PDF dışa aktarma, kalite seçimi ve doğrudan Masaüstüne kaydetme eklendi.",
        "Dosyalar Tasarım Arşivi A-Z sırası ve arşiv adıyla numaralandırılır.",
        "Vintage Koleksiyon/Minimal Premium ve Akıllı/Dengeli Sıralar seçimleri sadeleştirildi.",
        "Kapak zoom üst sınırı %100; kitap özel etiketler sağ tıkla ve tek satır korunur.",
        "ALFACOPYCENTER logosu uygulama üstünde; kapak arşivi ve diğer uygulama verileri korunur.",
    ]),


    ("2.0.48", "FlexFlow iki vardiyaya dağıtılan tahmini üretim yükü", [
        "Gerçek tamamlanan siparişler korunurken FlexFlow'a ayrı iki çizgili 'Gerçek tamamlanma / Üretim eşdeğeri' grafiği eklendi.",
        "Kayıtlı hazırlandı/kolilendi hareketleri kendi günlerine bağlanır. Eksik hazırlama zamanı, önceki gün aktivasyon kaydı varsa mesai/kaynak kapasitesine göre iki güne tahmini paylaştırılır.",
        "Makine+işçilik referansları SB/RNK sayfa, delme, spiral ve kolileme alt sınırlarıdır; gerçek çalışan saat ölçümü değildir.",
        "Günlük yorum ve CSV/HTML raporlarında kaydedilmiş ve modellenmiş iş yükleri, dünden devreden katkı, eksik sayfalar ve kapasite uyumsuzluğu açıkça gösterilir.",
        "Sipariş durumları, Firebase/yerel veri, muhasebe, Banner Studio, mobil katalog ve Print Surveillance değiştirilmez.",
    ]),


    ("2.0.47", "Banner Studio arşiv kaydı ve Türkiye saat dilimi düzeltmesi", [
        "Tasarım Arşivi > Düzenle akışı mevcut arşiv kimliğini korur; Değişiklikleri Kaydet kopya oluşturmaz.",
        "Farklı Kaydet yeni kayıt oluşturur; aynı isimli tasarım için üzerine yazma onayı gerekir.",
        "Düzenlenmekte olan bannerın PNG/JPG indirmeleri arşiv kaydını günceller.",
        "Arşiv oluşturulma/güncellenme tarihleri Europe/Istanbul saatinde gösterilir; UTC kaynak verisi değiştirilmez.",
        "Banner Studio dışındaki Suite uygulamalarının işlevleri ve yerel veri klasörleri korunur.",
    ]),


    ("2.0.46", "FlexFlow hareketli gün filtreleri ve günlük operasyon yorumu", [
        "Son 7/14/30 gün seçimleri kaldırıldı; yalnızca kayıtlı üretim hareketi olan günler modern tarih listesinden seçilebilir.",
        "Siparişler ekranında kullanılan takvim FlexFlow'a eklendi; tek gün ve Shift+tık tarih aralığı aynı veri raporunu filtreler.",
        "En üstte seçilen günün/dönemin iş hacmi, hareket kaydı güvenilirliği, üretim ortalaması ve açık iş önceliklerini açıklayan günlük değerlendirme yer alır.",
        "Günlük/saatlik grafik ve tablolar ile CSV/HTML raporları da seçilen gün veya dönemle uyumlu çalışır.",
        "Geçmiş tarihteki açık sipariş durumu uydurulmaz; güncel kuyruk ayrıca belirtilir. Kayıt bulunmayan hareketler sıfır olarak gösterilmez.",
        "Mevcut muhasebe, Firebase, personel katalog ve sipariş akışları korunur.",
    ]),


    ("2.0.45", "FlexFlow günlük/saatlik operasyon analitiği", [
        "FlexFlow teknik dakika katsayıları yerine anlaşılır, gerçek işlem sayılarını ve üretim temposunu gösterir.",
        "Bugünkü tamamlanan sipariş, hazırlanma/kolileme nüshaları, açık sipariş ve vardiya saati başına tamamlama hızı.",
        "7/14/30 günlük üretim eğilimleri, önceki üretim günleriyle karşılaştırma ve mesaiye yetişme değerlendirmesi.",
        "Seçilen günün saatlik aktife alma/tamamlama grafiği ve kayıtlı hazırlanma/kolileme hareketleri tablosu.",
        "Olayların sunucu zaman damgaları mevcut Firebase eşitlemesinden alınır, ek ağ isteği yapılmaz; kayıt eksikleri açıkça belirtilir.",
        "CSV ve HTML günlük/saatlik üretim raporları eklendi; teknik makine varsayımları ekranda gizlidir.",
        "Normal Analitik, mevcut sipariş ekranları, iade/kargo muhasebesi ve Firebase kuralları korunur.",
    ]),


    ("2.0.44", "Onaylı Analitik tasarımı ve grafik doğrulaması", [
        "Çizgi grafikleri: QPainter yolu dolgusuz çizilir, önceki renkli üçgen/dolu alan sorunu giderildi.",
        "Sol dikey eksende ölçülü sayısal değerler geri getirildi; hover'da her veri noktasının gerçek değeri görünür.",
        "Uygulamanın genelinde çıkan Bulut bağlı tooltip'i ana pencereden kaldırılıp sadece bağlantı göstergesine bırakıldı.",
        "Platform satış gelir grafiği bir grafik kartı genişliğine sığacak şekilde küçültüldü.",
        "Grafiğin yanında seçili dönemin iade/kargo sonrası cirosu, sayfası, kitap adedi ve SB/RNK sayılarından oluşan özet kartlar eklendi.",
        "Yeni özet değerleri gerçek muhasebe verilerindendir; uydurma büyüme oranı kullanılmaz.",
        "Normal Analitik / FlexFlow, Katalog, Siparişler ve Firebase güvenlik kuralları korunur.",
    ]),


    ("2.0.43", "İnteraktif platform pasta grafiği ve sade çizgi grafikler", [
        "Normal Analitik'e satış platformlarının iade sonrası ciro payını gösteren interaktif halka grafik eklendi.",
        "Gardrops, Dolap ve diğer platformlarda yüzde/gelir tutarı hover'da; renkli açıklamalar yanda gösterilir.",
        "Çizgi grafikler dolgusuz ve yalın tutuldu; dikey eksende sabit sayılar ve tepe üstünde kalıcı değerler kaldırıldı.",
        "Her veri noktasının kendi sayısal değeri yalnızca fareyle üzerine gelindiğinde gösterilir.",
        "İade/kargo sonrası finans kartları, FlexFlow ve mevcut sipariş ekranları korunur.",
    ]),


    ("2.0.42", "Analitik hızlandırma ve görsel FlexFlow", [
        "Analitik ekranı Normal Analitik ve FlexFlow olarak iki ana sekmeye ayrıldı; popup kaldırıldı.",
        "FlexFlow tek ekranda dinamik kapasite grafikleri, kişi-saat kartları ve sipariş iş yükü tablosu gösterir.",
        "Analitik raporu yüklemesi gecikmeli/birleştirilmiş; pencere boyutu her değiştiğinde bütün grafikler yeniden oluşturulmaz.",
        "Çizgi grafiklerinde tam sol eksen, hover sayısal değerleri ve vurgulanan tepe noktaları eklendi.",
        "İade ve kayıtlı kargo giderleri sonrası nihai ciro; ödenmeyen tutar da aynı net bazdan hesaplanır.",
        "İade sebebi girişindeki beyaz zemin-beyaz yazı sorunu giderildi.",
        "Kitap başına ciro eklendi, kitap/sayfa ve SB/RNK istatistikleri birleştirildi; gereksiz alt metrikler kaldırıldı.",
    ]),

    ("2.0.41", "FlexFlow sayısal üretim kapasitesi", [
        "Yönetici Analitik ekranına FlexFlow Verimlilik görünümü eklendi.",
        "3 siyah-beyaz ve 3 renkli yazıcının gerçek hızları, tek delme cihazı ve iki çalışan hesaba katılır.",
        "Standart işçilik kişi-saatleri, baskı yükü, darboğaz ve mesai riski dakika cinsinden gösterilir.",
        "Aktif işler, havuz ve seçili dönemin tamamlanan siparişleri ayrıdır; bilinmeyen sayfa sayıları uyarılır.",
        "Personel ekranı, mevcut katalog/sipariş işlemleri, Firebase kuralları ve kullanıcı verileri değişmedi.",
    ]),

    ("2.0.40", "Banner Studio arka plan süreçleri düzeltmesi", [
        "Tarayıcıdaki son Banner Studio sekmesi kapatılınca yerel sunucu otomatik kapanır.",
        "Aynı bilgisayarda tekrar açma mevcut sunucuyu kullanır; mükerrer EXE oluşmaz.",
        "Beklenmedik tarayıcı kapanışında sahipsiz süreçler zaman aşımıyla temizlenir.",
        "Tasarım arşivi, ERP siparişleri ve Firebase verileri korunur.",
    ]),

    ("2.0.39", "Banner arşivi, iade sebebi ve performans", [
        "Tasarım Arşivi'nde Türkçe karakter uyumlu arama ve sonuç sayacı.",
        "Arşivde silme, yeniden adlandırma ve seçme işlemlerinde kaydırma konumu korunur.",
        "Yönetici iade sebebini girer, düzenler; iade kartlarının altında görünür.",
        "Firebase iade sebebi senkronizasyonu yönetici yetkisi ve sürüm çakışma kontrolüyle yapılır.",
        "Gereksiz arka plan arayüz yenilemeleri birleştirilerek uzun kullanımda takılma riski azaltıldı.",
    ]),

    ("2.0.38", "Kargo takibi ve iade yönetimi", [
        "Yönetici tamamlanan siparişlerden iade işaretler veya geri alır.",
        "İade sekmesi, iade sonrası ciro ve oranlar; kargo gideri korunur.",
        "Açık Adres ve Telafi kargo takibi; 0 TL/boş ücret bekler.",
    ]),
    ("2.0.37", "Telafi sipariş etiketi", [
        "Telafi siparişlerinin ciro alanında 0 TL yerine TELAFİ SİPARİŞ etiketi gösterilir.",
        "Personel ve Yönetici ortak sipariş kartları; muhasebe ve kargo giderleri değişmez.",
    ]),
    ("2.0.36", "Sipariş arşivi ve arayüz düzeltmeleri", [
        "Tamamlanan siparişler 20'şerli sayfalara ve son üç takvim günü / arşiv ayrımına kavuştu.",
        "Tamamlanan siparişlerde statik kart ve kapak rengi; tikler korunur.",
        "Yöneticiye açık adres kargo ücreti düzenleme; analitikte aktif ve tamamlanan giderler.",
        "Renk körlüğü paleti genişletildi; adet düğmeleri ve kitap değişikliği ipucu düzeltildi.",
    ]),
    ("2.0.35", "Renk körlüğü modu", [
        "Personel ve Yönetici ayarlarına kalıcı ve temadan bağımsız renk körlüğü modu.",
        "Kolilenen kitap ve tamamlanan siparişlerde yoğun elektrik mavisi, güçlü kenar ve hover.",
        "Okunmamış not ve güncelleme uyarılarında parlak sarı; durumlar metinle de ayrılır.",
        "Üretim özeti, sipariş işlevleri ve Firebase kuralları korunur.",
    ]),
    ("2.0.34", "Aktif sipariş üretim özeti", [
        "Aktif siparişler üstünde altı kompakt gösterge: sipariş, kitap, kalan, basılacak, kolilemeye hazır ve ciro.",
        "SB/RNK adetleri, basılacak sayfa ve kolileme ilerlemesi gösterilir.",
        "Filtrelerden bağımsız tüm aktif siparişler hesaplanır; dar ekranda iki satıra uyarlanır.",
        "Mevcut sipariş işlemleri, not sistemi ve Firebase kuralları korunur.",
    ]),
    ("2.0.33", "Not alanı ve yerel okundu onayı", [
        "Not alanının tema renkleri, yeni sipariş notu başlığı ve sade popup düzeltildi.",
        "Okundu onayı kalıcı yerel kuyruğa yazılır; bulut yanıtı beklenmez.",
        "Uyarıya basınca popup kapanır; detaya basınca onaydan sonra detay açılır.",
        "Yeşil kolileme kartları ve Firebase kuralları korunur.",
    ]),
    ("2.0.32", "Kolilenen kitapların yeşil görünümü", [
        "Tamamen kolilenen kitap kartlarına hafif şeffaf yeşil zemin, yeşil kenar ve hover eklendi.",
        "Sipariş detayları, genel bakış ve sipariş kapaklarında aynı koli durumu kullanılır.",
        "Koli geri alındığında renk normale döner; SB/RNK adet etiketleri korunur.",
        "v2.0.31 not sistemi korunur; Firebase kuralları değişmedi.",
    ]),
    ("2.0.31", "Sipariş notu ve revizyon onayı (ön izleme)", [
        "Yeni siparişlerde opsiyonel not; Yönetici için mevcut not düzenleme.",
        "Kargo, kitap/adet, sipariş türü, platform, ciro ve not değişikliklerinin karşılaştırması.",
        "Kartta ışıklı güncelleme uyarısı; Okudum, anladım onayı ve kapak hover önizlemesi.",
        "Revizyon başına bulut onayı; eski kuyruk işlemleri kontrollü.",
        "Firebase güvenlik kuralları değişmedi; v2.0.30 kararlı sürüm olarak kalır.",
    ]),
    ("2.0.30", "Stabilite ve performans optimizasyonu", [
        "v2.0.28 çalışan sürümü esas alındı; iptal edilen v2.0.29 kargo fişi dahil değildir.",
        "Güncelleme indirme blokları büyütüldü, arayüz ilerleme olayları sınırlandırıldı.",
        "Sipariş bildirim servisinde gereksiz yerel durum yazımları azaltıldı.",
        "Firebase kuralları, siparişler ve katalog değiştirilmedi.",
    ]),
    ("2.0.29", "İptal edilen kargo fişi güncellemesi", [
        "Bu sürüm üretimden çıkarıldı ve v2.0.30'a taşınmadı.",
    ]),
    ("2.0.28", "Sipariş kapaklarında sade SB/RNK etiketleri", [
        "Siyah toplam adet rozeti kaldırıldı; yalnızca SB ve RNK adetleri kapak üzerinde gösterilir.",
        "Etiketler sağ üstte yer alır; tek nüsha etiketleri korunur.",
        "Personel ve Yönetici ortak kart düzeltmesini içerir.",
        "Katalog araması, PDF eşleştirme ve Firebase verileri korunur.",
    ]),
    ("2.0.27", "Sipariş kapak etiketleri ve hassas katalog araması", [
        "Aktif sipariş ve sipariş havuzu kapaklarında toplam adet, SB ve RNK miktarları gösterilir.",
        "Tek nüsha ve küçük kapaklarda etiketler gizlenmez; dar alanda alt alta yerleşir.",
        "TUSDATA 24, 24 TUSDATA, TUS 24 gibi seri aramaları gerçek sayı ve kelimelerle eşleşir; 424 kodlu ilgisiz kitaplar çıkmaz.",
        "Personel ve Yönetici ortak düzeltmeleri içerir.",
        "PDF eşleştirme, kapak önbelleği ve Firebase verileri değiştirilmedi.",
    ]),
    ("2.0.26", "TUSDATA Konu kapakları ve boş sayfalı kitap görünürlüğü", [
        "TUSDATA Konu derslerinin PDF adındaki kelime sırası, Cilt 1/II yazımı ve işaret farklılıkları tanınır.",
        "Kitap serisi, dersi ve cilt numarası birebir doğrulanır; başka serinin kapağı atanmaz.",
        "Gerçek eşleşmeyen PDF dosyaları ayrı JSON raporunda listelenir; mevcut manuel/otomatik kapaklar korunur.",
        "Sayfa sayısı olmayan kitaplar katalogda varsayılan olarak gizlenir; Firebase'den silinmez.",
        "Personel ve Yönetici ayarları ilk açılıştan itibaren uygulanır.",
    ]),
    ("2.0.25", "DUSDATA 33 ve DENTTEST kitap kapak eşleştirmesi", [
        "DUSDATA 33 ve DENTTEST PDF adları kitap kodundan bağımsız tam adlarıyla eşleştirilir.",
        "Seri/cilt numaraları yanlış kitap kodu sayılmaz.",
        "Eski kodlu ve elle eklenen kapaklar, JPEG önbelleği ve Firebase verileri korunur.",
        "Sayfa sayısı boş kitapları katalogda gösterme ayarı eklendi; varsayılan açık.",
        "Personel ile Yönetici ortak PDF kütüphanesi ve ayarlar kodunu kullanır.",
    ]),
    ("2.0.24", "Çalışan v2.0.19 koduna güvenli geri dönüş", [
        "PDF kod eşleme, kapak görselleri ve katalog yükleme kodu v2.0.19'a geri alındı.",
        "Önceki kapak JPEG'leri manifest doğrulaması yüzünden gizlenmez.",
        "İşletim sistemindeki Excel/PDF dosyaları ve Firebase verileri silinmez.",
        "Firebase'de daha önce sıfırlanmış sayfa değerleri ayrı yedekten kurtarılmalıdır.",
        "Kurulumdan önce %LOCALAPPDATA%\\AlfaERP klasörünü yedekleyin.",
    ]),
    ("2.0.23", "Kapak görünürlüğü ve sayfa verisi kurtarma", [
        "Başarısız PDF taraması önceki kodlu JPEG kapakları gizlemez.",
        "Boş tarama eski kapak manifestini silmez.",
        "Excel/Firebase boş sayfaları, aynı kod ve ad için önceden bilinen sayfaları yerelde sıfırlamaz.",
        "Yerel sayfa kurtarma kayıtları korunur; bulut verisi kendiliğinden değiştirilmez.",
        "Excel önizlemesinde dolu ve boş sayfa sayıları gösterilir.",
    ]),
    ("2.0.22", "PDF kodları ve eşleşme raporu düzeltmesi", [
        "31-endodonti.pdf ve kitap_31.pdf gibi açık kod içeren PDF'ler tanınır.",
        "Tam kitap adları arasında yalnız güvenli yazım benzerlikleri eşleştirilir.",
        "Klasörde PDF'si olmayan katalog kitapları ile eşleşmeyen PDF dosyaları ayrı gösterilir.",
        "Aynı kodlu iki PDF varsa rastgele dosya seçilmez.",
        "Önbellek v6 ile yenilenir; yatay kapaklar -90 derece kalır.",
    ]),
    ("2.0.22", "PDF kapak görünürlüğü ve eşleşme güncellemesi", [
        "Küçük ama geçerli JPEG kapaklar katalogdan gizlenmez.",
        "Tam PDF dosya adı eşleştirmesi güvenli kapak/baskı eklerini destekler.",
        "Otomatik PDF kapak önbelleği v5'e yükseltildi; yeniden tarama gerekir.",
        "Yatay PDF kapakları -90 derece döner; manuel kapaklar korunur.",
        "Önceki Excel, Analitik PIN, hata ve cihaz temizliği revizyonları korunur.",
    ]),
    ("2.0.22", "PDF kapak taraması ve kitap eşleşmesi onarımı", [
        "Yatay ilk PDF sayfaları -90 derece döndürülür ve ters yönlü önbellek yenilenir.",
        "PRETUS 3 kitabının 402 kodu ile PDF'nin tam adı eşleşebilir.",
        "PDF adındaki seri sayıları yanlış kitap kodu olarak kullanılmaz.",
        "Belirsiz veya yinelenen PDF kaynakları raporlanır, yanlış görsel atanmaz.",
        "Eski otomatik kapaklar diskte korunur; doğrulanmamışsa katalogda kullanılmaz.",
        "Firebase Excel kitap katalog revizyonunda yerel PDF kapakları yeniden taranır.",
        "Ayarlar ekranında eksik kapak örnekleri ve yerel JSON tanı raporu bulunur.",
    ]),

    ("2.0.19", "Analitik ciro odağı ve telafi muhasebesi", [
        "Toplam, kargo sonrası, ödenen ve ödenmeyen ciro dört belirgin açıklamalı kartta toplandı.",
        "Ortalama sipariş, sayfa başı ciro ve kitap başı ortalamalar ayrı verimlilik grubuna taşındı.",
        "Telafi siparişi oluşturma ve düzenlemede ciro otomatik 0 TL; kargo gideri tamamlanırken sorulur.",
        "Eski telafi siparişindeki hatalı ciro Analitik ve HTML muhasebe toplamlarına dahil edilmez.",
        "Telafi/açık adres kargo giderleri ayrı gösterilip kargo sonrası tutardan tek kez düşülür.",
        "Yatay ilk PDF kapaklar ters yön yerine +90° döndürülür; eski otomatik kapak önbelleği yenilenir.",
        "Genel Bakış filtreleri beyaz boşluksuz kurumsal açılır liste stilini kullanır.",
    ]),
    ("2.0.18", "Sipariş görünümü, bildirim ajanı ve yatay kapaklar", [
        "Sipariş detayları ve genel bakış kitapları sayısal kitap koduna göre sıralar.",
        "Hazırlanmayanlar ve kolilenmeyenler aynı pillbox'ta ayrı filtrelenebilir.",
        "Sipariş sekmeleri kaydırılabilir, dışarı sürüklenerek ayrı pencereye alınabilir ve geri eklenebilir.",
        "Katalog başlık bandı iki satırı koruyarak kısaldı; SB/RNK sayaçları büyüdü ve aradaki çizgi kaldırıldı.",
        "Dolap uzun kodunun son dört hanesi ayrı gruba dönüştürüldü.",
        "Windows Zamanlanmış Görev ile ERP'den bağımsız Firebase sipariş bildirimi ve doğal ses seçenekleri.",
        "Yatay PDF ilk sayfası 270 derece döndürülerek kapaklara oturtulur.",
    ]),
    ("2.0.17", "Firebase kitap kodları, 0 sayfa ve Excel kurtarma", [
        "Buluttaki eski kod kaymaları Excel'deki kodlara göre, sunucu doğrulamalı olarak düzeltilir.",
        "Katalogun eski kopyası otomatik saklanır ve tam yazma doğrulanmadan revizyon artışı yapılmaz.",
        "Yeni siparişlerde kitap adı ve sayfa anlık görüntüsü Firebase'e doğru gönderilir.",
        "Eski 0 sayfa kaydı katalogda doğru sayfa biliniyorsa ekranda düzeltilir.",
        "Mobil katalog önbelleği ve sipariş sayfa toplamları katalog değişiminde güncellenir.",
        "Cloud Shell üzerinden salt-okunur fark kontrolü ve kontrollü kurtarma eklendi.",
    ]),
    ("2.0.16", "Analitik PIN açılış güvenliği", [
        "Personel ve Yönetici PIN kontrolü artık GUI iş parçacığına yönlendirilen Qt slotları ile sonuçlanır.",
        "İş parçacığı bitişinde pencereyi doğrudan sonlandırma/iş parçacığı bekleme yarışı giderildi.",
        "Analitik raporun yeniden çizimi ve boyut değişimi sırasında iç içe render korunur.",
        "Personel PIN sonrası Analitik ekranı için Windows regresyon testi eklendi.",
    ]),
    ("2.0.15", "Geçmiş notlar, Personel Excel ve temizlik araçları", [
        "Personel ve Yönetici güncelleme ekranları önceki Suite revizyonlarını çevrimdışı gösterir.",
        "Personel, yetkilendirilmiş Firebase cihazından Excel kitap kataloğu aktarabilir.",
        "Yönetici, eski pasif cihazları ve hata raporlarını onayla temizleyebilir.",
        "Mevcut siparişler, katalog kartlarının düzeni ve Suite bileşenleri korunur.",
    ]),
    ("2.0.14", "Yönetici kurulum koruması ve Cloud Shell", [
        "Yönetici bileşeni için yerel kurulum şifresi; Personel, Banner ve Print şifresiz.",
        "Firebase owner yetkisi yerel şifreden bağımsızdır ve Cloud Shell'de onaylanır.",
        "Tek Suite kurulumu, önceden seçilen bileşenler ve kullanıcı verileri korunur.",
    ]),
    ("2.0.13", "Firebase ile dört bileşenli Suite bütünleşmesi", [
        "Personel ve Yönetici Firebase RTDB, canlı SSE ve çevrimdışı kuyruk kullanır.",
        "Banner Studio ve Print Center aynı Suite Setup'a geri eklendi.",
        "Ortak Güncelleme Merkezi, SHA-256 kontrolü ve v2 Suite yayın kanalı.",
        "Gardrops satışına girilen ciroyu %100 koruyan düzeltme.",
        "Eski bulut bağımlılıkları, yinelenen kurulumlar ve geçiş araçları temizlendi.",
    ]),
    ("2.0.12", "Banner Studio özel fiyat etiketi", [
        "Kitap kapağındaki fiyat farkı yazısının punto ayarı düzeltildi.",
        "Gerektiğinde iki satırlı etiket ve taşma önleyici yerleşim kullanılır.",
    ]),
    ("2.0.11", "Banner Studio kapak eşleştirme", [
        "Kapak dosyasının kitap kodu eşleşiyorsa farklı başlık nedeniyle reddedilmesi düzeltildi.",
        "Cerrahi/Radyoloji gibi kısaltılmış isimler ve kapak arşivi korunur.",
    ]),
    ("2.0.10", "Banner Studio döndürme, alt grup ve setler", [
        "Yatay kapaklar 270° çevrilerek orantısı korunur.",
        "YDUS, DUSDATA 1+2, ÇTS/TTS gruplarında doğru Excel etiketlerine göre arama.",
        "Arşivdeki tasarım açıldığında kodlar güncel katalogla eşleştirilir.",
    ]),
    ("2.0.9", "Banner Studio Excel veri yenileme", [
        "Kitap adı ve kodu varsa sayfa sayısı boş olan satırlar da kabul edilir.",
        "Yeni Excel eskisinin yerine geçer; tasarım ve kapak arşivi silinmez.",
    ]),
    ("2.0.8", "Banner Studio Excel şablonu doğrulama", [
        "Boş yer tutucular ve mükerrer kitap kodları için veri kontrolleri.",
        "Hatalı içe aktarma mevcut afiş arşivini değiştirmez.",
    ]),
    ("1.1.2", "Firebase ilk iyileştirmeler", [
        "Çevrimdışı yeniden açılış için doğrulanmış çalışma alanı işareti.",
        "Başlangıç kontrolleri, hızlı bağlantı kurtarma ve korunan işlem kuyruğu.",
    ]),
    ("1.1.1", "Güncelleme Merkezi güvenilirliği", [
        "Güncelleme sırasında gerçek ERP penceresinin güvenli kapanışı.",
        "Bekleyen işlemlerle güncellemeyi durdurma ve yeniden başlatma düzeltmeleri.",
    ]),
    ("1.1.0", "Envanter, eşitleme ve duyurular", [
        "Yönetici satış iptali: stok partilerine güvenli geri alma ve satış arşivi.",
        "Siparişlerde çakışma kurtarma, Hata Bildir, Duyurular ve günlük sürüm kontrolü.",
    ]),
    ("1.0.0", "Firebase ERP ilk birleşik Windows sürümü", [
        "Personel/Yönetici seçimi, Firebase RTDB ortak sipariş havuzu, hata merkezi.",
        "SHA-256 doğrulamalı GitHub güncellemesi ve owner cihaz yetkisi.",
    ]),
]


def release_history_markdown(installed=None):
    """Full offline version log; retains previous v1/v2 releases."""
    lines=["# ALFACOPYCENTER Suite · Sürüm geçmişi",
           "Kurulu sürüm: **v"+str(installed or "bilinmiyor")+"**",
           ""]
    for number,title,items in _RELEASES:
        lines.extend(("## v"+number+" — "+title,""))
        lines.extend("- "+item for item in items)
        lines.append("")
    lines.append("Daha eski ve ayrıntılı sürüm kayıtları: "
                 "https://github.com/alarslan12/alfa-erp/releases")
    return "\n".join(lines)
