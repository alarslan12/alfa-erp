# ALFACOPYCENTER Suite v2.6.3 — Banner Studio arşiv konumu, güncel önizleme ve render performansı

## Banner Studio Pro

- Arşiv açılıp kapatıldığında son seçilen ilan, kaydırma konumu, arama filtresi ve yüklenen kart sayısı korunur.
- İlan kaydedildiğinde yeni önizleme revizyonu oluşturulur; arşivdeki değişen kart güncel görseli gösterir.
- Dosya parmak izli sınırlı kapak ve küçük JPEG önbellekleri, ETag doğrulaması ve değişen manifestlerin okunması gereksiz işlemleri azaltır.
- PNG kayıpsız sıkıştırma hızlandırıldı; PNG/JPEG dışa aktarmada çift kodlama kaldırıldı. Çıktı çözünürlüğü korunur.
- Yerel arşiv, kapaklar, taslaklar, Firebase RTDB ve diğer Suite uygulamalarının iş mantığı korunur.

## Doğrulama ve dağıtım

- Kaynak: Banner PR #96, üretim dalı `firebase-rtdb-final`, commit `9a6bcb18714089faf7e84eafffc315fcc6fb67e9`.
- 23 yerel Python/Node regresyon testi, PR kapsam kontrolü ve Windows regresyon testleri başarılı. 140 kayıtlı DOM modeli ve 120 manifest senaryosu doğrulandı.
- Sentetik 12 adet 2200×3200 JPEG ile soğuk render 3,225 s, sıcak render 0,042/0,034 s ölçüldü. Gerçek kullanıcı bilgisayarında veya canlı Chrome arayüzünde performans/kabul testi yapılmadı.
- Açık #78, #82, #92 ve #93 PR'ları henüz birleşmedi; bu yayın onları içermez.
- Ortak Inno Setup AppId, mevcut kurulum yolu ve dört program korunur. Firebase Rules/Hosting, arşiv şeması ve kullanıcı kayıtlarına müdahale edilmez.

Kurulum: `ALFACOPYCENTER_Suite_Setup_V2_6_3.exe`

Yayından sonra dosya SHA-256 değeri `SHA256SUMS.txt` ile karşılaştırılabilir.
