# Rapor taslağı: §2 Veri ve §3 Ağ modeli

_Taslak. `[BEKLİYOR]` işaretli yerler gerçek veri gelince doldurulur. Sayılar 15 Aralık 2026 snapshot'ından ve geçici graph'tan (T1 öncesi, travel_time ağırlıklı SCC) hesaplandı; İnanç'ın T1 çıktısıyla yeniden koşulup doğrulanmalı._

## 2. Veri

### 2.1 Yol ağı ve POI (OpenStreetMap)
Yol ağı `osmnx` ile "Bandırma, Balıkesir, Türkiye" için `network_type="drive"` olarak alındı. POI'ler beş kategoride toplandı: AVM/market (`shop=supermarket|mall`), otopark (`amenity=parking`), hastane, benzinlik, okul. Alan nesneleri (poligon) EPSG:32635'te `representative_point` ile noktaya çevrildi. Toplam 546 POI: otopark 262, AVM/market 141, okul 106, benzinlik 31, hastane 6 (15 Aralık 2026 sorgusu).

### 2.2 Mevcut şarj istasyonları (EPDK)
Kaynak: EPDK açık REST servisi `https://apigateway.epdk.gov.tr/sarjIstasyonlari` (GET, JSON gövde `{}`, token yok). Parametresiz sorgu saatte bir kez yapılabildiği için 15 Aralık 2026'da tek seferde alınan ham yanıt (17.394 kayıt) saklandı ve tüm analizler bu snapshot üzerinden yapıldı.

Bandırma'ya indirgeme: adreste "Bandırma / Balıkesir" geçen 24 kayıt kaldı. Bunlardan ŞRJ/9124'ün adresi Bandırma, koordinatı Balıkesir merkezinde (39.708, 27.969) olduğu için ilçe poligonu dışında kalıp dışlandı. Kalan 23 kaydın 22'si halka açık, 1'i özel. Halka açık istasyonlar en yakın yol node'una bağlandı; node'a 300 m'den uzak olanlar dışlandı (`SNAP_MAX_M`).

| Adım | Kayıt |
|---|---|
| Türkiye geneli | 17.394 |
| Adres süzgeci (Bandırma / Balıkesir) | 24 |
| İlçe poligonu içi | 23 |
| Halka açık | 22 |
| Yol node'una ≤ 300 m | 17 |
| Tekil node | 15 |

> **Not (ekip kararı gerek):** Plan ~20 tekil node bekliyordu; geçici graph ile 15 çıktı. Beş halka açık kayıt 300 m'den uzak (ŞRJ/22253: 573 m, 22254: 359 m, 6633: 811 m, 19632: 301 m, 20522: 329 m). Senaryo A'da p = 15 olur ya da `SNAP_MAX_M` 850 m'ye çıkarılır. T1'in kesin graph'ıyla yeniden kontrol edilecek.

### 2.3 Nüfus (Meta, High Resolution Population Density Maps)
Kaynak: Meta Data for Good, High Resolution Population Density Maps, Türkiye 2020, HDX (CC BY 4.0). Plandaki WorldPop'un dosya sunucusuna erişilemediği için bu kaynak kullanıldı. Veri, Türkiye'yi yaklaşık 30 m'lik karelere bölüp her karedeki tahmini kişi sayısını verir. Bandırma için kesilen dosya (`bandirma_pop_meta_2020.csv`: lat, lon, population) 31.994 nokta ve 143.375 kişi içerir.

Yol ağının dışındaki nüfusun kenardaki düğümlere yazılmaması için düğümlerin dışbükey zarfı + 300 m dışında kalan noktalar atıldı (EPSG:32635). Kalan: 26.788 nokta, 130.939 kişi.

