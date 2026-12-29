# ALFACOPYCENTER Suite v2.6.4 — Yerel siparişler ve fasoncu tarifeleri

- Yerel siparişte arşiv kitapları ve dış PDF’ler birlikte eklenebilir. Dış PDF kapakları ilk sayfadan hazırlanır.
- Kitap özelliklerinden tek yönlü baskı, yarım hesap, spiralsiz üretim ve kitap notu seçilebilir. Tümü spiralsiz seçeneği tüm kitapların spiral bedelini kaldırır.
- Fasoncu tarifesinde sayfa ve spiral ücretleri doğrudan yazılabilir. Ayrı azaltma ve artırma düğmeleri ile manuel sayfa aralıkları kullanılabilir.
- ZIP durumu ayrı sütunda gösterilir. Kitaba özel talimatlar BASKI_TALIMATI.txt içinde ilgili PDF ile eşleştirilir.
- Numarası değişen yerel kitaplar benzersiz ad eşleşmesiyle bulunur. Belirsiz eşleşmede ZIP oluşturma durur.
- Seçili ERP düğmelerine fareyle üzerine gelme stili ve yerel kapak/ZIP durum kontrolleri eklendi.

Tek yönlü baskı PDF’yi değiştirmez. Fasoncuya ZIP içinde yazılı talimat iletilir. Eski paketler korunur; özellikleri değiştirilen işler için yeni ZIP derleyin.

PR #98 üretime birleştirildi; #92 değişiklikleri #98 içinde yer alır. Çakışmalı Banner PR #78/#82 ve bağımsız PDF araçları #93 bu pakete dahil değildir. Firebase Rules, Hosting ve mevcut kullanıcı verileri değiştirilmez.

Kurulum dosyası: `ALFACOPYCENTER_Suite_Setup_V2_6_4.exe`. Dosya bütünlüğü `SHA256SUMS.txt` ile doğrulanabilir.
