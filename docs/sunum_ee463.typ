#set document(
  title: "EE 463 - ROS 2 Jazzy + Gazebo Cart-Pole Sunumu",
  author: "Bora Toker",
)

#let ink = rgb("#09090B")
#let muted = rgb("#52525B")
#let subtle = rgb("#A1A1AA")
#let line-gray = rgb("#D4D4D8")
#let surface = rgb("#F4F4F5")
#let crimson = rgb("#B91C1C")
#let crimson-soft = rgb("#FEF2F2")

#set page(
  paper: "presentation-16-9",
  margin: (top: 12mm, bottom: 11mm, left: 15mm, right: 15mm),
  fill: white,
  footer: context {
    let pg = counter(page).get().first()
    if pg > 1 {
      block(
        width: 100%,
        inset: (top: 3mm),
        stroke: (top: 0.4pt + line-gray),
      )[
        #set text(font: "IBM Plex Mono", size: 7.5pt, fill: muted)
        #grid(
          columns: (1fr, auto, 1fr),
          align(left)[EE 463 · ROS 2 Jazzy + Gazebo Cart-Pole],
          align(center)[İYTE · Elektronik ve Haberleşme Mühendisliği],
          align(right)[#pg / #counter(page).final().first()],
        )
      ]
    }
  },
)

#set text(
  font: "IBM Plex Sans",
  size: 9.5pt,
  fill: ink,
  lang: "tr",
  number-type: "lining",
  number-width: "tabular",
)
#set par(leading: 0.6em)

// Helper: slide header
#let slide-header(section-num, section-label, title) = {
  grid(
    columns: (1fr, auto),
    align: bottom,
    [
      #text(font: "IBM Plex Mono", size: 7.5pt, weight: "medium", fill: crimson, tracking: 0.08em)[
        #section-num · #upper(section-label)
      ]
      #v(1.2mm)
      #text(size: 18pt, weight: "bold", fill: ink, tracking: -0.02em)[#title]
    ],
    text(font: "IBM Plex Mono", size: 7.5pt, fill: subtle)[Bora Toker],
  )
  v(1.8mm)
  line(length: 100%, stroke: 0.9pt + ink)
  v(3mm)
}

// Helper: clean technical table (column-ruled 0.4pt, Carbon style)
#let tech-table(columns, align: left, headers, rows) = {
  table(
    columns: columns,
    align: align,
    stroke: (x, y) => (
      top: if y == 0 { 1.1pt + ink } else if y == 1 { 0.8pt + ink } else { 0.35pt + line-gray },
      bottom: if y == rows.len() { 1.1pt + ink } else { 0.35pt + line-gray },
      left: if x == 0 { none } else { 0.35pt + line-gray },
      right: none,
    ),
    inset: (x: 2.5mm, y: 1.55mm),
    fill: (x, y) => if y == 0 { surface } else { none },
    table.header(
      ..headers.map(h => text(size: 8pt, weight: "semibold", fill: ink)[#h]),
    ),
    ..rows.flatten(),
  )
}

// Helper: monospace code block
#let code-box(body) = {
  block(
    width: 100%,
    fill: surface,
    stroke: (left: 2pt + ink, rest: 0.4pt + line-gray),
    inset: (x: 3.5mm, y: 2.5mm),
  )[
    #set text(font: "IBM Plex Mono", size: 8pt, fill: ink)
    #body
  ]
}

// Helper: architecture node box
#let arch-node(title, sub, accent: false) = {
  box(
    width: 100%,
    stroke: if accent { 1.1pt + crimson } else { 0.8pt + ink },
    fill: if accent { crimson-soft } else { white },
    inset: (x: 3mm, y: 3.2mm),
  )[
    #align(center)[
      #text(font: "IBM Plex Mono", size: 8.2pt, weight: "semibold", fill: if accent { crimson } else { ink })[#title]
      #v(1mm)
      #text(size: 7.4pt, fill: muted)[#sub]
    ]
  ]
}

