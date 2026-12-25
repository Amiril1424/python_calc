# Persamaan momen d_st = 3: panduan backend

Gunakan **`equations` dari objek yang sedang dicetak**. Untuk tabel Pole, ambil
`load_rows` dan `equations` dari satu entry `evaluated_positions` yang sama.
Jangan menyusun ulang nomor P dari `numbered_output`: urutan template Case 3
lama berbeda dari urutan tabel dinamis.

Panduan ini berlaku untuk d_st = 3, arah straight 90°. Persamaan menjelaskan
hasil engine; backend tidak perlu menjalankan teks rumus atau menghitung ulang
momen. Lihat juga [panduan integrasi output](standard_3_output_integration_guide.md).

## Perubahan calculation d_st = 3

**Yang berubah adalah lengan momen angin badan Arm di tumpuan Arm.** Sebelumnya
berat dan angin sama-sama memakai setengah panjang aktual. Sekarang berat tetap
memakai panjang aktual, sedangkan angin memakai panjang yang tidak tertutup
objek. Luas terpapar angin sebelumnya sudah memakai panjang terekspos.

| Komponen | Lengan momen berat (`horizontal_load_distance_m`) | Lengan momen angin (`wind_load_distance_m`) |
|---|---|---|
| Badan Arm, `objects[0]` | `total_length_m / 2` | `exposed_length_m / 2` |
| Objek terpasang, `objects[1:]` | Jarak horizontal ke titik kerja objek | Jarak yang sama |

Contoh: panjang aktual 2,700 m dan panjang terekspos 2,370 m. Lengan berat
tetap 1,350 m, sedangkan lengan angin menjadi 1,185 m. Untuk satu badan Arm
dengan beban angin depan 851,9 N, momen anginnya berubah dari 1.150,1 menjadi
1.009,5 N·m. Jika kedua panjang sama, hasilnya tidak berubah.

Engine membulatkan lengan ke 3 desimal dalam meter, lalu setiap momen ke
1 desimal dalam N·m sebelum dijumlahkan. Beban yang masuk perkalian sudah
termasuk kuantitas. Perubahan ini dapat memengaruhi momen gabungan, tegangan
dan status keselamatan **Arm**. Lengan angin terhadap Pole tetap dihitung dari
tinggi pemasangan Arm ke titik evaluasi. Rumus Pole, Opening Part, dan standar
lain tidak berubah.

### Alur dari calculation ke JSON

1. [ArmPartCalculator._calculate_object()](../calculation/arm_calculator.py)
   menghitung kedua lengan dan momen lokal. `ArmPartCalculator.calculate()`
   menjumlahkan momen tiap objek dan memeriksa keselamatan Arm.
2. [ArmObjectCalculationResult](../calculation/result.py) menyimpan kedua
   jarak secara terpisah. `Standard34DirectionResult` juga menyediakan dua
   komponen momen Pole agar mapper tidak perlu menguranginya dari momen gabungan.
3. [Standard34CalculationWorkflow._direction_result()](../calculation/standard_34_workflow.py)
   mengisi `ordinary_wind_moment_x_nm` (angin biasa) dan
   `wire_tension_moment_y_nm` (tension OHW bertanda). Pada report straight 90°,
   mapper memakai komponen pertama untuk Mp dan nilai absolut komponen kedua
   untuk `totals.wire_tension_moment_nm`. Momen gabungan tetap berasal dari
   `combined_wind_moment_nm`.
4. [Standard3OutputMapper](../application/output/standard_3.py) meneruskan
   jarak ke `arms[].objects[]` dan menyusun baris beban tiap Arm secara terpisah.
   [Generator persamaan](../application/output/equations.py) memakai hasil itu
   untuk menyusun simbol dan teks, tanpa menghitung ulang momen.

## 1. Coba dari terminal

Jalankan dari folder `python_calc`:

```powershell
python -X utf8 manual_check.py --d-st 3 --output report-json
```

Untuk melihat hanya rumus dan hasilnya di PowerShell:

```powershell
$report = python -X utf8 manual_check.py --d-st 3 --output report-json | ConvertFrom-Json
$report.arms[0].equations.fix_load
$report.arms[0].equations.wind
$report.evaluated_positions[0].equations.wind
$report.opening_parts[0].equations.wind
```

`report-json` memuat persamaan. Mode `numbered-output` hanya memuat nomor
template lama. Gunakan UTF-8 agar simbol `·`, `′` dan `−` terbaca di terminal.
Jika JSON berisi escape Unicode, parser JSON akan mengembalikan simbol aslinya.

## 2. Integrasi ke endpoint

`manual_check.py` hanya untuk simulasi. Di endpoint, gunakan workflow dan
input dari request yang sama. Contoh berikut menerima workflow d_st = 3
yang sudah dibuat, daftar titik evaluasi, serta konfigurasi struktur.

