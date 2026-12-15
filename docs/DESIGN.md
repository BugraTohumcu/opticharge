# OptiCharge: Tasarım Kararları

_Son güncelleme: 2026-12-15 · Teslim: **2026-12-23 Çarşamba** · Uygulama planı: [PLAN.md](PLAN.md)_

## Amaç

Bandırma'nın yol ağını yönlü ve ağırlıklı bir graph olarak modelleyip SNA metrikleri, yakındaki POI'ler ve nüfusla her kavşağa bir "uygunluk skoru" vermek. Ardından P-Median, MCLP ve LSCP ile istasyon yerlerini seçmek.

- **Senaryo A:** Mevcut istasyonlar yok sayılır. Sıfırdan p istasyon seçilir ve sonuç gerçek EPDK istasyonlarıyla karşılaştırılır.
- **Senaryo B:** Mevcut istasyonlar sabit açık tutulur ve +k yeni istasyon önerilir.

## Hedefler / hedef olmayanlar / başarısızlık sayılacaklar

- **Hedef:** Proposal'daki Section 6 metriklerinin hepsi (degree, closeness, betweenness, degree distribution, connected components, shortest path), iki senaryo, gerekçeli ağırlıklar, sensitivity analysis, rapor, sunum ve tekrar çalıştırılabilir kod.
- **Hedef değil:** ML, gerçek zamanlı trafik, EV sahipliğine göre talep tahmini, istasyon kapasitesi ve maliyet modeli.
- **Başarısızlık sayılır (çalışsa bile):**
  - Centrality'lerin ağırlıksız kalması.
  - Adayların şehir merkezinde kümelenmesi.
  - Sonuçların tekrar üretilememesi (veri snapshot'ı yoksa).
  - MCLP'nin raporda yanlış tanımlanması.
  - Nüfusun iki kez sayılıp kapsama yüzdesinin %100'ü aşması.

## Kısıtlar

- 5 kişi paralel çalışacak. Aradaki arayüz dosya sözleşmeleri (PLAN.md §2).
- Kod `BugraTohumcu/opticharge`'da dallar ve `main`'e pull request'lerle paylaşılır; `main`'e doğrudan push yapılmaz.
- EPDK `sarjIstasyonlari` servisi parametresiz sorguya **saatte 1 kez** izin veriyor. 2026-12-15 snapshot'ı alındı: `data/raw/epdk_sarj_istasyonlari_20261215.json` (17.394 kayıt).

## Yaklaşımlar

| Yaklaşım | Artı | Eksi |
|---|---|---|
| **A. Dosya sözleşmeli modüler pipeline** (her adım CSV/GeoJSON yazar, `scripts/run_pipeline.py` sırayla çalıştırır) | 5 kişi paralel çalışır, her adım ayrı test edilir ve tekrar koşulur | Başta şemaları sabitlemek gerekir |
| B. Tek ortak notebook | En hızlı başlangıç | 5 kişi aynı dosyada çakışır, test edilemez |
| C. Herkes kendi notebook'unda, dosyalar elle aktarılır | Bağımsız | Entegrasyon son güne kalır, sürüm karmaşası |

**Seçilen: A.** Notebook'lar sadece keşif ve grafik denemesi için kullanılır. Mevcut repo zaten `src/opticharge/<modül>` düzeninde.

## Kararlar

Bu tablodaki kararlar handoff'tan ve bu konuşmadan geliyor. "(öneri)" diye işaretlenenler Claude'un önerisi, ekip değiştirebilir.

| Konu | Karar |
|---|---|
| Graph | `ox.graph_from_place("Bandırma, Balıkesir, Türkiye", network_type="drive")` → `add_edge_speeds` → `add_edge_travel_times` → `truncate.largest_component(strongly=True)` |
| Ağırlık | Centrality ve optimizasyonda `travel_time` (saniye). Buffer, aday aralığı ve eşleşme yarıçapında metre (EPSG:32635) |
| Centrality | `ox.convert.to_digraph(G, weight="travel_time")` üzerinde hesaplanır. Closeness varsayılan olarak *gelen* mesafeyi kullanır, yani "her yerden bu noktaya ulaşım", ki istasyon için istenen de bu |
| POI | 5 kategori, ağırlıklar kalma süresine göre (şarj 30–60 dk sürdüğü için insanların zaten uzun kaldığı yerler öne çıkar): supermarket/AVM 3, parking 3 (araç saatlerce park halinde), hospital 2 (ziyaretçi ve çalışan uzun kalır ama acil gelen şarjı düşünmez), fuel 2 (araç sahipleri zaten gelir ama kısa durur), school 1 (veli bırakıp çıkar). Proposal'daki ekip ağırlıkları (hospital 3, supermarket 2, parking 2, fuel 2, school 1) bundan değiştirildi. 300 m buffer |
| Nüfus | WorldPop 100 m constrained. `population` = 300 m buffer toplamı, sadece skor için. `demand_pop` = her 100 m pikseli en yakın tek node'a atayıp toplamak, optimizasyon için. Her kişi bir kez sayılır, toplamı Bandırma nüfusuna eşittir; buffer'lar çakıştığı için `population` talepte kullanılsaydı aynı kişi birkaç node'da sayılırdı. Bu yerleşik nüfustur, EV sahipliği değil (kısıt) |
| Skor | `log1p` sadece sayımlara uygulanır. Min-max tüm node'lar üzerinden yapılır. Sabit kolonda NaN yerine 0 verilir. Ağırlıklı toplam |
| Ağırlıklar | Baseline: eşit (0.25 ×4, He vd. 2023). **Ana: AHP**, matris literatürden (Alkan vd. 2023, Güler & Yomralıoğlu 2020) → btw 0.256, clo 0.110, POI 0.540, pop 0.094, **CR = 0.006**. Ekibin 0.4/0.2/0.3/0.1 setiyle iki uç senaryo sensitivity'de kullanılır |
| Aday | Adaylar node'dur. Havuz = 300 m içinde en az bir uygun POI'si olan node'lar → skora göre sıralanır → açgözlü (greedy) seçimle aralarında min 400 m kalır → ~150 aday. Optimizasyon node seçer; seçilen her node'da istasyon, uygun POI'lerden birine kurulur: varsayılan olarak yol üzerinden 60 s içinde ulaşılanlar arasından (otopark > AVM/market > benzinlik > hastane > okul, eşitse en kısa süre); ekip için alternatif kuş uçuşu 300 m. Uygun POI varsayılan olarak 5 kategorinin hepsi; ekip için alternatif sadece otopark, AVM/market, benzinlik (`SITE_CATEGORIES`) |
| Talep | `demand_pop > 0` olan node'lar. Nüfusu 0 olan node'lar amaç fonksiyonunu değiştirmediği için çıkarmak kayıpsız |
| Modeller | P-Median, MCLP ve LSCP alternatif modeller olarak aynı adaylarla ayrı ayrı çözülür. Proposal'daki "minimum istasyonla tam kapsama" tanımı aslında **LSCP (Toregas 1971)**: raporda düzeltilir ve LSCP de çözülür (öneri) |
| Kapsama eşiği | R = 300 s (5 dk sürüş). Sweep: 180 / 300 / 420 / 600 s (öneri) |
| Senaryo A | p = Bandırma'daki tekil mevcut istasyon node sayısı (≈20). Karşılaştırma iki yönlü: (1) iki konfigürasyon aynı amaç fonksiyonlarıyla puanlanır, (2) eşleşme oranı 500 m / 1000 m ve ortalama en yakın mesafe |
| Senaryo B | Mevcut istasyon node'ları `x_j = 1`, k ∈ {3, 5, 10}. Ayrıca LSCP + sabit mevcutlar: "hepsini 5 dk'da kapsamak için kaç yeni istasyon lazım?" |
| İstasyon verisi | EPDK `GET https://apigateway.epdk.gov.tr/sarjIstasyonlari`, body `{}`, token yok. Bandırma filtresi: adreste `… Bandırma / BALIKESİR` ve nokta ilçe poligonunun içinde. 2026-12-15'te: 24 kayıt, 1'inin koordinatı hatalı, 22'si `HALKA_ACIK`, ~20 tekil nokta |

## Uygulayıcıya bırakılanlar

Fonksiyon gövdeleri, grafik stilleri (renk paleti PLAN.md'de sabit), log formatı ve küçük yardımcı fonksiyonlar.