// ============================================================
// SLIDE 1: KAPAK
// ============================================================
#v(18mm)
#text(font: "IBM Plex Mono", size: 8.5pt, weight: "medium", fill: crimson, tracking: 0.1em)[
  EE 463 · INTRODUCTION TO ROBOTICS · İYTE
]
#v(4mm)
#text(size: 31pt, weight: "bold", fill: ink, tracking: -0.025em)[
  ROS 2 Jazzy + Gazebo Cart-Pole
]
#v(1.5mm)
#text(size: 20pt, weight: "regular", fill: muted, tracking: -0.015em)[
  Model Tabanlı Kontrol ve Pekiştirmeli Öğrenme Karşılaştırması
]
#v(8mm)
#line(length: 100%, stroke: 1.2pt + ink)
#v(5mm)
#grid(
  columns: (1.2fr, 1fr, 1.4fr),
  column-gutter: 8mm,
  [
    #text(font: "IBM Plex Mono", size: 7.5pt, fill: subtle)[HAZIRLAYAN]
    #v(1mm)
    #text(size: 10.5pt, weight: "semibold")[Bora Toker]
    #linebreak()
    #text(size: 8.5pt, fill: muted)[Elektronik ve Haberleşme Müh.]
  ],
  [
    #text(font: "IBM Plex Mono", size: 7.5pt, fill: subtle)[ORTAM]
    #v(1mm)
    #text(size: 10pt, weight: "medium")[Ubuntu 24.04 · ROS 2 Jazzy]
    #linebreak()
    #text(size: 8.5pt, fill: muted)[Gazebo Harmonic · CycloneDDS]
  ],
  [
    #text(font: "IBM Plex Mono", size: 7.5pt, fill: subtle)[KAYNAK KOD]
    #v(1mm)
    #text(font: "IBM Plex Mono", size: 8.5pt, weight: "medium")[github.com/bora-toker/ee463-ros2-rl]
    #linebreak()
    #text(size: 8.2pt, fill: muted)[Temel: Wiktor-99/reinforcement_learning_playground]
  ],
)

// ============================================================
// SLIDE 2: AMAÇ VE SİSTEM MİMARİSİ
// ============================================================
#pagebreak()
#slide-header("01", "Sistem Mimarisi", "ROS 2 Jazzy ve Gazebo Kapalı Çevrim Yapısı")

Projenin amacı, ters sarkaç (cart-pole) üzerinde klasik ve öğrenme tabanlı kontrolcüleri aynı Gazebo Harmonic fizik motorunda çalıştırmak ve ROS 2 haberleşme altyapısını uygulamalı olarak doğrulamaktır. Fiziksel model `cart_pole.urdf.xacro` dosyasında tanımlıdır.

#v(3mm)

// Architecture Diagram
#block(
  width: 100%,
  stroke: 0.5pt + line-gray,
  inset: (x: 4mm, y: 4mm),
  fill: surface,
)[
  #grid(
    columns: (1fr, 8mm, 0.9fr, 8mm, 1.05fr, 8mm, 0.95fr),
    align: horizon,
    arch-node("Gazebo Harmonic", "Fizik motoru & URDF\n(m_c, m_p, l, I_p)"),
    align(center)[#text(font: "IBM Plex Mono", size: 11pt, fill: ink)[↔]],
    arch-node("ros_gz_bridge", "/joint_states\n/effort_cmd"),
    align(center)[#text(font: "IBM Plex Mono", size: 11pt, fill: ink)[↔]],
    arch-node("Kontrolcü Düğümü", "Pole Pl. / LQR\nPG / DQN / PPO", accent: true),
    align(center)[#text(font: "IBM Plex Mono", size: 11pt, fill: ink)[→]],
    arch-node("Darbe Enjektörü", "Sadece testte: u_ctrl + u_dist\n(effort_cmd_ctrl)"),
  )
  #v(2.5mm)
  #align(center)[
    #box(stroke: (top: 0.5pt + muted), inset: (top: 1.5mm))[
      #text(font: "IBM Plex Mono", size: 7.5pt, fill: muted)[
        Yardımcı Servis: /restart_sim_service (std_srvs/srv/Empty)  ·  Gözlemci: state_publisher (x, θ, dx/dt, dθ/dt)
      ]
    ]
  ]
]

#v(3.5mm)

