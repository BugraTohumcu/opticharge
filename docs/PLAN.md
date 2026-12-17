# OptiCharge Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bandırma yol ağında SNA metrikleri, POI ve nüfusla uygunluk skoru hesaplamak. P-Median, MCLP ve LSCP ile şarj istasyonu yerlerini seçmek: Senaryo A sıfırdan (gerçek EPDK istasyonlarıyla karşılaştırmalı), Senaryo B mevcutların üstüne +k.

**Architecture:** Dosya sözleşmeli modüler pipeline. Her adım `src/opticharge/<modül>` altında test edilebilir fonksiyonlar içerir ve sonucunu §2'deki sabit şemalı dosyalara yazar. `scripts/run_pipeline.py` adımları sırayla çalıştırır. 5 kişi bu sözleşmeler sayesinde birbirini beklemeden paralel çalışır.

**Tech Stack:** Python 3.12, OSMnx 2.x, NetworkX 3.x, GeoPandas 1.x, rasterio + rasterstats, PuLP (CBC), Folium, Matplotlib, pytest.

**Spec:** [docs/DESIGN.md](DESIGN.md) · kaynaklar: `OptiCharge_proposal.pdf`, `OptiCharge_handoff.md`

**Teslim:** 2026-12-23 Çarşamba · **Code freeze:** 2026-12-21 Pazartesi 20:00

---

## 0. Ekip ve iş dağılımı

| Kişi | Kod (Task) | Rapor bölümü | Sunum |
|---|---|---|---|
| **İnanç + Buğra** (tek ekip, birlikte çalışıyor) | T0 kurulum + config, T1 Graph v2, T5 node tablosu, T6 skor + AHP, T7 adaylar + POI'ye yerleştirme, T8 distance matrix, T9 modeller, T10a değerlendirme metrikleri, T10b senaryolar, T12 sensitivity, T14 pipeline | §1 Giriş, §4 Skor ve aday seçimi, §5 Modeller, §6 Sonuçlar, §7 Sensitivity, §8 Tartışma/kısıtlar; **rapor editörü: İnanç** (birleştirme, kaynakça, format) | Yöntem + sonuçlar |
| **Mustafa Kaplan** | T2 POI JSON (Cumhur ile), T3 EPDK istasyonları (veri hazır: filtre + node'a bağlama) | §2 Veri (Cumhur ile) | Veri kaynakları |
| **Cumhur Öztürk** | T2 POI JSON (Mustafa ile), T4 nüfus (WorldPop), T11 temel ağ metrikleri (hesap; grafikleri Erdem çizer) | §2 Veri (Mustafa ile), §3 Ağ modeli ve temel metrikler | Ağ metrikleri |
| **Erdem Yüksel** | T13 bütün görselleştirme: Folium haritaları, rapor figürleri, T11 ve T12 grafikleri | §6'daki harita ve figürler | **Sunum sahibi** (deck, akış, canlı harita demosu) |

**Rapor kuralı:** Herkes kendi bölümünü 2026-12-21 akşamına kadar İnanç'a teslim eder. Birleştirme 22 Aralık'ta yapılır.
**İletişim:** Her akşam 15 dakikalık durum mesajı: ne bitti, ne takıldı, yarın ne yapılacak.
**Kod paylaşımı:** Herkes `BugraTohumcu/opticharge`'a kendi dalını açar (örn. `feat/scoring`) ve `main`'e pull request gönderir. `main`'e doğrudan push yapılmaz; PR'ları Buğra birleştirir.

### Takvim

Kural: Bir görev, kendisini besleyen görev bittiği gün yalnızca toy veriyle geliştirilir; gerçek veriyle çalıştırma ertesi sabah yapılır. Bu yüzden aynı satırdaki üretici ve tüketici görevler birbirini beklemez.

| Tarih | Kilometre taşı | Kim |
|---|---|---|
| **15 Ara Sal** | Plan paylaşılır, §2 sözleşmeleri onaylanır, herkes ortamı kurar (T0), dal + PR düzeni başlar | herkes |
| **16 Ara Çar** | T1 graph v2 ✔, T2 POI ✔, T3 istasyonlar ✔, T4 raster indirilir ve fonksiyonlar toy testlerle ✔. Erdem sahte veriyle harita iskeletini, Buğra toy örnekle T9 modellerini kurar | İnanç + Buğra, Mustafa, Cumhur, Erdem |
| **17 Ara Per** | Sabah T4 gerçek veride ✔ → T5 `nodes.csv` ✔. T6 toy testlerle başlar, T10a toy testlerle ✔, T11 başlar | İnanç + Buğra, Cumhur |
| **18 Ara Cum** | Sabah T6 skor + AHP ✔ → T7 `candidates.csv` öğlene kadar ✔. T8 toy testlerle hazır, akşam gerçek veride ✔ | İnanç + Buğra |
| **19 Ara Cmt** | T9 modeller gerçek veride ✔, T10b Senaryo A/B ilk sonuçlar ✔, T14 ara entegrasyon | İnanç + Buğra |
| **20 Ara Paz** | T12 sensitivity ✔, T11 ✔, T13 final haritalar ve grafikler ✔ | İnanç + Buğra, Cumhur, Erdem |
| **21 Ara Pzt** | T14: temiz klonda uçtan uca çalıştırma. **Code freeze 20:00**. Rapor bölümleri İnanç'a | herkes |
| **22 Ara Sal** | Rapor birleştirme + kaynakça, sunum son hali, prova | İnanç, Erdem, herkes |
| **23 Ara Çar** | **Teslim** | |

### Bağımlılıklar (kim kimi bekliyor)

```
T0 ─┬─ T1 graph ─┬─ T5 features ── T6 score ── T7 candidates ─┐
    │            ├─ T11 metrics                                ├─ T8 distance ── T9 models ─┬─ T10b scenarios ─┬─ T12b p/R
    ├─ T2 POI ───┤                                             │                            │   (T10a metrics) └─ T13 maps
    ├─ T3 EPDK ──┼─────────────────────────────────────────────┘                            └─ T12a weights (T7 + T8 + T9)
    └─ T4 pop ───┘
```

Toy veriyle erken başlayabilenler: T9 ve T10a (İnanç + Buğra, 16–17 Ara), T13 (Erdem). Bunun için §2 şemasına uyan 10 satırlık sahte CSV'ler yeterli.

---

## 1. Global Constraints

- Python **3.12**, ekipte herkes aynı sürümü kullanır. Bağımlılıklar `pyproject.toml`'da: `osmnx>=2.0,<3`, `networkx>=3.2`, `geopandas>=1.0`, `pulp>=2.8`, `rasterio>=1.3`, `rasterstats>=0.19`, `folium>=0.17`, `requests>=2.31`, `scikit-learn>=1.4` (OSMnx 2.x, projeksiyonsuz graph'ta `nearest_nodes` için ister), `matplotlib`, `openpyxl`, `scipy`, `pytest`. pyproject'te `requires-python = ">=3.12"`.
- Yer adı: `"Bandırma, Balıkesir, Türkiye"` (mevcut `build.py` ile aynı).
- Metrik işlemler (buffer, aday aralığı, eşleşme yarıçapı, centroid) **EPSG:32635** (UTM 35N) ile yapılır. Dosyalarda saklama **EPSG:4326** ile.
- Centrality ve optimizasyon ağırlığı: `travel_time` (saniye).
- Node kimliği her dosyada `node_id` (OSM node id, int).
- Sabitlerin ve dosya yollarının tek kaynağı `src/opticharge/config.py`. Modüllerde sabit yol yazılmaz.
- Rastgelelik varsa `seed=42`. Her ham veri dosyasının adında indirme tarihi bulunur.
- `main`'e doğrudan push yapılmaz; her iş kendi dalında yapılır ve PR ile birleşir.
- Renkler (tüm harita ve figürlerde aynı): mevcut istasyon `#4b5563` (gri), P-Median `#2563eb` (mavi), MCLP `#ea580c` (turuncu), LSCP `#16a34a` (yeşil), aday `#a855f7` (mor).

## Review Focus

Hiçbir task'ın normal testinin yakalamayacağı, ama en çok can yakması muhtemel 5 durum. Her birinin testi ilgili task'a eklendi.

1. **Sabit kolon normalize edilirse NaN çıkar.** Örneğin hiçbir node'un 300 m içinde hastane yoksa `minmax` 0/0 verir ve bütün skor NaN olur. Beklenen: 0.0. Test: T6 `test_minmax_constant_returns_zeros`.
2. **Tek yönlü sokakta mesafe ters yönde hesaplanır.** `D[i, j]`, talep i'den istasyon j'ye *gidiş* süresi olmalı. Test: T8 `test_distance_matrix_respects_one_way`.
3. **Derece cinsinden buffer.** EPSG:4326'da `buffer(500)` 500 *derece* demek, bütün şehir sayılır. Test: T5 `test_poi_buffer_uses_meters`.
4. **Nüfusun çift sayılması.** 300 m buffer'lar çakışır, toplamları gerçek nüfusun katlarıdır. Talepte `demand_pop` kullanılır; toplamı raster toplamına eşit olmalı. Test: T4 `test_assign_demand_preserves_total`.
5. **EPDK veri hataları.** Adresi Bandırma olup koordinatı başka şehirde olan kayıtlar (ŞRJ/9124: 39.71, 27.97), "Bandırma Caddesi"nin başka ilçelerde geçmesi, aynı node'a düşen iki istasyon. Beklenen: hatalı kayıt dışlanır ve loglanır, node'lar tekil sayılır. Test: T3 `test_filter_bandirma_drops_wrong_district_and_bad_coords`, `test_existing_nodes_unique`.

