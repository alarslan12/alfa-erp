# ALFACOPYCENTER Suite v2.6.0 — Fasoncu tarifeleri ve sipariş takibi

- Yerel derlemede kapaklı sipariş kartları, fasoncu ataması ve her fasoncuya ayrı sekme eklendi. Toplu ZIP dosyaları masaüstünde fasoncu adına göre ayrılır.
- SB ve renkli sayfa fiyatları, dört spiral ücreti ve ilk üç aralığın son sayfası fasoncuya özel kaydedilir. Yarım baskıda kitap başına baskı yüzü sayısı kullanılır. Bitmiş işler önceki tarifesini korur.
- Ana siparişte ve yerel derlemede kod veya adres ile pozitif ciro kontrol edilir. Telafi siparişleri sıfır ciroyla kaydedilebilir. Başarısız kayıtta sepet korunur.
- Sipariş takibinde Hazırla ve Kolile ayrı düğme gruplarına taşındı. Filtre değişince seçim temizlenir. Kolilenmiş bir seçimde hazırlamayı geri almadan önce onay istenir.
- Dar ekranlarda takip araçları satırlara ayrılır. Katalogda sütun sayısı ve sayfa geçişlerinde boşluklar düzeltildi.

## Kullanım

Yönetici uygulamasında **Yerel Derlemeler → + Fasoncu** ile bir tarife oluşturun. Mevcut bir tarifeyi değiştirmek için fasoncu sekmesini açıp **Tarifeyi düzenle** düğmesine basın. Örneğin 250, 350 ve 500 girildiğinde aralıklar 1–250, 251–350, 351–500 ve 501+ olur. Eski tarife sınırları 300, 400 ve 499 olarak okunur. Havuza geri alınan işte güncel tarife kullanılır.

Takipte önce baskı filtresini seçin, ardından kitapları tek tek veya **Hepsini seç** ile işaretleyin. **Kolile** düğmesi seçilen tüm baskılar hazır olduğunda etkinleşir.

## Kurulum

Windows kurulumu için `ALFACOPYCENTER_Suite_Setup_V2_6_0.exe` dosyasını kullanın. Mevcut kurulum kimliği ve kullanıcı veri yolları korunur. Yerel derlemeler ilgili bilgisayarda kalır. Eski siparişler Atanmadı grubunda görünür.