#grid(
  columns: (1fr, 1fr),
  column-gutter: 8mm,
  [
    #text(font: "IBM Plex Mono", size: 7.8pt, weight: "semibold", fill: ink)[ÇALIŞMA ORTAMI (VMWARE)]
    #v(2mm)
    #tech-table(
      (1fr, 1.2fr),
      ([Bileşen], [Değer]),
      (
        ([İşletim Sistemi], [Ubuntu 24.04.5 LTS]),
        ([Kaynak], [4 vCPU · 7.7 GiB RAM]),
        ([Middleware], [`rmw_cyclonedds_cpp`]),
        ([Paket Sayısı], [7 ROS 2 paketi (`colcon`)]),
      ),
    )
  ],
  [
    #text(font: "IBM Plex Mono", size: 7.8pt, weight: "semibold", fill: ink)[URDF FİZİK PARAMETRELERİ]
    #v(2mm)
    #tech-table(
      (1fr, 1.2fr),
      ([Parametre], [Değer]),
      (
        ([Araba / Sarkaç Kütlesi], [`m_c = 1.006 kg`, `m_p = 0.455 kg`]),
        ([Kol Uzunluğu / Atalet], [`l = 0.435 m`, `I_p = 0.0441 kg·m²`]),
        ([Sönüm Katsayısı], [`0.05` (eklem sönümü)]),
        ([Fiziksel Sınırlar], [`x ∈ [-0.568, 0.775] m`, `θ ∈ ±1.4 rad`]),
      ),
    )
  ],
)

// ============================================================
// SLIDE 3: ORİJİNAL REPODAKİ HATALAR VE DÜZELTMELER
// ============================================================
#pagebreak()
#slide-header("02", "Altyapı Düzeltmeleri", "Orijinal Kodda Tespit Edilen ve Giderilen Sorunlar")

`Wiktor-99` reposu ROS 2 Jazzy ve VMware üzerinde doğrudan ayağa kalkmıyordu. Simülasyon ve kontrol düğümlerinde yapılan üç temel müdahale ile deterministik sıfırlama ve akıcı görselleştirme sağlandı.

#v(5mm)

#tech-table(
  (1.15fr, 1.4fr, 1.45fr),
  ([Dosya / Katman], [Tespit Edilen Hata], [Uygulanan Çözüm]),
  (
    (
      [`simulation_control_node.cpp`],
      [Constructor içinde iç içe düğüm oluşturma ve başlatılmamış future nedeniyle deadlock; `/restart_sim_service` hiç kayıt edilmiyordu.],
      [`robot_description` aboneliği (`transient_local`) ana düğüme alındı. Servis constructor'da hemen oluşturuldu; `std::this_thread::sleep_for` kullanıldı.],
    ),
    (
      [`cart_pole_learning_control_node.py`],
      [Timer callback içinde bloklayıcı `wait_for_service()` çağrısı, `SingleThreadedExecutor` döngüsünü tamamen kilitliyordu.],
      [Bloklayıcı döngü kaldırılıp non-blocking `service_is_ready()` kontrolüne geçildi. TF ağırlıkları `.npz` formatıyla kaydedildi.],
    ),
    (
      [`cart_pole.launch.py`],
      [VMware üzerinde varsayılan `ogre2` motoru düz gri ekran ve yüksek gecikme üretiyordu. RL eğitiminde GUI kararsızdı.],
      [`headless:=true` (`-s -r`) argümanı eklendi. GUI modunda akıcı görüntü için `--render-engine ogre` kullanıldı.],
    ),
  ),
)

#v(6mm)

#block(
  width: 100%,
  stroke: (left: 2.5pt + ink),
  inset: (left: 4mm, top: 1mm, bottom: 1mm),
)[
  #text(size: 9pt, fill: ink)[
    #strong[Tekrarlanabilirlik Notu:] Tüm kurulum ve derleme adımları `docs/VM_REPRODUCIBILITY_GUIDE.md` dosyasında kayıtlıdır. Sanal makine (`~/ros2_ws`) içinde ayrı Git geçmişi tutulmaz; Windows reposu tek kaynak (single source of truth) olarak kullanılır.
  ]
]