---

## 2. Dosya sözleşmeleri (paralel çalışmanın arayüzü)

İlk gün sabitlenir. Değişiklik gerekirse önce ekibe yazılır.

| Dosya | Üreten | Şema |
|---|---|---|
| `data/processed/graph_raw.graphml` | T1 | OSMnx MultiDiGraph. SCC alınmadan önceki hali. Sadece component analizi için |
| `data/processed/graph.graphml` | T1 | Largest SCC. Edge attr: `length` (m), `speed_kph`, `travel_time` (s). Node attr: `x`, `y`, `degree_c`, `betweenness_c`, `closeness_c` (float). Okumak için **`utils.graph_persistence.load_graph()` kullanılır** (custom attr'leri float'a çevirir) |
| `data/raw/pois_YYYYMMDD.geojson` | T2 | EPSG:4326 Point. `osmid` (str, ör. `"way/123"`), `category` ∈ {hospital, supermarket, parking, fuel, school}, `name` |
| `data/raw/epdk_sarj_istasyonlari_YYYYMMDD.json` | T3 | EPDK API ham cevabı, **elle düzenlenmez**. 2026-12-15 snapshot'ı İnanç'ta |
| `data/processed/stations.csv` | T3 | `station_id, name, operator, service, lat, lon, n_sockets, max_kw, has_dc, address, node_id, snap_dist_m`. Sadece filtreden geçenler |
| `data/raw/population.tif` | T4 | WorldPop TUR 100 m constrained, Bandırma bbox + 1 km ile kırpılmış. EPSG:4326, birim kişi/piksel |
| `data/processed/nodes.csv` | T5 | `node_id, lat, lon, degree, betweenness, closeness, n_hospital, n_supermarket, n_parking, n_fuel, n_school, poi_raw, population, demand_pop`. `graph.graphml`'deki her node için 1 satır, NaN yok |
| `data/processed/scores.csv` | T6 | `node_id, btw_n, clo_n, poi_n, pop_n, score_equal, score_ahp, score_team, score_btw_heavy, score_poi_heavy` |
| `data/processed/candidates.csv` | T7 | `node_id, lat, lon, score, rank, poi_categories` (`;` ile ayrılmış). Ana şema `ahp` |
| `data/processed/dist_time.pkl` | T8 | `pd.DataFrame`. index = talep node'ları (`demand_pop > 0`), kolonlar = adaylar ∪ mevcut istasyon node'ları, değer = i'den j'ye saniye |
| `outputs/results_A.csv`, `outputs/results_B.csv` | T10b | `scenario, model, p, k, R_s, node_id, lat, lon, is_existing` |
| `outputs/metrics.csv` | T10b | Her çözüm için 1 satır: `scenario, model, p, k, R_s, scheme, n_open, weighted_mean_time_s, max_time_s, coverage_pct, objective, status, solve_s` |
| `outputs/compare_A.csv` | T10b | `config` (optimized/existing), `model, p, weighted_mean_time_s, coverage_pct, match_rate_500m, match_rate_1000m, mean_nn_dist_m` |
| `outputs/sensitivity_weights.csv` | T12a | `scheme_a, scheme_b, jaccard_candidates, jaccard_pmedian` |
| `outputs/sensitivity_pR.csv` | T12b | `p, R_s, pmedian_mean_time_s, mclp_coverage_pct` |

**Boş değer ve birim kuralları:**
- `k` Senaryo A'da boş (NaN). LSCP satırlarında `p` = LSCP'nin açtığı istasyon sayısı, `k` = NaN.
- `compare_A.csv`'nin `existing` satırında `model` = `"existing"`; eşleşme kolonları NaN, çünkü mevcut konfigürasyon kendisiyle karşılaştırılmaz.
- `objective` modele göre farklı birim taşır: P-Median = Σ a_i·d_ij (kişi·saniye), MCLP = kapsanan kişi, LSCP = açık istasyon sayısı. Modeller arası karşılaştırma `objective` ile değil, `weighted_mean_time_s` ve `coverage_pct` ile yapılır.
| `outputs/figures/*.png`, `outputs/maps/*.html` | T11, T12, T13 | |

`.gitignore`'a eklenecekler: `data/raw/*.tif`, `data/raw/*.json`, `outputs/maps/`. Büyük dosyalar ekip içinde Drive üzerinden paylaşılır.

---

## 3. Dosya yapısı

```
src/opticharge/
  config.py                    T0b  sabitler, yollar, ağırlık şemaları, AHP matrisi
  graph/build.py               T1   build_graph, add_centralities, main   (mevcut dosya fonksiyona çevrilir)
  utils/graph_persistence.py   T1   load_graph, save_graph eklenir (mevcut xlsx fonksiyonları kalır)
  sources/pois.py              T2
  sources/stations.py          T3
  sources/population.py        T4
  features/node_features.py    T5
  scoring/score.py             T6
  scoring/ahp.py               T6
  candidates/select.py         T7
  optimize/distance.py         T8
  optimize/models.py           T9
  optimize/scenarios.py        T10b
  evaluate/metrics.py          T10a
  analysis/network_metrics.py  T11
  analysis/sensitivity.py      T12
  visual/maps.py               T13
scripts/run_pipeline.py        T14
test/test_<modül>.py           her task kendi testini ekler
```

---

## 4. Tasks

### Task 0a: Repo bakımı (İnanç + Buğra, 15 Ara)

**Files:** Modify `pyproject.toml`, `test/initial_test.py`, `.gitignore` · Rename `Readme.md` → `README.md`

- [ ] **Step 1:** pyproject `readme = "README.md"` diyor, dosyanın adı `Readme.md`. Windows'ta sorun çıkarmıyor ama Linux'ta `pip install -e .` kırılır. Düzeltmek için `git mv Readme.md README.md`.
- [ ] **Step 2:** `test/initial_test.py` içindeki `def initial_test()` adını `def test_initial()` yap. Şu anki adla pytest bu testi hiç toplamıyor.
- [ ] **Step 3:** pyproject'e §1'deki bağımlılıkları ekle (scikit-learn dahil) ve `requires-python = ">=3.12"` yap. Şunu da ekle:
  ```toml
  [tool.pytest.ini_options]
  testpaths = ["test"]
  markers = ["network: internet gerektiren testler (pytest -m 'not network' ile atlanır)"]
  ```
- [ ] **Step 4:** `.gitignore`'a §2'deki satırları ekle.
- [ ] **Step 5:** Kontrol. Beklenen: `1 passed`.
  ```powershell
  py -3.12 -m venv .venv; .venv\Scripts\activate; pip install -e ".[dev]"; pytest -q
  ```
- [ ] **Step 6:** Commit: `chore: fix readme name, pytest collection, deps`

### Task 0b: `config.py` (İnanç + Buğra, 15 Ara)

**Files:** Create `src/opticharge/config.py`, `test/test_config.py`

**Interfaces / Produces:** Aşağıdaki isimleri herkes `from opticharge import config` ile kullanır.

```python
PLACE = "Bandırma, Balıkesir, Türkiye"
CRS_METRIC = "EPSG:32635"
ROOT, DATA_RAW, DATA_PROCESSED, OUTPUTS, FIGURES, MAPS  # pathlib.Path, ROOT = repo kökü
BUFFER_M = 300
POI_TAGS = {"hospital": {"amenity": "hospital"}, "supermarket": {"shop": "supermarket"},
            "parking": {"amenity": "parking"}, "fuel": {"amenity": "fuel"}, "school": {"amenity": "school"}}
POI_WEIGHTS = {"hospital": 2, "supermarket": 3, "parking": 3, "fuel": 2, "school": 1}  # kalma süresine göre, DESIGN.md
SITE_CATEGORIES = ["parking", "supermarket", "fuel", "hospital", "school"]  # istasyon kurulabilecek POI'ler; alternatif: ["parking", "supermarket", "fuel"]
SITE_METHOD = "network"   # "network": yol üzerinden erişim süresi | "euclid": kuş uçuşu 300 m (alternatif)
SITE_MAX_TIME_S = 60      # seçilen node'dan POI'ye en fazla 1 dk
WEIGHT_SCHEMES = {
    "equal":     {"btw": 0.25,  "clo": 0.25,  "poi": 0.25,  "pop": 0.25},
    "ahp":       {"btw": 0.256, "clo": 0.110, "poi": 0.540, "pop": 0.094},
    "team":      {"btw": 0.40,  "clo": 0.20,  "poi": 0.30,  "pop": 0.10},
    "btw_heavy": {"btw": 0.55,  "clo": 0.15,  "poi": 0.15,  "pop": 0.15},
    "poi_heavy": {"btw": 0.15,  "clo": 0.15,  "poi": 0.55,  "pop": 0.15},
}
MAIN_SCHEME = "ahp"
AHP_CRITERIA = ["btw", "clo", "poi", "pop"]
AHP_MATRIX = [[1, 2, 1/2, 3], [1/2, 1, 1/5, 1], [2, 5, 1, 6], [1/3, 1, 1/6, 1]]
N_CANDIDATES = 150
MIN_SPACING_M = 400
COVER_R_S = 300
R_SWEEP_S = [180, 300, 420, 600]
P_SWEEP = [5, 10, 15, 20, 25, 30, 40]
K_NEW = [3, 5, 10]
MATCH_RADII_M = [500, 1000]
SNAP_MAX_M = 300
EPDK_URL = "https://apigateway.epdk.gov.tr/sarjIstasyonlari"
SOLVER_TIME_LIMIT_S = 600
```

