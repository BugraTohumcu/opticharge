# Rapor taslağı: §2 Veri ve §3 Ağ modeli

_§2 son hali (Mustafa + Cumhur, 18 Aralık 2026). Sayılar T1 graph'ından (17 Aralık, `travel_time` ağırlıklı SCC) hesaplandı._

## 2. Veri

Çalışmada üç dış kaynak kullanıldı: yol ağı ve POI'ler için OpenStreetMap, mevcut şarj istasyonları için EPDK, nüfus için Meta'nın yüksek çözünürlüklü nüfus haritası. Ham dosyaların adında indirme tarihi bulunur. Bütün metrik işlemler (buffer, mesafe, kırpma) EPSG:32635 (UTM 35N) ile yapıldı, dosyalarda EPSG:4326 ile saklandı.

| Veri | Kaynak | Tarih | Lisans | Dosya |
|---|---|---|---|---|
| Yol ağı | OpenStreetMap, OSMnx 2.x | 17 Aralık 2026 | ODbL 1.0 | `processed/graph.graphml` |
| POI | OpenStreetMap, OSMnx 2.x | 15 Aralık 2026 | ODbL 1.0 | `raw/pois_20261215.geojson` |
| Şarj istasyonları | EPDK şarj istasyonları servisi | 15 ve 18 Aralık 2026 | EPDK | `processed/stations.csv` |
| Nüfus | Meta Data for Good, HRSL Türkiye (HDX) | 2020 tahmini | CC BY 4.0 | `raw/bandirma_pop_meta_2020_ilce.csv` |
| Nüfus sağlaması | TÜİK ADNKS | 31 Aralık 2025 | | |

### 2.1 Yol ağı (OpenStreetMap)

Yol ağı OSMnx ile "Bandırma, Balıkesir, Türkiye" sınırı için `network_type="drive"` olarak indirildi, yani sadece araçla girilebilen yollar alındı. Her kenara OSM'deki hız (yoksa yol tipine göre tahmin) ve buradan geçiş süresi (`travel_time`, saniye) eklendi. Graph'ın yapısı, bileşenleri ve metrikleri §3'te anlatılıyor.

### 2.2 İlgi noktaları (POI)

POI'ler OSM'den beş kategoride toplandı. Kategoriler, şarjın 30–60 dakika sürmesi göz önüne alınarak insanların aracını uzun süre park ettiği yerlerden seçildi. Ağırlıklar bu kalma süresine göre verildi ve skorda kullanılır (§4).

| Kategori | OSM etiketi | Ağırlık | Gerekçe | Sayı |
|---|---|---|---|---|
| Otopark | `amenity=parking` | 3 | Araç saatlerce park halinde | 262 |
| AVM / market | `shop=supermarket`, `shop=mall` | 3 | Uzun kalınıyor | 141 |
| Okul | `amenity=school` | 1 | Veli aracı bırakıp çıkıyor | 106 |
| Benzinlik | `amenity=fuel` | 2 | Araç sahipleri zaten geliyor, ama kısa duruyor | 31 |
| Hastane | `amenity=hospital` | 2 | Ziyaretçi ve çalışan uzun kalıyor, acil gelen şarjı düşünmüyor | 6 |
| **Toplam** | | | | **546** |