// ============================================================
// SLIDE 4: KONTROLCÜLER
// ============================================================
#pagebreak()
#slide-header("03", "Kontrolcüler", "Orijinal ve Eklenen 5 Kontrolcü Yapısı")

Deneylerde üç farklı kontrol yaklaşımı karşılaştırıldı: doğrusallaştırılmış model tabanlı kontrol (Pole Placement ve LQR), kesikli aksiyonlu klasik TF ağları (Policy Gradient ve DQN) ve sürekli aksiyonlu modern PPO ajanı.

#v(2.5mm)

#tech-table(
  (1.25fr, 0.7fr, 0.65fr, 0.9fr, 1.5fr),
  ([Kontrolcü], [Kaynak], [Frekans], [Aksiyon], [Mimari / Eğitim Özeti]),
  (
    (
      [Pole Placement],
      [Orijinal],
      [`10 Hz`],
      [Sürekli (sınırsız)],
      [Doğrusallaştırılmış model üzerinde sabit kutup atama (`linear_approximation_control_node`).],
    ),
    (
      [Policy Gradient],
      [Orijinal\*],
      [`20 Hz`],
      [Kesikli `±10 N`],
      [TF 4×256 `elu` + `sigmoid`; Sim-to-Gazebo ile 45 iter × 15 bölüm eğitildi (`.npz` ağırlık).],
    ),
    (
      [DQN],
      [Orijinal\*],
      [`20 Hz`],
      [Kesikli `±10 N`],
      [TF 4×32 `elu` + 2 çıkış; 180 bölüm eğitildi, en iyi bölüm 106 adım (`.npz` ağırlık).],
    ),
    (
      [LQR],
      [#text(fill: crimson, weight: "semibold")[Eklendi]],
      [`50 Hz`],
      [Sürekli (sınırsız)],
      [Sonsuz ufuklu optimal geri besleme; $Q = "diag"(10, 100, 1, 10)$, $R = 0.1$, $K = [-10.0, -92.7, -13.0, -23.9]$.],
    ),
    (
      [PPO RL],
      [#text(fill: crimson, weight: "semibold")[Eklendi]],
      [`50 Hz`],
      [Sürekli `±50 N`],
      [Stable-Baselines3 PPO; URDF ile eşleşen RK4 Euler-Lagrange ortamında `±8–18 N` darbe ile 100k adım eğitim.],
    ),
  ),
)

#v(2mm)
#text(size: 7.3pt, fill: muted)[
  \*Orijinal repoda ağırlık kaydetme/yükleme yoktu; `mode` (`auto`/`eval`/`train`) parametresi ve `.npz` ağırlık yükleme desteği sonradan eklendi. Repoda ayrıca basit kural tabanlı `cart_pole_basic_policy_node` bulunur.
]

#v(2.5mm)

#code-box[
  #strong[Sim-to-Gazebo Yaklaşımı:] PPO ajanı Gazebo'yu 100k kez resetlemenin yavaşlığı ve kararsızlığı nedeniyle önce Python'da URDF parametreleriyle birebir eşleşen doğrusal olmayan Euler-Lagrange modelinde eğitildi, ardından ağırlıkları (`ppo_cartpole.zip`) zero-shot olarak 50 Hz ROS 2 düğümüne yüklendi.
]

// ============================================================
// SLIDE 5: TEST DÜZENEĞİ VE TEST A (0 N)
// ============================================================
#pagebreak()
#slide-header("04", "Test Düzeneği & Stabilite", "Adil Benchmark Protokolü ve Sıfır Darbe Testi (Test A)")