- [ ] **Step 1: Failing test** `test/test_config.py`
  ```python
  def test_weight_schemes_sum_to_one():
      for name, w in config.WEIGHT_SCHEMES.items():
          assert set(w) == {"btw", "clo", "poi", "pop"}, name
          assert abs(sum(w.values()) - 1) < 1e-3, name
  def test_poi_keys_match():
      assert set(config.POI_TAGS) == set(config.POI_WEIGHTS)
  ```
- [ ] **Step 2:** `pytest test/test_config.py -q`. Beklenen: FAIL (modül yok).
- [ ] **Step 3:** `config.py`'yi yukarıdaki değerlerle yaz. `ROOT = Path(__file__).resolve().parents[2]`.
- [ ] **Step 4:** Testi tekrar çalıştır. Beklenen: PASS.
- [ ] **Step 5:** Commit (yerel). Dosyayı ekiple paylaş, onaylarını al.

### Task 1: Graph v2, ağırlıklı ve strongly connected (İnanç + Buğra, 16 Ara)

**Files:** Modify `src/opticharge/graph/build.py`, `src/opticharge/utils/graph_persistence.py` · Test `test/test_graph.py`

**Neden:** Mevcut `build.py` centrality'leri `weight` vermeden, yani hop sayısıyla hesaplıyor. `travel_time` eklenmemiş, SCC alınmamış. Ayrıca dosya modül seviyesinde çalışan bir script; import edildiği anda OSM'den indirme yapıyor.

**Mevcut koddan düzeltilecek iki şey:**
- Attribute adı `"betweeness_c"` (tek n) → `"betweenness_c"`. Eski `data/scored_network.graphml` bu eski adla kayıtlı ve ağırlıksız; artık kullanılmaz.
- `graph_persistence.py` `os.getcwd()/data` yolunu kullanıyor. Repo kökünden başka bir yerde çalıştırılırsa yanlış klasöre yazar. Yollar `config.DATA_PROCESSED`'a taşınır.

