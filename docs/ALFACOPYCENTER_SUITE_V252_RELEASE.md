# ALFACOPYCENTER Suite v2.5.2

03.12.2026

## Muhasebe ödeme farkları ve güvenli yeniden onay

- Ödenmiş günün son onaylanan net tutarı korunur; iade ve sonradan eklenen kargo gideri negatif fark, yeni satış pozitif fark olarak ödenmemiş bakiyeye yansır.
- Fark oluşan günler takvimde kesikli çerçeve ve işaretle ayrılır. İade, eksik kargo ve değişen sipariş kartlarından normal sipariş detayına geçilir; HTML raporu aynı muhasebe tutarlarını kullanır.
- Önceki tutar bilinmeyen eski ödeme kayıtları için gerçek tutar bir defa manuel girilir; tahmini tutar kullanılmaz. Eski imzası eşleşen günler ÖDENDİ ile tutar bazlı onaya geçirilir.
- Güncel mali görünüm ve önceki muhasebe kaydı doğrulanarak yeniden onay verilir; eşzamanlı kayıtlar için ETag kontrolü. Mevcut Yönetici cihazlarının tümü yeni sürüme geçirilmelidir.
- ERP PR #60: 208 regresyon testi ve 4 ek kontrol başarılı. Canlı Firebase muhasebe yazımı ve iki cihazlı manuel test yapılmadı. Firebase Rules/Hosting, kullanıcı arşivleri ve diğer uygulama iş mantığı değiştirilmedi.

## Kurulum ve veri koruma

Tek Windows Setup: ALFACOPYCENTER_Suite_Setup_V2_5_2.exe. Mevcut AppId, kurulum yolu ve kullanıcı arşivleri korunur. Eski Yönetici sürümleriyle muhasebe onayı vermeyin; tüm Yönetici cihazlarını güncelleyin.

ERP kaynak PR: https://github.com/alarslan12/alfa-erp/pull/60