#grid(
  columns: (0.95fr, 1.45fr),
  column-gutter: 6mm,
  align: horizon,
  [
    #text(font: "IBM Plex Mono", size: 7.8pt, weight: "semibold", fill: ink)[UYGULANAN PROTOKOL]
    #v(2mm)
    Her kontrolcü `-r effort_cmd:=effort_cmd_ctrl` ile yeniden eşlenir. Benchmark düğümü bu sinyali okuyup dış darbeyi toplar:
    #v(2mm)
    #align(center)[
      $ u_"toplam" (t) = u_"ctrl" (t) + u_"dist" (t) $
    ]
    #v(2mm)
    Kayıt, kontrolcü ısındıktan (`ctrl_u_received`) hemen sonra `/restart_sim_service` çağrılarak tüm modeller için $t = 0, x = 0, theta = 0$ anında başlar.
    #v(2.5mm)
    #tech-table(
      (0.8fr, 1.4fr),
      ([Kural], [Tanım]),
      (
        ([Tekrar], [$N = 3$ bağımsız koşu (`mean ± std`)]),
        ([Test B], [$12 "N" times 0.15 "s" = 1.8 "N"dot"s"$ darbe]),
        ([Test C], [$5$–$30 "N"$ arası $0.15 "s"$ tarama]),
        ([FAIL], [$|theta| >= 1.35 "rad"$ olduğunda sıfırlamadan bağımsız başarısız]),
      ),
    )
  ],
  [
    #image("../results/testA_stability.png", width: 100%)
    #v(1mm)
    #align(center)[
      #text(size: 7.5pt, fill: muted)[Şekil 1: Test A (`0 N`, 4 s) — Dört kontrolcü dengede kalırken DQN açıyı koruyamadı.]
    ]
  ],
)

// ============================================================
// SLIDE 6: TEST B (12 N BOZUCU ETKİ)
// ============================================================
#pagebreak()
#slide-header("05", "Bozucu Etki Yanıtı", "Test B — Toplamalı 12 N × 0.15 s Darbe Karşılaştırması")

#align(center)[
  #image("../results/testB_disturbance_12N.png", height: 66%)
]
#v(1mm)
#grid(
  columns: (1fr, 1fr, 1fr),
  column-gutter: 5mm,
  [
    #text(font: "IBM Plex Mono", size: 7.5pt, fill: crimson)[POLE PLACEMENT (10 Hz)]
    #linebreak()
    #text(size: 8pt, fill: muted)[3/3 kurtardı; tepe açı `11.56°`, ray kayması `0.540 m`, yerleşme `2.11 s`.]
  ],
  [
    #text(font: "IBM Plex Mono", size: 7.5pt, fill: ink)[LQR (50 Hz)]
    #linebreak()
    #text(size: 8pt, fill: muted)[3/3 kurtardı; en düşük kontrol enerjisi `27.40 N²·s`, tepe açı `4.77°`.]
  ],
  [
    #text(font: "IBM Plex Mono", size: 7.5pt, fill: ink)[PPO RL (50 Hz)]
    #linebreak()
    #text(size: 8pt, fill: muted)[3/3 kurtardı; en düşük tepe açı `1.29°` ve yerleşme `0.03 s`.]
  ],
)

// ============================================================
// SLIDE 7: TEST C & SAYISAL ÖZET TABLOSU
// ============================================================
#pagebreak()
#slide-header("06", "Dayanım Sınırı", "Test C (5–30 N) ve Doğrulanmış Özet Metrikler")

#align(center)[
  #image("../results/testC_max_disturbance.png", height: 36%)
]

#v(2mm)