**Interfaces / Produces:**
- `build_graph(place: str = config.PLACE) -> tuple[nx.MultiDiGraph, nx.MultiDiGraph]` döner `(G_raw, G_scc)`. İkisinde de `speed_kph` ve `travel_time` var.
- `add_centralities(G: nx.MultiDiGraph) -> nx.MultiDiGraph` node'lara `degree_c`, `betweenness_c`, `closeness_c` yazar.
- `load_graph(path: Path) -> nx.MultiDiGraph` → `ox.load_graphml(path, node_dtypes={"degree_c": float, "betweenness_c": float, "closeness_c": float})`. Bu olmadan custom attr'ler string olarak okunur.
- `save_graph(G, path) -> None`
- `main()` iki graphml dosyasını yazar, ayrıca mevcut xlsx özetlerini de (ekip Excel'de bakıyor). Dosyanın sonuna `if __name__ == "__main__": main()` eklenir.

- [ ] **Step 1: Failing test.** Küçük bir yönlü graph üzerinde ağırlıklı betweenness'in ağırlıksızdan farklı sonuç verdiği gösterilir:
  ```python
  def toy():  # A→B→D kısa (1+1), A→C→D uzun (5+5); SCC olsun diye ters kenarlar da var
      G = nx.MultiDiGraph()
      for u, v, t in [("A","B",1),("B","D",1),("A","C",5),("C","D",5)]:
          G.add_edge(u, v, travel_time=t, length=t*10); G.add_edge(v, u, travel_time=t, length=t*10)
      return G
  def test_betweenness_is_weighted():
      G = add_centralities(toy())
      assert G.nodes["B"]["betweenness_c"] > G.nodes["C"]["betweenness_c"]
  def test_centrality_attrs_are_float():
      G = add_centralities(toy())
      assert all(isinstance(d["closeness_c"], float) for _, d in G.nodes(data=True))
  @pytest.mark.network
  def test_build_graph_is_strongly_connected():
      G_raw, G = build_graph()
      assert nx.is_strongly_connected(G) and G.number_of_nodes() <= G_raw.number_of_nodes()
      assert all("travel_time" in d for *_, d in G.edges(data=True))
  ```
- [ ] **Step 2:** `pytest test/test_graph.py -q`. Beklenen: FAIL.
- [ ] **Step 3:** Fonksiyonları yaz:
  - `build_graph`: `ox.graph_from_place(place, network_type="drive")` → `ox.routing.add_edge_speeds` → `ox.routing.add_edge_travel_times` → `G_scc = ox.truncate.largest_component(G_raw, strongly=True)`.
  - `add_centralities`:
    - `D = ox.convert.to_digraph(G, weight="travel_time")`. Paralel kenarlardan en hızlısı alınır.
    - `degree_c` için `nx.degree_centrality(G)` (MultiDiGraph üzerinde).
    - `betweenness_c` için `nx.betweenness_centrality(D, weight="travel_time", normalized=True)`. Tam hesaplanır, `k` örneklemesi kullanılmaz (~2.7k node'da birkaç dakika sürer).
    - `closeness_c` için `nx.closeness_centrality(D, distance="travel_time")`. Varsayılan olarak *gelen* yönü ölçer, istediğimiz bu.
- [ ] **Step 4:** Testleri tekrar çalıştır (`pytest test/test_graph.py -q`). Beklenen: PASS. Ardından `python -m opticharge.graph.build` çalıştır. Konsolda raw ve SCC node/edge sayıları yazmalı (raw ≈ 2719 / 7111). Kaç node'un atıldığı rapora not edilir.
- [ ] **Step 5:** Commit: `feat(graph): weighted centralities on largest SCC`

### Task 2: POI toplama (Cumhur + Mustafa, 16 Ara)

**Files:** Create `src/opticharge/sources/pois.py` · Test `test/test_pois.py`

**Interfaces / Produces:**
- `fetch_pois(place: str, poi_tags: dict[str, dict]) -> gpd.GeoDataFrame` döner, kolonlar `osmid, category, name, geometry`, EPSG:4326 Point.
- `to_points(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame`: Polygon/MultiPolygon'lar EPSG:32635'te `representative_point()` ile noktaya çevrilir, sonra 4326'ya geri dönülür.

- [ ] **Step 1: Failing test**
  ```python
  def test_to_points_converts_polygons_inside():
      poly = box(27.97, 40.35, 27.971, 40.351)
      gdf = gpd.GeoDataFrame({"category": ["parking", "fuel"]}, geometry=[poly, Point(27.98, 40.34)], crs=4326)
      out = to_points(gdf)
      assert (out.geom_type == "Point").all() and out.crs.to_epsg() == 4326
      assert poly.contains(out.geometry.iloc[0])
  ```
- [ ] **Step 2:** `pytest test/test_pois.py -q`. Beklenen: FAIL.
- [ ] **Step 3:** Implement. Her kategori için ayrı `ox.features.features_from_place(place, tags)` çağrısı yapılır (`ox.settings.use_cache = True`).
  - Hiç sonuç dönmeyen kategoride OSMnx `InsufficientResponseError` fırlatır. Bunu yakalayıp boş GeoDataFrame dön.
  - `osmid` = `f"{element_type}/{id}"` (index'ten).
  - Aynı `osmid` iki kez gelirse tekilleştir.
- [ ] **Step 4:** Testi tekrar çalıştır. Beklenen: PASS. Ardından `data/raw/pois_YYYYMMDD.geojson`'u üret ve kategori başına sayıları yazdır. Hastane sayısı 0 çıkarsa `amenity=clinic`'in eklenip eklenmeyeceğini ekibe sor (§Review Focus 1'deki NaN sorunu bu durumda ortaya çıkar).
- [ ] **Step 5:** Commit.

### Task 3: EPDK mevcut istasyonlar (Mustafa, 16 Ara)

**Files:** Create `src/opticharge/sources/stations.py` · Test `test/test_stations.py`, `test/fixtures/epdk_sample.json`

**EPDK servisi (doğrulandı, 2026-12-15):**
- Swagger: `https://apigateway.epdk.gov.tr/sarjIstasyonlari?swagger`.
- **Method GET, body ise JSON** (`{}` = tüm istasyonlar). Token gerekmiyor.
- Rate limit: parametresiz sorgu saatte 1, parametreli sorgu dakikada 1.
- Sorgulanabilen alanlar: `lisansNo, sarjIstasyonuAdi, sarjIstasyonuNo, markaAdi, yesilSarjIstasyonuMu, hizmetSekli`. İl/ilçe filtresi **yok**, o yüzden hepsi çekilip yerelde filtrelenir.
- Cevap: `{"statusCode":200, "numRows":17394, "data":[{...}]}`. Her kayıtta `sarjIstasyonuNo, sarjIstasyonuAdi, sarjAgiIsletmecisiUnvan, hizmetSekli (HALKA_ACIK/OZEL), adres, enlem, boylam, soketler[{soketTipi (AC/DC), soketTuru, soketGucu}]` var.
- `lisansws.epdk.gov.tr/...` adresli üçüncü doküman sadece lisanslı işletmeciler içindir (kullanıcı adı/şifre ister). **Kullanılmaz.**

**Interfaces / Produces:**
- `fetch_epdk(out_path: Path) -> Path` → `requests.get(config.EPDK_URL, json={}, timeout=120)`. Ham cevabı `out_path`'e yazar. **Snapshot varsa çağırma**, mevcut dosyayı kullan.
- `parse_epdk(raw: dict) -> pd.DataFrame` → §2'deki `stations.csv` kolonları (`node_id`, `snap_dist_m` hariç).
- `filter_bandirma(df: pd.DataFrame, district_polygon: shapely.Geometry) -> tuple[pd.DataFrame, pd.DataFrame]` döner `(kept, dropped)`. Tutma kuralı: adres `re.compile(r"Band[ıi]rma\s*/\s*BALIKES", re.IGNORECASE)` ile eşleşmeli **ve** nokta poligonun içinde olmalı. Poligon `ox.geocode_to_gdf(config.PLACE).geometry.iloc[0]` ile alınır. `dropped["reason"]` şu üç değerden birini alır, kontroller bu sırayla yapılır:
  - `"bad_coords"`: enlem/boylam boş ya da sayıya çevrilemiyor.
  - `"address"`: adres Bandırma ilçesi değil.
  - `"outside_polygon"`: adres doğru ama nokta ilçe poligonunun dışında.
- `snap_to_nodes(df, G, max_m=config.SNAP_MAX_M) -> pd.DataFrame` `node_id` ve `snap_dist_m` (seçilen node'a uzaklık) ekler. En yakın **yol kenarına** `max_m`'den uzak olanları atar ve loglar (EPSG:32635). Node'a uzaklık kapı olarak kullanılmaz: şehirlerarası yolda kavşaklar seyrek olduğu için yol kenarındaki istasyon kavşağa 800 m uzak olabilir.
- `existing_node_ids(stations: pd.DataFrame, public_only: bool = True) -> list[int]` sıralı ve tekil liste döner.

- [ ] **Step 1: Failing tests.** Fixture'da 4 kayıt var: (a) Bandırma, iyi koordinat; (b) Bandırma adresli ama koordinatı 39.7079, 27.9686; (c) "Bandırma Caddesi … Karesi / BALIKESİR"; (d) Bandırma, (a) ile aynı node'a düşüyor.
  ```python
  def test_filter_bandirma_drops_wrong_district_and_bad_coords():
      kept, dropped = filter_bandirma(parse_epdk(load_fixture()), BANDIRMA_TEST_POLY)
      assert set(kept.station_id) == {"A", "D"}
      assert dict(zip(dropped.station_id, dropped.reason)) == {"B": "outside_polygon", "C": "address"}
  def test_existing_nodes_unique():
      st = pd.DataFrame({"node_id": [5, 5, 7], "service": ["HALKA_ACIK"] * 3})
      assert existing_node_ids(st) == [5, 7]
  def test_parse_counts_dc_and_max_kw(): ...  # fixture kaydında 2×DC 180 kW → has_dc True, max_kw 180.0, n_sockets 2
  ```
- [ ] **Step 2:** `pytest test/test_stations.py -q`. Beklenen: FAIL.
- [ ] **Step 3:** Implement et. `soketGucu` API'den string (`"22"`) de gelebiliyor; float'a çevir. `enlem`/`boylam` da `pd.to_numeric(errors="coerce")` ile çevrilir; NaN olanlar `bad_coords` olarak düşer.
- [ ] **Step 4:** Testleri tekrar çalıştır. Beklenen: PASS. Gerçek veriyle **beklenen** (2026-12-15 snapshot): adres filtresinden 24 kayıt geçer, 1'i poligon dışı (ŞRJ/9124), 22'si `HALKA_ACIK`, ~20 tekil node. Bu sayılar rapora gider.
- [ ] **Step 5:** Commit.

### Task 4: Nüfus (Cumhur, 16–17 Ara)

**Files:** Create `src/opticharge/sources/population.py` · Test `test/test_population.py`

**Veri:**
- WorldPop Türkiye 100 m **constrained**, 2025 sürümü (R2025A, `tur_pop_2025_CN_100m_R2025A_v1.tif`) varsa o, yoksa 2020 (`tur_ppp_2020_constrained.tif`, ~25 MB). Kaynak: hub.worldpop.org → Population Counts → Constrained. Linkler bu makineden doğrulanamadı (bağlantı zaman aşımı), Cumhur doğrulayacak.
- Hangi yılın kullanıldığı rapora yazılır.
- TÜİK ADNKS'teki Bandırma ilçe nüfusu sağlama için not edilir: biruni.tuik.gov.tr/medas → Balıkesir → Bandırma.

**Interfaces / Produces:**
- `clip_raster(src: Path, bounds_4326: tuple[float, float, float, float], out: Path) -> Path` (rasterio window read).
- `buffer_population(points: gpd.GeoDataFrame, raster: Path, buffer_m: float) -> pd.Series`:
  1. Noktalar EPSG:32635'e çevrilip `buffer(buffer_m)` uygulanır.
  2. Buffer'lar raster CRS'ine (4326) geri çevrilir. Raster değil vektör dönüştürülür, yoksa piksel toplamları bozulur.
  3. `zonal_stats(..., stats=["sum"], all_touched=False)` çağrılır. NaN değerler 0 yapılır.
- `assign_demand(G: nx.MultiDiGraph, raster: Path) -> pd.Series` (index `node_id`): değeri > 0 olan her pikselin merkezi `ox.distance.nearest_nodes`'a verilir, node bazında toplanır. Pikseli olmayan node'lar 0 alır.

- [ ] **Step 1: Failing tests.** Testlerde 3×3'lük sentetik bir GeoTIFF kullanılır (`tmp_path`'e yazılır, değerler 1..9, toplam 45) ve rasterın iki köşesine yakın 2 node'lu bir toy graph:
  ```python
  def test_assign_demand_preserves_total(): assert assign_demand(G2, tif).sum() == pytest.approx(45)
  def test_buffer_population_covers_all_when_large(): assert buffer_population(center_pt, tif, 5000).iloc[0] == pytest.approx(45)
  def test_buffer_population_zero_outside(): assert buffer_population(far_pt, tif, 100).iloc[0] == 0
  ```
- [ ] **Step 2:** `pytest test/test_population.py -q`. Beklenen: FAIL.
- [ ] **Step 3:** Implement et.
- [ ] **Step 4:** Testleri tekrar çalıştır. Beklenen: PASS. Gerçek veride `assign_demand(G).sum()` raporlanır ve TÜİK ilçe nüfusuyla oranlanır. Fark, ilçe sınırı ile graph alanının farkından gelir; rapora not edilir.
- [ ] **Step 5:** Commit.

### Task 5: Node feature tablosu → `nodes.csv` (İnanç + Buğra, 17 Ara)

**Files:** Create `src/opticharge/features/node_features.py` · Test `test/test_node_features.py`

**Interfaces:**
- **Consumes:**
  - `load_graph()` (T1).
  - `pois_*.geojson` (T2).
  - `buffer_population`, `assign_demand` (T4).
- **Produces:**
  - `nodes_gdf(G) -> gpd.GeoDataFrame` (`node_id`, Point, EPSG:4326).
  - `count_pois_in_buffer(nodes: gpd.GeoDataFrame, pois: gpd.GeoDataFrame, buffer_m: float, categories: list[str]) -> pd.DataFrame`. Kolonlar `n_<cat>`, index `node_id`. Önce iki katman da EPSG:32635'e çevrilir, sonra buffer'lar üzerinde `sjoin(predicate="contains")` yapılır.
  - `build_node_table(G, pois, raster) -> pd.DataFrame`. §2 `nodes.csv` şemasında döner; `poi_raw = Σ POI_WEIGHTS[c] · n_c`.

- [ ] **Step 1: Failing tests**
  ```python
  def test_poi_buffer_uses_meters():
      # node (0,0) m; POI'ler 200 m ve 400 m doğuda (EPSG:32635'te kurulup 4326'ya çevrilir)
      counts = count_pois_in_buffer(node, pois_200_400, 300, ["fuel"])
      assert counts.loc[1, "n_fuel"] == 1
  def test_poi_raw_weighted():  # 1 hospital + 2 school → 2*1 + 1*2 = 4
  def test_node_table_has_all_nodes_no_nan():  # toy graph + boş POI + sentetik raster
      df = build_node_table(G, empty_pois, tif)
      assert len(df) == G.number_of_nodes() and not df.isna().any().any()
      assert list(df.columns) == NODES_COLUMNS  # §2 sırası
  ```
- [ ] **Step 2:** `pytest test/test_node_features.py -q`. Beklenen: FAIL.
- [ ] **Step 3:** Implement et.
- [ ] **Step 4:** Testleri tekrar çalıştır. Beklenen: PASS. Gerçek `nodes.csv` üretilir; satır sayısı SCC node sayısına eşit olmalı. `describe()` çıktısına bakılır: `n_hospital`'ın çoğu 0'sa bu normal.
- [ ] **Step 5:** Commit (yerel).

### Task 6: Skor ve AHP (İnanç + Buğra, 18 Ara)

**Files:** Create `src/opticharge/scoring/score.py`, `src/opticharge/scoring/ahp.py` · Test `test/test_score.py`, `test/test_ahp.py`

**Ne yapılıyor, neden:**
- **Ölçekleme.** Dört feature'ın birimi farklı (betweenness ~0.003, nüfus ~2500 kişi). Hepsi min-max ile 0–1'e çekilir: `(x − min) / (max − min)`. POI ve nüfusta önce `log1p` alınır, çünkü birkaç node aşırı yüksek çıkar ve log alınmazsa geri kalanların hepsi 0'a yakın kalır. Betweenness/closeness'a log uygulanmaz. Alkan vd. 2023 de kriter haritalarını 0–1'e normalize edip ağırlıklı topluyor, yani yöntem aynı.
- **Puan.** `skor = 0.256·btw_n + 0.110·clo_n + 0.540·poi_n + 0.094·pop_n` (AHP). Karşılaştırma için eşit ağırlıklı (0.25'er) baseline da hesaplanır.
- **Ağırlıklar nereden geliyor.** Alkan, Atiz & Durduran 2023 (Konya, AHP + CBS), Tablo 8'deki dönüştürülmüş ağırlıklardan bizim kriterlere denk gelen dördü alınıp toplamı 1 olacak şekilde normalize edildi: ana yollara yakınlık 0.3085 → 0.361, kamusal alanlar 0.2609 → 0.305, petrol istasyonları 0.2116 → 0.247, nüfus yoğunluğu 0.0740 → 0.087. Bizde ana yollar = betweenness + closeness, kamusal alan + benzinlik = POI. `AHP_MATRIX` bu oranları verecek şekilde kuruldu: POI ≈ 0.54 (onlarda 0.55), yollar ≈ 0.37 (0.36), nüfus ≈ 0.09 (0.09).
- **Nasıl hesaplanıyor (AHP).** Kriterler ikişer ikişer Saaty ölçeğiyle kıyaslanır (1 eşit, 3 daha önemli, 5 çok daha önemli; tersi 1/3, 1/5). Örneğin satır POI, sütun betweenness = 2: "POI, betweenness'tan biraz daha önemli". Matrisin ana özvektörü normalize edilince ağırlıklar çıkar. Tutarlılık: `CI = (λmax − n)/(n − 1)`, `CR = CI / RI`; CR < 0.10 kabul edilir (Saaty), bizde 0.006.
- **Nüfus neden düşük.** Nüfus zaten k-median ve MCLP'de talep (`demand_pop`) olarak kullanılıyor; puanda da yüksek ağırlık alırsa aynı şey iki kez sayılır.

**Interfaces / Produces:**
- `minmax(s: pd.Series) -> pd.Series`: tüm değerler eşitse **sıfır serisi** döner.
- `normalize_features(nodes: pd.DataFrame) -> pd.DataFrame` → `btw_n = minmax(betweenness)`, `clo_n = minmax(closeness)`, `poi_n = minmax(log1p(poi_raw))`, `pop_n = minmax(log1p(population))`.
- `compute_score(norm: pd.DataFrame, weights: dict[str, float]) -> pd.Series`: ağırlık toplamı 1'den 1e-3'ten fazla saparsa `ValueError` fırlatır.
- `score_table(nodes) -> pd.DataFrame` → §2 `scores.csv` (her `WEIGHT_SCHEMES` için `score_<name>`).
- `ahp_weights(matrix: list[list[float]]) -> tuple[np.ndarray, float]` döner `(weights, CR)`:
  - Ağırlıklar ana özvektörden (`np.linalg.eig`) alınır ve toplamı 1'e normalize edilir.
  - `CI = (λmax − n)/(n − 1)`, `CR = CI / RI[n]`.
  - Saaty RI tablosu: `{1:0, 2:0, 3:0.58, 4:0.90, 5:1.12, 6:1.24, 7:1.32, 8:1.41, 9:1.45, 10:1.49}`.

- [ ] **Step 1: Failing tests**
  ```python
  def test_minmax_constant_returns_zeros(): assert (minmax(pd.Series([3, 3, 3])) == 0).all()
  def test_minmax_range(): s = minmax(pd.Series([2, 4, 6])); assert s.min() == 0 and s.max() == 1
  def test_score_rejects_bad_weights(): pytest.raises(ValueError, compute_score, norm, {"btw": 1, "clo": 1, "poi": 0, "pop": 0})
  def test_score_in_unit_interval(): assert compute_score(norm, config.WEIGHT_SCHEMES["ahp"]).between(0, 1).all()
  def test_ahp_config_matrix():
      w, cr = ahp_weights(config.AHP_MATRIX)
      assert w == pytest.approx([0.256, 0.110, 0.540, 0.094], abs=2e-3) and cr < 0.01
  def test_ahp_consistent_matrix_cr_zero():
      w, cr = ahp_weights([[1, 2, 4], [1/2, 1, 2], [1/4, 1/2, 1]]); assert cr == pytest.approx(0, abs=1e-9)
  ```
- [ ] **Step 2:** `pytest test/test_score.py test/test_ahp.py -q`. Beklenen: FAIL.
- [ ] **Step 3:** Implement et.
- [ ] **Step 4:** Testleri tekrar çalıştır. Beklenen: PASS. `scores.csv` üretilir.
  - Rapor için AHP matrisi ve CR (0.006) tablosu çıkarılır.
  - Her matris hücresinin gerekçesi bir cümleyle yazılır. Örnek: POI : btw = 2, çünkü Alkan vd.'de kamusal alan + benzinlik ≈ 0.47, ana yollara yakınlık 0.31.
- [ ] **Step 5:** Commit.

### Task 7: Aday seçimi → `candidates.csv` (İnanç + Buğra, 18 Ara)

**Files:** Create `src/opticharge/candidates/select.py` · Test `test/test_candidates.py`

**Interfaces / Produces:**
- **Kural: adaylar node'dur; bir node, 300 m içinde en az bir uygun POI'si varsa aday olabilir.** Seçimi optimizasyon node'lar arasında yapar; seçilen her node için istasyonun yeri o 300 m içindeki POI'lerden biri olur (`site_at_poi`). Böylece seçilen her node'da istasyon kurulacak bir yer garanti olur.
- "Uygun POI" = `config.SITE_CATEGORIES`. Varsayılan: 5 kategorinin hepsi (okul ve hastanenin de otoparkı/park yeri olur; örn. Bandırma'da üniversitede istasyon var, yanındaki hastanede yok). **Ekip için alternatif:** `["parking", "supermarket", "fuel"]`, yani istasyon sadece otopark, AVM/market ve benzinliğe kurulur; okul ve hastane yalnızca puanı etkiler. Tek satırlık config değişikliği; istenirse sensitivity'de iki seçenek karşılaştırılır.
- `poi_candidate_pool(nodes_gdf, pois, radius_m=config.BUFFER_M, categories=config.SITE_CATEGORIES) -> pd.DataFrame`: kolonlar `node_id, poi_categories`. 300 m içinde `categories`'ten en az bir POI'si olan node'lar; kategoriler `;` ile birleştirilir. Mesafe EPSG:32635'te.
- `site_at_poi(open_ids: list[int], G, pois, method=config.SITE_METHOD, max_time_s=config.SITE_MAX_TIME_S, categories=config.SITE_CATEGORIES) -> pd.DataFrame`: kolonlar `node_id, poi_osmid, poi_category, poi_name, poi_lat, poi_lon, access_time_s`. Seçilen her node için istasyonun kurulacağı POI'yi seçer. İki yöntem:
  - **`"network"` (varsayılan):** her POI en yakın yol node'una bağlanır; seçilen node'dan bu noktaya yönlü graph'ta `travel_time` ile Dijkstra yapılır (`nx.single_source_dijkstra_path_length(G, node, cutoff=max_time_s, weight="travel_time")`, tek çağrı ile o node'un 60 s içinde ulaştığı her şey). 60 s içinde ulaşılan uygun POI'ler arasından kategori önceliği (parking > supermarket > fuel > hospital > school), eşitse en kısa süre seçilir. Kuş uçuşu yakın ama dolanarak ulaşılan POI'ler böylece elenir. Hiç POI yoksa `poi_osmid` boş kalır ve loglanır.
  - **`"euclid"` (ekip için alternatif):** 300 m kuş uçuşu içindeki uygun POI'ler, aynı öncelik, eşitse en yakını. Daha basit ama erişimi hesaba katmaz.
  - T10b bu kolonları `results_*.csv`'ye ekler; T13 haritada istasyonu POI'nin konumunda gösterir. `access_time_s` raporda "node'dan istasyona ek süre" olarak verilir.
- `spatial_thin(df: pd.DataFrame, n: int, min_spacing_m: float) -> pd.DataFrame`. Girdi kolonları `node_id, x_m, y_m, score`. Skora göre azalan sırada gezilir; kabul edilmiş her noktaya en az `min_spacing_m` uzaklıktaysa nokta alınır, `n`'e ulaşınca durulur. Uzaklık Öklid, EPSG:32635'te.
- `select_candidates(nodes, scores, pool, scheme=config.MAIN_SCHEME, n=config.N_CANDIDATES, min_spacing_m=config.MIN_SPACING_M) -> pd.DataFrame` → §2 `candidates.csv`.

- [ ] **Step 1: Failing tests**
  ```python
  def test_spatial_thin_respects_spacing():
      df = pd.DataFrame({"node_id": [1, 2, 3, 4], "x_m": [0, 100, 500, 1000], "y_m": 0, "score": [4, 3, 2, 1]})
      assert spatial_thin(df, n=10, min_spacing_m=400).node_id.tolist() == [1, 3, 4]
  def test_spatial_thin_caps_n():
      assert len(spatial_thin(df, n=2, min_spacing_m=400)) == 2
  def test_candidates_only_from_pool(): ...  # havuzda olmayan yüksek skorlu node seçilmez
  def test_pool_requires_eligible_poi_within_radius():
      # node A'nın 250 m'sinde otopark, node B'nin 350 m'sinde otopark var → havuz == [A]
      # SITE_CATEGORIES=["parking"] iken A'nın 100 m'sinde sadece okul varsa A da havuza girmez
  def test_site_at_poi_prefers_parking_then_nearest(): ...  # 150 m'de okul, 280 m'de otopark → otopark seçilir
  def test_site_at_poi_network_skips_detour(): ...  # kuş uçuşu 100 m ama tek yön yüzünden 90 s'de ulaşılan POI seçilmez; 40 s'de ulaşılan seçilir
  ```
- [ ] **Step 2:** `pytest test/test_candidates.py -q`. Beklenen: FAIL.
- [ ] **Step 3:** Implement et.
- [ ] **Step 4:** Testleri tekrar çalıştır. Beklenen: PASS. Gerçek veride şunlar raporlanır: havuz büyüklüğü, seçilen aday sayısı (havuz küçükse 150'den az olabilir, loglanır) ve adaylar arası minimum mesafe (≥ 400 m olmalı). Folium'da hızlı bir göz kontrolü yapılır: adaylar sadece merkezde mi toplanıyor?
- [ ] **Step 5:** Commit.

### Task 8: Distance matrix (İnanç + Buğra, 18 Ara)

**Files:** Create `src/opticharge/optimize/distance.py` · Test `test/test_distance.py`

**Interfaces:**
- **Consumes:**
  - `load_graph()` (T1).
  - `candidates.csv` (T7).
  - `existing_node_ids()` (T3).
  - `nodes.csv` içindeki `demand_pop` (T5).
- **Produces:**
  - `distance_matrix(G: nx.MultiDiGraph, demand_ids: list[int], facility_ids: list[int], weight: str = "travel_time") -> pd.DataFrame`. Index `demand_ids`, kolonlar `facility_ids`, değer = i'den j'ye en kısa süre.
  - Facility kolonları = adaylar ∪ mevcut istasyon node'ları. Senaryo A'da mevcut konfigürasyonu puanlamak için mevcut istasyonların da matriste olması gerekir.

**Algoritma (yön kritik):** Önce `R = ox.convert.to_digraph(G, weight=weight).reverse(copy=True)` hazırlanır. Sonra her facility `j` için `nx.single_source_dijkstra_path_length(R, j, weight=weight)` çalıştırılır. Ters graph'ta j'den i'ye olan mesafe, orijinalde i'den j'ye olan mesafedir. ~170 facility için birkaç saniye sürer.

- [ ] **Step 1: Failing tests**
  ```python
  def test_distance_matrix_respects_one_way():
      G = nx.MultiDiGraph(); G.add_edge("A", "B", travel_time=10); G.add_edge("B", "C", travel_time=50); G.add_edge("C", "A", travel_time=50)
      D = distance_matrix(G, ["A", "B"], ["B", "A"])
      assert D.loc["A", "B"] == 10 and D.loc["B", "A"] == 100
  def test_distance_matrix_finite_on_scc(): ...  # toy SCC → np.isfinite(D).all()
  ```
- [ ] **Step 2:** `pytest test/test_distance.py -q`. Beklenen: FAIL.
- [ ] **Step 3:** Implement et. Bir değer yoksa `np.inf` yaz. Çağıran taraf matrisin sonlu olduğunu assert eder.
- [ ] **Step 4:** Testleri tekrar çalıştır. Beklenen: PASS. Gerçek veriyle `dist_time.pkl` üretilir ve `|I| × |J|` loglanır.
  - Bu boyut **300 bin hücreyi geçerse** (ör. 2000 × 170) P-Median ağırlaşır. Önce T9'da süre ölçülür; p = 20'de 5 dakikayı aşıyorsa talep 300 m'lik grid hücrelerinde toplanır. Bu bir `config` ayarı olarak eklenir ve rapora not edilir.
- [ ] **Step 5:** Commit.

### Task 9: P-Median, MCLP, LSCP modelleri (İnanç + Buğra, 16 Ara toy verilerle, 19 Ara gerçek veriyle)

**Files:** Create `src/opticharge/optimize/models.py` · Test `test/test_models.py`

**Interfaces / Produces:**
```python
@dataclass
class SolveResult:
    open_ids: list[int]       # açılan facility'ler (fixed_open dahil)
    objective: float
    status: str               # pulp.LpStatus
    solve_s: float
    uncovered_ids: list       # MCLP/LSCP: kapsanamayan talep node'ları
solve_pmedian(D, demand: pd.Series, p: int, candidates: list | None = None, fixed_open: Iterable = ()) -> SolveResult
solve_mclp(D, demand, p: int, R_s: float, candidates=None, fixed_open=()) -> SolveResult
solve_lscp(D, demand, R_s: float, candidates=None, fixed_open=()) -> SolveResult
```
- `p` **toplam** açık facility sayısıdır (fixed_open dahil). Senaryo B'de p = mevcut + k verilir.
- `candidates=None` ise D'nin tüm kolonları kullanılır.
- `fixed_open` adayların içinde değilse adaylara eklenir.
- **Hata politikası:** Şu durumlarda `ValueError` fırlatılır, solver çağrılmaz:
  - `p < len(fixed_open)`,
  - `p > len(candidates ∪ fixed_open)`,
  - P-Median'da kullanılan D alt matrisinde sonlu olmayan değer olması.
  - Solver'ın kendi sonucu (`Infeasible`, `Not Solved`) ise `SolveResult.status`'e yazılır, istisna fırlatılmaz.
- `objective` birimleri: P-Median kişi·saniye, MCLP kapsanan kişi, LSCP açık istasyon sayısı (§2).

**Formülasyonlar** (i = talep, ağırlık a_i = `demand_pop`; j = aday; N_i = {j : d_ij ≤ R}):
- **P-Median:** min Σ a_i d_ij y_ij · s.t. Σ_j y_ij = 1 ∀i; y_ij ≤ x_j; Σ x_j = p; x_j ∈ {0, 1}; y_ij ∈ [0, 1] (sürekli; optimumda tamsayı çıkar).
- **MCLP** (Church & ReVelle 1974): max Σ a_i z_i · s.t. z_i ≤ Σ_{j∈N_i} x_j; Σ x_j = p; z_i ∈ [0, 1].
- **LSCP** (Toregas vd. 1971): min Σ x_j · s.t. Σ_{j∈N_i} x_j ≥ 1, ∀i, N_i ≠ ∅. N_i boş olan talep node'ları modele girmez; `uncovered_ids`'e yazılır.
- **Sabit açık:** `x_j.lowBound = 1` ∀j ∈ fixed_open.
- **Solver:** `pulp.PULP_CBC_CMD(msg=False, timeLimit=config.SOLVER_TIME_LIMIT_S)`. Durum `Optimal` değilse status'e yazılır.

- [ ] **Step 1: Failing tests.** Testlerde 5 talep × 4 aday toy instance kullanılır. Beklenen değerler `itertools.combinations` ile brute force hesaplanır:
  ```python
  def test_pmedian_matches_bruteforce(): assert set(solve_pmedian(D, a, p=2).open_ids) == brute_pmedian(D, a, 2)
  def test_mclp_matches_bruteforce(): assert solve_mclp(D, a, p=1, R_s=15).objective == pytest.approx(brute_mclp(D, a, 1, 15))
  def test_lscp_min_count(): assert len(solve_lscp(D, a, R_s=15).open_ids) == brute_lscp(D, a, 15)
  def test_lscp_excludes_uncoverable(): assert solve_lscp(D_with_far_node, a2, R_s=15).uncovered_ids == ["far"]
  def test_fixed_open_respected():
      r = solve_pmedian(D, a, p=3, fixed_open=["c4"]); assert "c4" in r.open_ids and len(r.open_ids) == 3
  def test_p_smaller_than_fixed_raises():
      pytest.raises(ValueError, solve_pmedian, D, a, p=1, fixed_open=["c1", "c2"])
  ```
- [ ] **Step 2:** `pytest test/test_models.py -q`. Beklenen: FAIL.
- [ ] **Step 3:** Implement et.
- [ ] **Step 4:** Testleri tekrar çalıştır. Beklenen: PASS. Gerçek veride p = 20 için üç modelin `solve_s` değeri ölçülür (Task 8'deki 5 dakika kuralı).
- [ ] **Step 5:** Commit.

### Task 10a: Evaluation metrikleri (İnanç + Buğra, 17–19 Ara, toy veriyle başlanabilir)

**Files:** Create `src/opticharge/evaluate/metrics.py` · Test `test/test_metrics.py`

**Interfaces / Produces:**
- `evaluate_configuration(open_ids: list, D: pd.DataFrame, demand: pd.Series, R_s: float) -> dict` → `{weighted_mean_time_s, max_time_s, coverage_pct}`. Her talep en yakın açık facility'ye atanır; `coverage_pct = 100 · Σ a_i[min_j d_ij ≤ R] / Σ a_i`.
- `match_stats(selected_xy: np.ndarray, existing_xy: np.ndarray, radii_m: list[float]) -> dict` → `{match_rate_500m, match_rate_1000m, mean_nn_dist_m}`. Koordinatlar EPSG:32635 metre. Eşleşme oranı = 500 m içinde seçilmiş bir yer olan mevcut istasyonların oranı.

- [ ] **Step 1: Failing tests**
  ```python
  def test_evaluate_configuration_toy():
      D = pd.DataFrame({"j1": [10, 400], "j2": [500, 100]}, index=["i1", "i2"]); a = pd.Series({"i1": 3, "i2": 1})
      m = evaluate_configuration(["j1"], D, a, R_s=300)
      assert m["weighted_mean_time_s"] == pytest.approx((3*10 + 1*400) / 4) and m["coverage_pct"] == pytest.approx(75)
  def test_coverage_never_exceeds_100(): ...
  def test_match_stats_toy():
      s = match_stats(np.array([[0, 0]]), np.array([[300, 0], [2000, 0]]), [500, 1000])
      assert s["match_rate_500m"] == 0.5 and s["mean_nn_dist_m"] == pytest.approx(1150)
  ```
- [ ] **Step 2:** `pytest test/test_metrics.py -q`. Beklenen: FAIL.
- [ ] **Step 3:** Implement et.
- [ ] **Step 4:** Testleri tekrar çalıştır. Beklenen: PASS.
- [ ] **Step 5:** Commit.

### Task 10b: Senaryo A ve B (İnanç + Buğra, 19 Ara)

**Files:** Create `src/opticharge/optimize/scenarios.py` · Test `test/test_scenarios.py`

**Interfaces:**
- **Consumes:**
  - `solve_*` (T9).
  - `evaluate_configuration`, `match_stats` (T10a).
  - `dist_time.pkl` (T8).
  - `stations.csv` (T3).
- **Produces:**
  - `run_scenario_a(D, demand, cand_ids, existing_ids, nodes: pd.DataFrame, R_s=config.COVER_R_S, scheme=config.MAIN_SCHEME) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]` döner `(results, metrics, compare)`.
    - p = `len(existing_ids)`. Çözülen modeller pmedian, mclp ve lscp.
    - Mevcut konfigürasyon da aynı `evaluate_configuration` ile puanlanır.
    - `nodes` (§2 `nodes.csv`) `node_id → lat, lon` araması içindir. `match_stats`'a giden koordinatlar buradan EPSG:32635'e çevrilir; mevcut istasyonlar için de snap edildikleri node'un koordinatı kullanılır.
  - `run_scenario_b(D, demand, cand_ids, existing_ids, nodes, k_values=config.K_NEW, R_s=config.COVER_R_S, scheme=config.MAIN_SCHEME) -> tuple[pd.DataFrame, pd.DataFrame]`.
    - Her k için pmedian ve mclp çözülür; `fixed_open=existing_ids`, `p=len(existing)+k`.
    - Ayrıca bir kez `fixed_open` ile LSCP çözülür. Bu, "hepsini R içinde kapsamak için gereken yeni istasyon sayısını" verir; LSCP satırlarında `k` = NaN.
  - Çıktılar §2'deki `results_A.csv`, `results_B.csv`, `metrics.csv`, `compare_A.csv`.

- [ ] **Step 1: Failing tests**
  ```python
  def test_scenario_b_keeps_existing_and_adds_k():
      res, _ = run_scenario_b(D, a, cands, existing_ids=["e1", "e2"], nodes=toy_nodes, k_values=[1, 2])
      for (model, k), g in res[res.model != "lscp"].groupby(["model", "k"]):
          assert {"e1", "e2"} <= set(g.node_id) and (~g.is_existing).sum() == k
  def test_scenario_b_lscp_keeps_existing_and_covers():
      res, met = run_scenario_b(D, a, cands, existing_ids=["e1", "e2"], nodes=toy_nodes, k_values=[1])
      assert {"e1", "e2"} <= set(res[res.model == "lscp"].node_id)
      assert met.loc[met.model == "lscp", "coverage_pct"].iloc[0] == pytest.approx(100)  # toy'da her talep kapsanabilir
  def test_scenario_a_p_equals_existing_count(): ...
  def test_optimized_not_worse_than_existing_pmedian():
      # Senaryo A'da optimize edilmiş P-Median'ın ortalama süresi, mevcut konfigürasyonun süresinden büyük olamaz
      # (mevcut node'lar adaylar içindeyse). Toy instance'ta doğrulanır.
  ```
- [ ] **Step 2:** `pytest test/test_scenarios.py -q`. Beklenen: FAIL.
- [ ] **Step 3:** Implement et.
- [ ] **Step 4:** Testleri tekrar çalıştır. Beklenen: PASS. Gerçek veriyle çıktılar üretilir. `compare_A.csv` raporun ana tablosu olur.
- [ ] **Step 5:** Commit.

### Task 11: Section 6 temel ağ metrikleri (Cumhur hesaplar, grafikleri Erdem çizer; 17–20 Ara)

**Files:** Create `src/opticharge/analysis/network_metrics.py` · Test `test/test_network_metrics.py`

**Interfaces / Produces:**
- `component_stats(G_raw) -> dict`: `n_weak, n_strong, largest_scc_nodes, largest_scc_share`.
- `degree_distribution(G) -> pd.DataFrame`: kolonlar `degree, count_in, count_out, count_total`.
- `shortest_path_stats(G, weight="travel_time") -> dict`: `avg_time_s, diameter_time_s, avg_length_m`. SCC üzerinde tüm çiftler hesaplanır, ~2.6k Dijkstra.
- `top_k_table(nodes: pd.DataFrame, k=10) -> pd.DataFrame`: her centrality için ilk 10 node ve yakın sokak adı (edge `name` attr'ından).
- Figürler (`outputs/figures/`, **Erdem çizer**, Cumhur verileri CSV olarak verir: `outputs/degree_distribution.csv`, `outputs/network_stats.json`):
  - `degree_hist.png` (in/out/total)
  - `centrality_hist.png` (3 panel)
  - `centrality_map_{btw,clo,deg}.png` (`ox.plot_graph`, node rengi = değer)
  - `example_shortest_path.png` (ör. liman → otogar arası rota)

- [ ] **Step 1: Failing tests**
  ```python
  def test_component_stats_toy():  # 2 SCC + 1 zayıf bileşen
      assert component_stats(G_toy) == {"n_weak": 1, "n_strong": 2, "largest_scc_nodes": 3, "largest_scc_share": 0.6}
  def test_degree_distribution_sums_to_n(): assert degree_distribution(G).count_total.sum() == G.number_of_nodes()
  ```
- [ ] **Step 2:** `pytest test/test_network_metrics.py -q`. Beklenen: FAIL.
- [ ] **Step 3:** Implement et.
- [ ] **Step 4:** Testleri tekrar çalıştır. Beklenen: PASS. Gerçek veride figürler üretilir; değerler rapor §3'e tablo olarak girer.
- [ ] **Step 5:** Commit.

### Task 12: Sensitivity analysis (İnanç + Buğra, 20 Ara; grafikleri Erdem çizer)

**Files:** Create `src/opticharge/analysis/sensitivity.py` · Test `test/test_sensitivity.py`

**Interfaces / Produces:**
- `jaccard(a: Iterable, b: Iterable) -> float`
- **12a:** `weight_sensitivity(nodes: pd.DataFrame, G: nx.MultiDiGraph, pool: pd.DataFrame, schemes=config.WEIGHT_SCHEMES, p: int = 20) -> pd.DataFrame`.
  - Her şema için `score_table` (T6) ve `select_candidates(..., scheme=s)` (T7) ile o şemanın adayları çıkarılır.
  - Ardından `distance_matrix(G, demand_ids, cands_s)` (T8) hesaplanır; her şemanın aday kümesi farklı olduğu için matris şema başına yeniden hesaplanır, birkaç saniye sürer. Sonra `solve_pmedian(D_s, demand, p)` (T9) çözülür.
  - Her şema çifti için iki karşılaştırma yapılır: (1) aday kümelerinin Jaccard örtüşmesi, (2) P-Median çözümlerinin Jaccard örtüşmesi. `demand` = `nodes.demand_pop[nodes.demand_pop > 0]`.
  - Çıktı `outputs/sensitivity_weights.csv` (§2 şeması) ve ısı haritası `figures/sens_weights.png`.
- **12b:** `pr_sweep(D, demand, cand_ids, p_values=config.P_SWEEP, r_values=config.R_SWEEP_S) -> pd.DataFrame`. Kolonlar `p, R_s, pmedian_mean_time_s, mclp_coverage_pct`. Çıktı `outputs/sensitivity_pR.csv`. Figürler:
  - `figures/elbow_pmedian.png`: p arttıkça ortalama süre; "kaç istasyon yeterli?" sorusunun cevabı.
  - `figures/coverage_vs_p.png`: her R için bir çizgi.

- [ ] **Step 1: Failing tests**
  ```python
  def test_jaccard(): assert jaccard([1, 2, 3], [2, 3, 4]) == pytest.approx(0.5)
  def test_pr_sweep_monotonic():  # toy instance
      df = pr_sweep(D, a, cands, [1, 2, 3], [15])
      assert df.pmedian_mean_time_s.is_monotonic_decreasing and df.mclp_coverage_pct.is_monotonic_increasing
  ```
- [ ] **Step 2:** `pytest test/test_sensitivity.py -q`. Beklenen: FAIL.
- [ ] **Step 3:** Implement et.
- [ ] **Step 4:** Testleri tekrar çalıştır. Beklenen: PASS. `P_SWEEP × R_SWEEP_S` = 28 MCLP ve 7 P-Median çözümü yapılır. P-Median uzun sürerse önce p ∈ {5, 10, 20, 30} ile başlanır.
- [ ] **Step 5:** Commit.

### Task 13: Haritalar ve figürler (Erdem; iskelet 16 Ara, final 20 Ara)

**Files:** Create `src/opticharge/visual/maps.py` · Test `test/test_maps.py`

**Kapsam:** Projedeki bütün görselleştirme Erdem'de. Haritaların yanında T11 grafikleri (`degree_hist`, `centrality_hist`, `centrality_map_*`, `example_shortest_path`; veri Cumhur'dan CSV/JSON) ve T12 grafikleri (`sens_weights`, `elbow_pmedian`, `coverage_vs_p`; veri `sensitivity_*.csv`) de burada çizilir. Kod `src/opticharge/visual/figures.py`.

**Interfaces / Produces:**
- `map_scores(nodes: pd.DataFrame, scores: pd.DataFrame, scheme="ahp") -> folium.Map`: node'lar skora göre renklenir (sıralı palet).
- `map_candidates(candidates: pd.DataFrame, stations: pd.DataFrame) -> folium.Map`
- `map_solution(results: pd.DataFrame, stations: pd.DataFrame, scenario: str, k: int | None = None, R_s: float | None = None) -> folium.Map`:
  - Her model ayrı bir `FeatureGroup` olur ve katman adı model adıdır (`pmedian`, `mclp`, `lscp`). Mevcut istasyonlar `existing` katmanında gösterilir. `LayerControl` eklenir; renkler §1'deki palet.
  - Senaryo B'de `k` verilir. O k'nın pmedian/mclp satırları ve (k'dan bağımsız olan) lscp satırları çizilir.
- `static_solution_png(G, results, stations, path: Path, k: int | None = None) -> None`: rapor için `ox.plot_graph` + scatter.
- Çıktılar: `outputs/maps/{scores,candidates,scenario_A}.html`, `outputs/maps/scenario_B_k{3,5,10}.html`, `outputs/figures/scenario_A.png` ve `outputs/figures/scenario_B_k5.png` (rapor için k = 5).

- [ ] **Step 1: Failing tests** (smoke)
  ```python
  def test_map_solution_layers():
      m = map_solution(toy_results_two_models, toy_stations, "A")
      names = [c.layer_name for c in m._children.values() if isinstance(c, folium.FeatureGroup)]
      assert {"pmedian", "mclp", "existing"} <= set(names)
  ```
- [ ] **Step 2:** `pytest test/test_maps.py -q`. Beklenen: FAIL.
- [ ] **Step 3:** Implement et. 16 Aralık'ta §2 şemasına uyan sahte CSV'lerle başla; gerçek dosyalar gelince sadece yolu değiştir.
- [ ] **Step 4:** Testi tekrar çalıştır. Beklenen: PASS. HTML'ler tarayıcıda açılıp kontrol edilir; PNG'ler raporda okunur olmalı (en az 150 dpi).
- [ ] **Step 5:** Commit.

### Task 14: Pipeline entegrasyonu ve uçtan uca çalıştırma (İnanç + Buğra, 19–21 Ara)

**Files:** Create `scripts/run_pipeline.py` · Modify `README.md` (çalıştırma talimatı)

**Interfaces / Produces:** `python scripts/run_pipeline.py --steps graph,sources,features,score,candidates,distance,optimize,sensitivity,figures`. Her adım §2'deki dosyaları okuyup yazar. `--steps` verilmezse hepsi çalışır. Bir adımın girdisi eksikse hangi adımın önce çalışması gerektiğini söyleyen bir hatayla durur.

- [ ] **Step 1:** Her task'ın `main()`'i bağlanır.
- [ ] **Step 2:** `pytest -q -m "not network"` çalıştırılır. Beklenen: tüm testler geçer.
- [ ] **Step 3:** 21 Aralık'ta **temiz klonda** (yeni venv, `data/processed` boş) uçtan uca çalıştırma yapılır. Toplam süre ve her dosyanın satır sayısı README'ye yazılır.
- [ ] **Step 4:** Kontrol listesi:
  - `nodes.csv` satır sayısı = SCC node sayısı.
  - `candidates` ≤ 150 ve aralarındaki min mesafe ≥ 400 m.
  - `dist_time` tamamen sonlu.
  - `metrics.csv` içinde her satırın status'u `Optimal`.
  - `coverage_pct` ≤ 100.
  - Senaryo B sonuçlarında mevcut istasyonların hepsi var.
- [ ] **Step 5:** Commit (yerel). Bu andan sonra code freeze.

### Task 15: Rapor ve sunum (İnanç editör, Erdem sunum; 21–22 Ara)

**Rapor iskeleti** (bölüm sahibi):
1. **Giriş ve problem** (İnanç + Buğra): amaç, iki senaryo, Bandırma'nın seçilme sebebi.
2. **Veri** (Mustafa + Cumhur):
   - OSM/OSMnx, POI etiketleri ve sayıları.
   - **EPDK API:** endpoint, GET + JSON body, rate limit, 2026-12-15 snapshot'ı, 17.394 kayıt, Bandırma filtresi (24 → 23 → 22 halka açık → ~20 node). ŞRJ/9124'ün neden dışlandığı da yazılır.
   - WorldPop (yıl, çözünürlük) ve TÜİK ile sağlama.
3. **Ağ modeli ve temel metrikler** (Cumhur):
   - Node/edge tanımı. Directed, weighted (`travel_time`), homogeneous.
   - **Node bir proxy'dir:** "bu kavşağın yakınına istasyon" anlamına gelir.
   - SCC ile kaç node atıldı.
   - Degree distribution, connected components, shortest path, üç centrality (tablo ve harita).
4. **Uygunluk skoru ve aday seçimi** (İnanç + Buğra): feature'lar, 300 m buffer, log1p + min-max, eşit baseline, AHP matrisi + CR (He vd. 2023, Alkan vd. 2023, Güler & Yomralıoğlu 2020), spatial thinning.
5. **Optimizasyon modelleri** (İnanç + Buğra):
   - P-Median, MCLP, LSCP formülleri.
   - **Düzeltme notu:** Proposal'da MCLP "minimum istasyonla tam kapsama" diye tanımlanmıştı. Bu LSCP'dir (Toregas 1971), MCLP ise sabit p ile kapsanan talebi maksimize eder (Church & ReVelle 1974). İkisi de çözüldü.
6. **Sonuçlar** (İnanç + Buğra, figürler Erdem): Senaryo A (`compare_A` tablosu + harita), Senaryo B (k = 3/5/10 kazanımları + LSCP).
7. **Sensitivity** (İnanç + Buğra, figürler Erdem): ağırlık örtüşmesi, elbow, coverage–p eğrileri.
8. **Tartışma, kısıtlar, sonuç** (İnanç + Buğra):
   - Talep, EV sahipliği değil yerleşik nüfus. Mahalle bazında EV sahipliği verisi yok; il geneli bir oranla çarpmak bütün node'ları aynı katsayıyla ölçekler, seçilen yerleri değiştirmez. Bu yüzden yaklaşık hesap yapılmadı.
   - Hızlar OSM'deki yol hızları; trafik ve yoğun saat hesaba katılmadı.
   - Dönüş yasakları ve POI girişleri modellenmedi: OSMnx dönüş kısıtlarını kullanmıyor, OSM'de POI giriş kapıları çoğunlukla yok. İstasyon yerleştirmede yol üzerinden erişim süresi kullanılarak etkisi azaltıldı.
   - OSM eksikliği ve EPDK koordinat hataları.
   - Kapasite ve maliyet modellenmedi.
   - Node bir proxy.
   - Gelecek çalışma.

Kaynakça (İnanç toplar):
- He vd. 2023, IEEE ITSC, DOI 10.1109/ITSC57777.2023.10422282 (arXiv sürümü değil).
- Alkan vd. 2023, DOI 10.28948/ngumuh.1189242.
- Güler & Yomralıoğlu 2020, DOI 10.1080/19475683.2020.1737226.
- Church & ReVelle 1974; Toregas vd. 1971; Hakimi 1964.
- OSMnx (Boeing), NetworkX, PuLP.

**Sunum** (~12 slayt, Erdem):
1. Başlık
2. Problem ve iki senaryo
3. Veri kaynakları
4. Ağ modeli + temel metrikler
5. Skor + AHP
6. Aday haritası
7. Modeller (P-Median / MCLP / LSCP)
8. Senaryo A: biz vs gerçek
9. Senaryo B: +k
10. Sensitivity
11. Kısıtlar
12. Sonuç + canlı Folium demosu

Her kişi kendi bölümünü sunar. Prova 22 Aralık'ta.

---

## 5. Riskler ve yedekler

| Risk | Erken işaret | Yedek plan |
|---|---|---|
| EPDK rate limit (saatte 1) | 429 / boş cevap | 2026-12-15 snapshot'ını kullan (İnanç'ta) |
| WorldPop linki/indirme sorunu | 16 Ara akşamı raster yok | 2020 constrained sürümü; o da yoksa TÜİK mahalle nüfusu, mahalle merkezlerini en yakın node'a atayarak |
| rasterio/GDAL kurulumu (Windows) | `pip install` hatası | Python 3.12 + hazır wheel; olmazsa `conda install -c conda-forge rasterio rasterstats` |
| P-Median yavaş | p = 20'de > 5 dk | Talep 300 m grid'de toplanır (T8) veya aday sayısı 100'e düşürülür |
| Hastane/POI sayısı çok az | T2 sayıları | `amenity=clinic` eklenir (ekip kararı), sabit kolon NaN'ı T6 testiyle zaten kapalı |
| Adaylar merkezde kümelenir | T7 harita kontrolü | `MIN_SPACING_M` 500'e çıkarılır |
| Entegrasyon son güne kalır | 19 Ara'da `run_pipeline` çalışmıyor | Sözleşme dosyaları sahte veriyle 16 Ara'dan beri test ediliyor; 20 Ara akşamı ara entegrasyon yapılır |
| PR'lar birikir, `main` geride kalır | 17 Ara'da `main`'de `nodes.csv` üreten kod yok | PR'lar küçük tutulur ve aynı gün birleştirilir. Büyük veri dosyaları (`nodes.csv`, `scores.csv`, `candidates.csv`) ayrıca Drive'a konur |
| `nearest_nodes` ImportError | T3/T4/T7'de `scikit-learn` hatası | `pip install scikit-learn` (T0a'da listede) |