```python
from application.calculation_service import CalculationService
from application.output import Standard3OutputSource, StandardOutputMapperFactory


def build_report(workflow, heights, *, poles, direct_objects=(), overhead_wires=(),
                 arm_assembly=None, base_elevation_m=0.0):
    service = CalculationService(workflow)
    bundle = service.calculate_with_opening_parts(heights)
    source = Standard3OutputSource(
        calculation_results=bundle.evaluated_position_results,
        opening_part_results=bundle.opening_part_results,
        poles=tuple(poles),
        direct_objects=tuple(direct_objects),
        overhead_wires=tuple(overhead_wires),
        arm_assembly=arm_assembly,
        base_elevation_m=base_elevation_m,
    )
    return StandardOutputMapperFactory.create(3).map(source).to_dict()
```

Gunakan **seluruh** `bundle.evaluated_position_results`. Jika Opening Part
memakai tinggi aktual, workflow bisa menambahkan posisi di luar daftar
permintaan. Jangan menimpanya dengan hasil Baseplate. Bila tidak ada Opening
Part, `service.calculate(heights)` juga bisa digunakan langsung sebagai
`calculation_results`. Contoh ini hanya mencakup persamaan; untuk report lengkap
teruskan juga `baseplate_results` dan `foundation_caisson_results` bila ada.

Kembalikan dictionary sebagai JSON melalui framework endpoint. Tidak perlu
memanggil generator secara terpisah. Jika menyimpan hasil, simpan urutan array
dan `dimensions_m` bersama persamaan masing-masing, bukan hanya teks rumus.

## 3. Lokasi data dan cara mencetak

| Halaman | Path JSON | Nilai yang dicetak |
|---|---|---|
| Arm, momen berat | `arms[].equations.fix_load` | Mw di tumpuan Arm |
| Arm, momen angin | `arms[].equations.wind` | Mp di tumpuan Arm |
| Pole, tiap titik evaluasi | `evaluated_positions[].equations.wind` | Mp akibat angin biasa |
| Opening Part | `opening_parts[].equations.wind` | Mp dari posisi sumber momen |

Setiap persamaan punya `text`, `moment_nm`, dan `terms`. Ambil dimensi dari
`equations.dimensions_m` pada objek yang sama. Contoh mencetak satu baris:

```python
def moment_line(equation):
    return f"{equation['text']} = {equation['moment_nm']:.1f} N·m"


for position in payload["evaluated_positions"]:
    print(position["evaluated_position_m"], moment_line(position["equations"]["wind"]))
```

Jangan mengandalkan indeks pertama atau terakhir untuk menentukan elevasi.
Gunakan `evaluated_position_m`. Untuk Opening Part, gunakan persamaan yang
sudah terpasang pada objek tersebut.

### Contoh JSON dari manual check

Cuplikan `evaluated_positions[0].equations` pada 0 m. Hanya suku pertama
ditampilkan di `terms` agar ringkas; payload aktual berisi empat suku.

```json
{
  "dimensions_m": {"H1": 10.1, "H2": 10.0, "H3": 0.1, "H4": 6.0, "H5": 0.45, "H2′": 4.333},
  "wind": {
    "text": "Mp2 = P1·H4 + P2·H1 + P3·(H2′ + H3) + P4·H3/2",
    "terms": [
      {"symbol": "P1", "name": "OHW-1", "quantity": 1, "unit_load_n": 128.4,
       "lever": "H4", "lever_m": 6.0, "moment_nm": 770.4, "text": "P1·H4"}
    ],
    "moment_nm": 12438.4
  }
}
```

| Field tiap suku | Arti |
|---|---|
| `symbol`, `name` | Nomor beban lokal dan nama objek. Nama boleh sama; gunakan urutan baris. |
| `quantity`, `unit_load_n` | Jumlah dan beban per unit dalam N. Contoh: `2·P2·L2`. |
| `lever`, `lever_m` | Ekspresi lengan momen dan nilai aktualnya dalam meter. |
| `moment_nm` | Momen suku dari engine, sudah memperhitungkan kuantitas. |
| `text` | Suku siap cetak, tanpa tanda sama dengan. |

Pada tabel, `unit_fix_load_n` dan `unit_wind_load_n` adalah nilai per unit.
`fix_load_n` dan `wind_load_n` sudah termasuk kuantitas. Jangan kalikan lagi.
Untuk persamaan lokal Arm, P memakai `unit_front_wind_load_n`; untuk tabel
Pole, P memakai beban sesuai arah angin. Gunakan `terms[].unit_load_n` jika
ingin menampilkan angka yang dipakai oleh persamaan tertentu.

## 4. Aturan simbol dan urutan

- Tabel Pole: **DO → OHW → Arm Part → Pole**. Dalam setiap kelompok, dari
  elevasi tertinggi ke terendah. Dua Arm pada tinggi yang sama tetap dua baris.
- P dan W dimulai kembali pada tiap tabel. Di tabel Arm, badan Arm adalah
  baris pertama, lalu objek dari jarak terjauh ke terdekat.