#tech-table(
  (1.5fr, 0.55fr, 0.65fr, 0.9fr, 0.9fr, 0.85fr, 0.9fr, 0.65fr),
  align: (left, center, center, right, right, right, right, center),
  ([Kontrolcü], [Test A], [Test B], [Tepe $|theta|$ (°)], [Tepe $|x|$ (m)], [$t_s$ (s)], [Enerji (N²·s)], [Test C]),
  (
    (
      [Pole Placement (10 Hz)],
      [PASS],
      [3/3],
      [`11.56 ± 0.23`],
      [`0.540 ± 0.016`],
      [`2.11 ± 0.02`],
      [`40.91 ± 2.12`],
      [`10 N`],
    ),
    (
      [Policy Gradient (20 Hz)],
      [PASS],
      [#text(fill: crimson)[0/3]],
      [—],
      [—],
      [—],
      [—],
      [`0 N`],
    ),
    (
      [DQN (20 Hz)],
      [#text(fill: crimson)[FAIL]],
      [#text(fill: crimson)[0/3]],
      [—],
      [—],
      [—],
      [—],
      [`0 N`],
    ),
    (
      [LQR (50 Hz)],
      [PASS],
      [3/3],
      [`4.77 ± 0.05`],
      [`0.139 ± 0.001`],
      [`1.25 ± 0.02`],
      [#strong[`27.40 ± 0.44`]],
      [`30 N+`],
    ),
    (
      [PPO RL (50 Hz)],
      [PASS],
      [3/3],
      [#strong[`1.29 ± 0.02`]],
      [#strong[`0.025 ± 0.001`]],
      [#strong[`0.03 ± 0.00`]],
      [`29.26 ± 1.44`],
      [`30 N+`],
    ),
  ),
)

#v(2.5mm)
#text(size: 7.5pt, fill: muted)[
  Kaynak: `results/benchmark_v2_summary.csv` · Tüm sayılar 3 tekrar üzerinden ortalama ± standart sapma olarak verilmiştir. Test B ve Test C darbe süresi `0.15 s` sabittir. `30 N+`, test tavanı olan `30 N` değerini geçtiğini gösterir.
]

// ============================================================
// SLIDE 8: SONUÇ VE CANLI DEMO AKIŞI
// ============================================================
#pagebreak()
#slide-header("07", "Sonuç & Demo", "Temel Çıkarımlar ve Canlı Gazebo Gösterimi")

#grid(
  columns: (1.05fr, 1.15fr),
  column-gutter: 8mm,
  [
    #text(font: "IBM Plex Mono", size: 7.8pt, weight: "semibold", fill: ink)[MÜHENDİSLİK ÇIKARIMLARI]
    #v(2.5mm)
    #strong[1. Enerji Verimliliği:] LQR (`50 Hz`), `27.40 N²·s` ile en düşük kontrol enerjisini harcadı. `Q` ve `R` matrisleri üzerinden maliyet analitik olarak ayarlanabildiği için yumuşak ve öngörülebilir tepki verir.
    #v(3mm)
    #strong[2. Bozucuya Dayanım:] PPO RL (`50 Hz`), rastgele `±8–18 N` darbelerle eğitildiği için `12 N` itkide açıyı `1.29°` içinde tutup `0.03 s` içinde toparladı. Maliyeti LQR'a göre yaklaşık `%6.8` daha fazla enerjidir (`29.26 N²·s`).
    #v(3mm)
    #strong[3. Kesikli RL Sınırı:] Orijinal PG ve DQN düğümleri `20 Hz` hızında ve `±10 N` kesikli aksiyonla çalışır. `12 N` darbenin aktüatör tavanını aşması ve bang-bang salınımı nedeniyle testte devrildiler.
  ],
  [
    #text(font: "IBM Plex Mono", size: 7.8pt, weight: "semibold", fill: ink)[CANLI DEMO KOMUTLARI]
    #v(2.5mm)
    #code-box[
      #text(fill: muted)[\# 1. Gazebo GUI + Bridge + Reset Servisi] \
      ros2 launch cart_pole_bringup cart_pole.launch.py \
      \
      #text(fill: muted)[\# 2. LQR kontrolcü] \
      ros2 run cart_pole_model_based_controller lqr_control_node \
      \
      #text(fill: muted)[\# 3. PPO RL kontrolcü] \
      ros2 run cart_pole_reinforcement_learning cart_pole_ppo_node \
      \
      #text(fill: muted)[\# 4. Simülasyonu başa sar] \
      ros2 service call /restart_sim_service std_srvs/srv/Empty
    ]
    #v(3mm)
    #text(size: 8.2pt, fill: muted)[
      Gazebo arayüzündeki #strong[Apply Force and Torque] eklentisiyle arabaya doğrudan yanal kuvvet uygulanıp LQR ve PPO tepkisi canlı olarak gösterilebilir.
    ]
  ],
)

#v(8mm)
#line(length: 100%, stroke: 0.6pt + line-gray)
#v(2.5mm)
#grid(
  columns: (1fr, auto),
  text(font: "IBM Plex Mono", size: 7.8pt, fill: muted)[Depo: github.com/bora-toker/ee463-ros2-rl (branch: jazzy)],
  text(font: "IBM Plex Mono", size: 7.8pt, fill: ink)[Teşekkürler — Sorular?],
)
