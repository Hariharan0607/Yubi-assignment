# Benchmark report
Host cores: 1

```json
{
  "cpu_count": 1,
  "single_call": {
    "p50_ms": 4.448739999986628,
    "p95_ms": 28.8504289999878,
    "p99_ms": 41.944566000040595,
    "throughput_per_s": 127.36765063116111
  },
  "vectorized": {
    "10": {
      "p50_ms": 0.07499499997720704,
      "p95_ms": 0.26619800001981275,
      "p99_ms": 0.26619800001981275,
      "throughput_bonds_per_s": 132387.20610548407,
      "peak_mem_mb": 0.023136
    },
    "100": {
      "p50_ms": 0.5496449999782271,
      "p95_ms": 3.1091580000293106,
      "p99_ms": 3.1091580000293106,
      "throughput_bonds_per_s": 181408.0347484117,
      "peak_mem_mb": 1.41432
    },
    "1000": {
      "p50_ms": 7.645698999965589,
      "p95_ms": 11.691298000016559,
      "p99_ms": 11.691298000016559,
      "throughput_bonds_per_s": 130737.59076414484,
      "peak_mem_mb": 14.45812
    },
    "10000": {
      "p50_ms": 104.48397000004661,
      "p95_ms": 150.4128149999815,
      "p99_ms": 150.4128149999815,
      "throughput_bonds_per_s": 95480.73132719335,
      "peak_mem_mb": 144.786472
    }
  },
  "pool": {
    "1": {
      "bonds": 1000,
      "wall_s": 7.123296052000001,
      "throughput_per_s": 140.38445021799018,
      "cpu_utilization_pct": 99.41063336840799,
      "deterministic_vs_1_worker": true
    },
    "4": {
      "bonds": 1000,
      "wall_s": 7.426925020999988,
      "throughput_per_s": 134.64522627769256,
      "cpu_utilization_pct": 98.43624441243716,
      "deterministic_vs_1_worker": true
    },
    "8": {
      "bonds": 1000,
      "wall_s": 7.337094250999996,
      "throughput_per_s": 136.29373779186588,
      "cpu_utilization_pct": 98.1483161814164,
      "deterministic_vs_1_worker": true
    },
    "16": {
      "bonds": 1000,
      "wall_s": 7.242564415000004,
      "throughput_per_s": 138.07264149821157,
      "cpu_utilization_pct": 99.32898488414749,
      "deterministic_vs_1_worker": true
    }
  },
  "cache": {
    "curve_df_hit_rate": 0.5024026742809388,
    "hits": 7214,
    "misses": 7145
  },
  "peak_rss_mb": 311.6171875
}
```