- H1 adalah tinggi puncak pole dari dasar, sekalipun ada DO yang lebih tinggi.
  Pada beberapa segmen, H2, H3, dan seterusnya adalah panjang segmen dari atas.
  Tinggi pemasangan objek diberi nomor setelah segmen, dari tertinggi ke
  terendah. Objek tepat di puncak memakai H1. Elevasi sama memakai simbol sama.
- L berurutan antar-Arm. L′ adalah panjang terekspos dari L yang sama,
  bukan nomor tambahan. Jarak objek di ujung Arm memakai kembali L.

Contoh Arm dengan panjang aktual 2,7 m, terekspos 2,37 m, dan satu signal
di 2,58 m:

```text
Mw2 = W1·L3/2 + W2·L4
Mp2 = P1·L3′/2 + P2·L4
```

Jika panjang aktual dan terekspos sama, keduanya memakai L3/2. Jika signal
berjumlah dua, suku kedua menjadi `2·W2·L4` dan `2·P2·L4`.

### Titik evaluasi dan Opening Part

| Kondisi | Contoh lengan momen |
|---|---|
| Pole 1 straight di atas Pole 2 taper dan Pole 3 straight, evaluasi di dasar | `P1·(H2/2 + H3 + H4)` |
| Beban Pole 2 sendiri, evaluasi di dasar | `P2·(H3′ + H4)` |
| Opening Part di tengah Pole 2, elevasi H9 | `P2·(H3′ + H4 − H9)` |
| Opening Part di tengah Pole 3 straight | `P3·(H4 − H9)/2` |

H3 adalah panjang segmen, H3′ adalah titik kerja beban taper. Dalam contoh
beberapa segmen, H3′ diukur dari bawah segmen asli ke titik kerja bagian yang
aktif. Nilai H3′ bisa berbeda antarhalaman. Jangan menyalin dimensi dari dasar.

Pada **single taper** 10 m, diameter 175/75 mm, tanpa objek lain, H1′ = 4,333 m
dari GL. Saat Opening Part di H2 = 0,450 m, panjang aktif menjadi 9,550 m dan
H2′ = 4,156 m **dari Opening Part**. Rumusnya `Mp1′ = P1·H2′`, tanpa
mengurangi H2 lagi. Hasil momen angin pole pada titik itu adalah 7.549,0 N·m.

- `LOWEST_EVALUATED_HEIGHT`: gunakan momen dari titik evaluasi terendah.
- `ACTUAL_OPENING_HEIGHT`: gunakan momen dari tinggi Opening Part.

Keduanya memakai geometri pole aktual di tinggi Opening Part. Untuk pemeriksaan
stress gunakan `opening_parts[].max_bending_moment_nm` (momen gabungan),
**bukan** `equations.wind.moment_nm` (Mp saja).

## 5. Template lama dan verifikasi

Pada Case 3, template lama menempatkan Arm sebelum OHW. Tabel dinamis
menempatkan OHW sebelum Arm. Jangan mencampur rumus baru dengan tabel lama.
Jika menggunakan template lama, pertahankan pasangan rumus dan tabelnya.

| Nomor Case 3 | Nilai manual check | Perlakuan |
|---|---:|---|
| 67, 71 | `null` | Area dan Cf Arm Part: cetak kosong, bukan 0. |
| 30, 31 | 0,011 dan 0,130 m² | Area badan Arm dan lampu pada halaman Arm. |
| 32, 33 | 0,7 dan 1,0 | Cf masing-masing komponen. |
| 75, 83 | 304,8 N | Beban angin Arm Part per unit dan total baris. |
| 89 | 12.438,4 N·m | Mp, tanpa tension OHW atau momen berat Arm. |
| 91 | 13.992,1 N·m | Momen gabungan untuk stress. |

Untuk tabel dinamis, setiap baris `ARM` tidak memiliki `projected_area_m2`
dan `wind_coefficient`. Backend dapat memakai `row.get(...)` untuk menghasilkan
`null`. Jangan mengisi dengan nilai badan Arm. Nomor 67 dan 71 merujuk ke
baris pertama template Case 3, bukan aturan global untuk semua jenis objek.

Engine membulatkan tiap momen sebelum menjumlahkannya. Contoh WS74228-003
lima segmen: Mp1 dan Mp2 Python = 272,5 dan 1.496,0 N·m; PDF = 272,3 dan
1.496,1 N·m. Mp3–Mp5 sama. Gunakan nilai engine, bukan evaluasi ulang teks.

Jalankan regresi dari folder `python_calc`:

```powershell
python -m unittest tests.test_standard_3_equations tests.test_standard_output -v
```

Lokasi code: [generator](../application/output/equations.py),
[mapper](../application/output/standard_3.py),
[Arm calculator](../calculation/arm_calculator.py), dan
[test integrasi](../tests/test_standard_3_equations.py).