İki ayrı nüfus değişkeni vardır: `population` (düğüm çevresindeki 300 m içindeki toplam, sadece skorda; daireler çakıştığı için aynı kişi birkaç düğümde sayılır) ve `demand_pop` (her nokta en yakın tek düğüme atanır, toplamı kırpılmış noktaların toplamına eşittir: 130.939; optimizasyonda talep olarak kullanılır).

Sağlama: TÜİK ADNKS 2025 Bandırma ilçe nüfusu 169.476'dır (basın aktarımı). `demand_pop` toplamı (130.939) bunun %77'sidir. Farkın bir nedeni verinin 2020 tahmini olmasıdır; bir diğeri kullanılan CSV'nin kesim kutusunun (boylam 27,80–28,15; enlem 40,25–40,42) ilçenin tamamını (27,62–28,24; 40,10–40,40) kapsamamasıdır. Aynı kaynak ilçe poligonuyla kesildiğinde ilçe içi toplam 155.462, `demand_pop` 152.955 çıkar (%90). `[KARAR BEKLİYOR: hangi kesim kullanılacak]`

## 3. Ağ modeli ve temel metrikler

Ağ yönlü, ağırlıklı (`travel_time`, saniye) ve homojen bir graph'tır: düğümler kavşaklar, kenarlar yol parçalarıdır, kenar süresi uzunluk / hız (OSM'de hız yoksa yol tipine göre tahmin). Düğüm bir temsilci noktadır: "bu kavşağın yakınına istasyon" anlamına gelir.

### 3.1 Bağlantılı bileşenler
Ham graph 2.719 düğüm ve 7.111 kenardan oluşur. Zayıf bağlantılı bileşen sayısı 1, güçlü bağlantılı bileşen sayısı 13. En büyük güçlü bağlantılı bileşen (SCC) 2.706 düğüm (%99,5) ve 7.090 kenar içerir. Girilip çıkılamayan 13 düğüm hesaplardan atıldı.

### 3.2 En kısa yol
SCC'de 7.319.730 yönlü düğüm çifti için `travel_time` ağırlıklı en kısa yol: ortalama 995 s (≈16,6 dk), çap (en uzun) 4.107 s (≈68 dk). Ortalama en kısa mesafe 16,5 km. İlçe sınırı kırsal yolları da kapsadığı için bu değerler kent içi yolculuktan uzundur.

### 3.3 Derece dağılımı ve centrality
**Toplam derece dağılımı** (giren + çıkan, SCC, 2.706 düğüm):

| Derece | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|
| Düğüm | 290 | 312 | 256 | 67 | 1.469 | 14 | 293 | 1 | 4 |

En sık derece 6'dır (iki yönlü üç yol, yani T kavşağı). En yüksek derece 10'dur.

**Betweenness** (travel_time ağırlıklı), ilk 5:

| Sıra | Değer | Yakın yollar |
|---|---|---|
| 1 | 0,309 | Doğruca Yolu, Bandırma-Balıkesir Karayolu Cd., Ömerli Yolu |
| 2 | 0,258 | Doğruca Yolu, Bandırma-Balıkesir Karayolu Cd. |
| 3 | 0,218 | Gönen Karayolu Cd., Erdek Cd. |
| 4 | 0,213 | Atatürk Cd., Nato Cd. |
| 5 | 0,213 | Nato Cd., Atatürk Cd. |

Betweenness ana giriş-çıkış akslarında (Balıkesir, Gönen, Erdek yolları ve Atatürk Cd.) yoğunlaşır.

**Closeness** (gelen yön, travel_time), ilk 5: ilk dördü Bandırma Kavşağı ve bağlanan yollar (Korozman Cd., Atatürk Cd.), beşinci Korozman Cd. üzerindedir.

Tam listeler `outputs/metrics/` altındadır; figürler Erdem'dedir. Bu değerler geçici graph'tandır, T1 gelince yenilenecek.

## Kaynak kodu
`src/opticharge/analysis/network_metrics.py`, `data_sources/{pois,epdk,population}.py`; testler `test/`.