Her kategori ayrı bir `features_from_place` sorgusuyla çekildi. OSM'de bir yer nokta (node, 197 kayıt), alan (way, 345) ya da çok parçalı alan (relation, 4) olarak işaretlenmiş olabilir. Alanlar noktaya çevrildi. Bunun için centroid yerine `representative_point` kullanıldı, çünkü L biçimli bir otoparkın centroid'i otoparkın dışına düşebilir, `representative_point` ise her zaman alanın içinde kalır. Aynı OSM nesnesi aynı kategoride iki kez gelirse tek kayıt tutuldu. 546 POI'nin 544'ü yol ağının kapsadığı alanın (node'ların dışbükey zarfı + 300 m) içindedir.

Hastane sayısı düşüktür (6). Planda hastane hiç çıkmazsa `amenity=clinic` etiketinin eklenmesi öngörülüyordu. 6 kayıt geldiği için etiket listesi değiştirilmedi.

### 2.3 Mevcut şarj istasyonları (EPDK)

**Servis.** EPDK'nın açık REST servisi `https://apigateway.epdk.gov.tr/sarjIstasyonlari` kullanıldı. İstek `GET` ile ve JSON gövdeyle yapılır. Gövde `{}` verilirse Türkiye'deki bütün istasyonlar döner. Token istenmez. Servisin il veya ilçe filtresi yoktur, bu yüzden bütün kayıtlar çekilip yerelde filtrelendi. Parametresiz sorgu saatte bir kez yapılabildiği için ham cevap dosyaya kaydedildi ve sonraki bütün çalıştırmalar bu dosyayı kullandı. (Kullanıcı adı ve şifre isteyen `lisansws.epdk.gov.tr` servisi sadece lisanslı işletmeciler içindir, kullanılmadı.)

Her kayıttan şu alanlar alındı: istasyon numarası, adı, işletmeci, hizmet şekli (halka açık / özel), adres, enlem, boylam ve soket listesi (tip, tür, güç). Soketlerden istasyonun soket sayısı, en yüksek gücü (kW) ve DC soketi olup olmadığı çıkarıldı.

**Bandırma'ya indirgeme.** 15 Aralık 2026 snapshot'ında Türkiye genelinde 17.394 kayıt vardır. Adresinde "Bandırma / Balıkesir" geçen kayıtlar alındı (büyük/küçük harf ve noktalı/noktasız i farkına duyarsız). Bu, "Bandırma Caddesi" gibi başka ilçelerdeki adresleri dışarıda bırakır ve 24 kayıt bırakır. Sonra noktanın Bandırma ilçe poligonunun içinde olup olmadığına bakıldı. ŞRJ/9124'ün (Yücel Et) adresi Bandırma'dır, ama koordinatı Balıkesir merkezindedir (39,708, 27,969). Kayıttaki koordinat hatalı olduğu için dışlandı. Kalan 23 kaydın 22'si halka açık, 1'i özeldir.

**Node'a bağlama.** Her istasyon en yakın yol node'una bağlandı. Bir istasyonun tutulup tutulmayacağına node'a değil **yola** olan uzaklığa bakıldı: en yakın yol kenarına 300 m'den uzak olanlar dışlandı (`SNAP_MAX_M`). Sebebi şu: node'lar kavşaklardır ve şehirlerarası yollarda kavşaklar seyrektir. Node'a uzaklık kullanılsaydı yolun hemen kenarındaki istasyonlar da atılırdı. Örneğin Toyota Plaza Altan (ŞRJ/6633) yola 24 m, ama en yakın kavşağa 811 m uzaktadır. Node'a uzaklıkla 300 m kuralı 22 halka açık kayıttan 5'ini atıp 15 tekil node bırakıyordu. Yola uzaklıkla yalnızca BANÜ Merkezi Derslik (ŞRJ/22253) düşer: kampüs içindedir, kampüs yolları sürüş ağında yoktur ve yola 442 m uzaktadır. Bu kaydın node'u, kampüsteki diğer iki istasyonun node'uyla aynıdır. Bu yüzden tekil node sayısı değişmez.

| Adım | Kayıt |
|---|---|
| Türkiye geneli (15 Aralık) | 17.394 |
| Adres süzgeci (Bandırma / Balıkesir) | 24 |
| İlçe poligonu içi | 23 |
| Halka açık | 22 |
| Yola ≤ 300 m (halka açık) | 21 |
| Tekil node (halka açık) | 18 |

Yola yakın ama node'a 300 m'den uzak olduğu için node kuralında atılacak, yol kuralında tutulan kayıtlar:

| İstasyon | Yola (m) | Node'a (m) |
|---|---|---|
| ŞRJ/6633 Toyota Plaza Altan | 24 | 811 |
| ŞRJ/19632 Lukoil Bandırma | 33 | 301 |
| ŞRJ/20522 Astorşarj Bandırma Akaryakıt | 51 | 329 |
| ŞRJ/22254 BANÜ Spor Salonu | 272 | 359 |

Birden fazla istasyon aynı node'a düşebilir. BANÜ Rektörlük ile BANÜ ATM aynı node'dadır, Liman AVM'deki iki kayıt da öyle. Lukoil Bandırma ile Astorşarj Akaryakıt da aynı node'dadır. Modellerde bir node'da istasyon ya vardır ya yoktur, bu yüzden mevcut durum **18 tekil node** ile temsil edilir ve Senaryo A'da p = 18 alınır. Özel istasyon (ŞRJ/4808) `stations.csv`'de durur, ama modellere girmez.

**Snapshot tarihi.** `stations.csv` 18 Aralık 2026 snapshot'ıyla yeniden üretildi (Türkiye geneli 17.406 kayıt). Bandırma'daki sayılar 15 Aralık'la aynıdır (24 → 23 → 22). Önceki `stations.csv`'de bulunan 18 kayıt bütün alanlarıyla aynıdır.

### 2.4 Nüfus

**Kaynak.** Planda WorldPop'un 100 m'lik Türkiye haritası öngörülmüştü. WorldPop'un dosya sunucusuna erişilemediği için yerine Meta Data for Good'un High Resolution Population Density Maps (HRSL) Türkiye 2020 verisi kullanıldı (HDX üzerinden, CC BY 4.0). Bu veri her biri yaklaşık 30 m × 30 m (1 açı saniyesi) olan karelerde tahmini kişi sayısını verir, yani WorldPop'tan daha incedir. Veri nokta tablosu olarak geldi (enlem, boylam, kişi). Bandırma ilçe poligonuyla kesilen dosyada 33.547 nokta ve 155.462 kişi vardır.

**Yol ağına göre kırpma.** Yol ağının uzağındaki nüfus, kenardaki node'lara yazılıp onları olduğundan kalabalık göstermesin diye node'ların dışbükey zarfının 300 m dışında kalan noktalar atıldı. Kalan: 32.623 nokta, 152.955 kişi.

**İki ayrı nüfus değişkeni.**
- `population`: node'un 300 m çevresindeki toplam nüfus. Sadece skorda kullanılır. Daireler üst üste bindiği için aynı kişi birkaç node'da sayılır. Node başına ortalama 804 kişi, en çok 1.585 kişidir.
- `demand_pop`: her nüfus noktası en yakın **tek** node'a atanır. Böylece her kişi bir kez sayılır ve toplam, kırpılmış nüfusa eşit çıkar (152.955). P-Median ve MCLP bunu talep olarak kullanır. Node başına ortalama 57 kişidir.

`population` optimizasyonda kullanılsaydı Bandırma'nın nüfusu birkaç kat çıkardı; iki değişkenin ayrı tutulmasının sebebi budur.

**TÜİK ile sağlama.** TÜİK Adrese Dayalı Nüfus Kayıt Sistemi'ne (ADNKS) göre Bandırma ilçesinin 31 Aralık 2025 nüfusu 169.476'dır (sonuçlar 9 Şubat 2026'da yayımlandı). `demand_pop` toplamı (152.955) bunun %90'ıdır. Farkın iki sebebi vardır: Meta verisi 2020 tahminidir ve yol ağının çevresi dışındaki noktalar atılmıştır. Nüfus TÜİK'e göre ölçeklenmedi. Bütün node'lar aynı katsayıyla çarpılacağı için ölçekleme seçilen yerleri değiştirmezdi; sadece kapsanan kişi sayıları büyürdü. Kapsama yüzde olarak verildiği için bu fark sonuçları etkilemez.

### 2.5 Veriyle ilgili kısıtlar

- **OSM eksik olabilir.** Özellikle küçük otoparklar ve marketler işaretlenmemiş olabilir. Eksik POI, bulunduğu node'un skorunu düşürür.
- **EPDK kayıtlarında hata var.** Bandırma'da bir kaydın koordinatı yanlıştır (ŞRJ/9124). Diğer kayıtların koordinatları ancak node'a bağlanabildikleri ölçüde kontrol edilebildi.
- **Nüfus 2020 tahminidir** ve yerleşik nüfusu gösterir. Talep, elektrikli araç sahibi sayısını değil yerleşik nüfusu temsil eder. Mahalle bazında elektrikli araç verisi yoktur.
- **Hız verisi** OSM'de yazan ya da yol tipine göre tahmin edilen hızlardır; trafik ve yoğun saat hesaba katılmadı.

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

Tam listeler `outputs/metrics/` altındadır; figürler Erdem'dedir.

## Kaynak kodu
`src/opticharge/analysis/network_metrics.py`, `data_sources/{pois,epdk,population}.py`; testler `test/`.
