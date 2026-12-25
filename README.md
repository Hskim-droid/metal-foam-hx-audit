# metal-foam-hx-audit

**Offline thermodynamic and table-vs-figure verification audit of air-cooled metal foam heat exchanger data reported in Fiedler et al., *Metals* 2024, 14(7), 750 ([doi:10.3390/met14070750](https://doi.org/10.3390/met14070750), CC BY 4.0).**

[![CI](https://github.com/Hskim-droid/metal-foam-hx-audit/actions/workflows/ci.yml/badge.svg)](https://github.com/Hskim-droid/metal-foam-hx-audit/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

---

## Key Finding

Cross-checking Table 1, Table 2, Equation (3), and Figures 4–6 of *Metals* 2024, 14(7), 750 (`metals-14-00750-v2.pdf`, SHA-256 `097921ca...5b9d2197`) reveals two reproducibility issues and one major measurement gap:

1. **Table 2 air-cooled values match the bare copper tube curve (Fig. 4), not the aluminum foam curve (Fig. 5)**, and exceed the paper's own stated upper ratio of `20.3%`.
2. **Equation (3) thermodynamic balance** predicts `548.0–574.9 W` (median `561.4 W`) for the aluminum foam at `16.36 g/s` and `17.8%` efficiency — roughly **3× higher** than Table 2's `188 W`.
3. **Zero pressure-drop or pumping-power measurements** (`0` mentions of `pressure drop` or `pumping power` in methods/results/conclusions), and the baseline is a bare copper tube rather than an industrial finned-tube heat exchanger.

**Recommendation**: Exclude Table 2 air-cooled ratios and bare-tube multipliers from production sizing or system-efficiency claims. Require matched **heat rate, pressure drop, and fan/pump power** pairs against a finned-tube baseline.

---

## Table 2 vs. Equation (3) & Figures 4–6 Cross-Check

Crossref metadata (`accessible.json`, queried 2026-12-22) shows **`0` corrections or retractions**.

| Hot Water Flow $\dot{m}_{\text{W}}$ | Table 2 Water-Cooled ($\dot{m}_{\text{CW}}=16.4$) | Table 2 Air-Cooled ($v_{\text{A}}=9.6\text{ m/s}$) | Ratio (Air/Water) | Eq. (3) Efficiency $\varepsilon$ (Table 2, median $\Delta T$) | Fig. 4 (Copper) vs. Fig. 5 (Al Foam) |
|---:|---:|---:|---:|---:|---|
| 16.4 g/s (16.36) | 1,064 W | 188 W | **17.67%** | 5.96% (5.82–6.11%) | Matches Fig. 4 copper (~188 W) & Fig. 6 (~6%); conflicts with Fig. 5 foam (~560 W) |
| 32.7 g/s (32.70) | 1,297 W | 282 W | **21.74%** | 4.47% (4.37–4.58%) | **Exceeds stated 20.3% cap**; matches Fig. 4 (~282 W); conflicts with Fig. 5 (~990 W) |
| 49.0 g/s (49.05) | 1,471 W | 299 W | **20.33%** | 3.16% (3.09–3.24%) | Matches Fig. 4 (~299 W); conflicts with Fig. 5 (~1,235 W) |

- **Natural convection percentage mismatch ($v_{\text{A}}=0$)**: The paper reports `1270%` and `840%` gains (foam `215–326 W` vs. copper `16.7–34.7 W`). Exact relative gains are `+839.48%` at `49.05 g/s` (~840%) and **`+1,187.43%`** (`1,287.43%` ratio) at `16.36 g/s`.
- **Internal foam water-side resistance gap**: Table 1 Micro-CT reports outer foam porosity `80.0%` (CV `1.11%`) and denser inner foam porosity **`65.9%`** (CV `3.79%`) inside a 15 mm ID tube without measuring water-side pressure drop or pump power.

---

## Offline Reproduction

The source paper PDF (`metals.pdf`) is **not redistributed** in this repository. To run the optional `--pdf` verification step, download the CC BY 4.0 article directly from [MDPI Metals 14(7), 750](https://doi.org/10.3390/met14070750) as `metals.pdf`.

```bash
python3 -IB verify.py --check
python3 -B -m unittest test_verify.py -v
# Optional with downloaded CC BY 4.0 PDF:
# python3 -IB verify.py --check --pdf metals.pdf
```

### Files
- `verify.py` — Independent thermodynamic & table consistency verifier.
- `test_verify.py` — Unit and tamper-detection regression tests.
- `table1.tsv`, `table2.tsv` — Transcribed numeric tables from the paper.
- `report.json`, `accessible.json`, `metals.json` — Verification output and Crossref metadata snapshot.
- `public.py`, `metadata.py` — Metadata helpers.

---

## 한국어 요약
Fiedler 등(*Metals* 2024, 14, 750, CC BY 4.0)의 공랭 금속 폼 열교환기 논문에 대해 표 1·2, 식 (3), 그림 4·5·6을 독립 재계산한 오프라인 감사 저장소입니다. 표 2 공랭 수치(`188/282/299 W`)는 알루미늄 폼이 아니라 민무늬 구리관 그래프와 일치하고 중앙 행 비율(`21.74%`)은 본문 상한(`20.3%`)을 초과하며, 공기·수측 압력손실과 송풍·펌프 동력 측정값이 전혀 없습니다. 따라서 양산성 검토 시 표 2 배수 주장을 근거에서 제외하고 기존 핀 튜브 대비 열량·압력손실·소비전력 쌍의 실측을 요구해야 합니다.

## License
Verification code and original documentation are licensed under the MIT License ([LICENSE](LICENSE)). Underlying bibliographic data reference Fiedler et al. (2024), CC BY 4.0 (`doi:10.3390/met14070750`).
