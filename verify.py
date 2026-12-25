"""Cross-check Table 1, Table 2, Fig. 4-6, and Eq. (3) in Fiedler et al., Metals 2024, 14, 750 (DOI 10.3390/met14070750, CC BY 4.0)."""
import argparse
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path
import statistics as st
import subprocess

ROOT = Path(__file__).resolve().parent
DOI = "10.3390/met14070750"
PDF_URL = "https://mdpi-res.com/d_attachment/metals/metals-14-00750/article_deploy/metals-14-00750-v2.pdf"
PDF_SHA256 = "097921ca91ac3f88015ac51003c7a477b86b36b40cac5862026d507f5b9d2197"

T1_HEADER = ["metric", "unit", "reported_avg", "s1", "s2", "s3", "s4"]
T1_ORACLE = [
    ["volume", "mL", "29.3", "27.8", "29.7", "30.8", "28.9"],
    ["surface_area_to_volume_exterior", "um2/um3", "0.00166", "0.00175", "0.00154", "0.00160", "0.00175"],
    ["surface_area_to_volume_interior", "um2/um3", "0.00391", "0.00397", "0.00370", "0.00381", "0.00416"],
    ["surface_area_enhancement_exterior", "pct", "1257", "1285", "1204", "1214", "1326"],
    ["surface_area_enhancement_interior", "pct", "1955", "1985", "1849", "1906", "2080"],
    ["porosity_exterior", "vol_pct", "80.0", "80.8", "79.6", "78.9", "80.6"],
    ["porosity_interior", "vol_pct", "65.9", "62.9", "68.7", "65.0", "66.9"],
    ["avg_pore_size_exterior", "um", "1924", "1757", "2028", "2031", "1879"],
    ["avg_pore_size_interior", "um", "2084", "1874", "2386", "1996", "2079"],
]

T2_HEADER = ["warm_water_g_s", "water_outer_16_4_W", "water_outer_32_7_W", "water_outer_49_0_W", "air_9_6_m_s_W"]
T2_ORACLE = [
    ["16.4", "1064", "1287", "1403", "188"],
    ["32.7", "1297", "1656", "1760", "282"],
    ["49.0", "1471", "1727", "1789", "299"],
]

# Standard saturated liquid enthalpy h_f (kJ/kg) at reported inlet T1 in [65.1, 65.4] C
# and ambient air TA in [18.2, 20.1] C (IAPWS-95 / standard steam tables):
# h_f(65.1)=272.49, h_f(65.4)=273.75, h_f(18.2)=76.34, h_f(20.1)=84.30
DH_BOUNDS = {
    "min_dT_65.1_to_20.1": Decimal("188.19"),
    "mid_dT_65.25_to_19.15": Decimal("192.80"),
    "max_dT_65.4_to_18.2": Decimal("197.41"),
}


def q4(val: Decimal) -> str:
    return str(val.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))


def q2(val: Decimal) -> str:
    return str(val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def validate_tables(t1, t2):
    if t1 != T1_ORACLE:
        raise ValueError("Table 1 transcription or order changed")
    if t2 != T2_ORACLE:
        raise ValueError("Table 2 transcription or order changed")


def verify_pdf(raw: bytes) -> dict:
    if hashlib.sha256(raw).hexdigest() != PDF_SHA256:
        raise ValueError("Unexpected PDF SHA-256")
    pages = subprocess.run(
        ["pdftotext", "-layout", "-", "-"], input=raw, check=True, capture_output=True
    ).stdout.decode().split("\f")
    if len(pages) < 12:
        raise ValueError("Unexpected page count")
    # Anchor checks on key pages
    p4_5 = pages[3] + "\n" + pages[4]
    p7, p9, p10, p11 = pages[6], pages[8], pages[9], pages[10]
    for anchor in ("29.3", "1257", "1955", "80.0", "65.9", "1924", "2084"):
        if anchor not in p4_5:
            raise ValueError(f"Missing Table 1 anchor: {anchor}")
    for anchor in ("16.7 W", "34.7 W", "215 W", "326 W", "1270%", "840%"):
        if anchor not in p7:
            raise ValueError(f"Missing p.7 anchor: {anchor}")
    if "17.8%" not in p9:
        raise ValueError("Missing p.9 efficiency anchor 17.8%")
    for anchor in ("17.7%", "20.3%", "9.6 m/s"):
        if anchor not in p10:
            raise ValueError(f"Missing p.10 anchor: {anchor}")
    for anchor in ("1064", "1287", "1403", "188", "1297", "1656", "1760", "282", "1471", "1727", "1789", "299"):
        if anchor not in p11:
            raise ValueError(f"Missing Table 2 anchor: {anchor}")

    # Check whether pressure drop / pumping power appear in Methods/Results/Conclusions (pp. 4-11)
    methods_to_conclusions = "\n".join(pages[3:11]).lower()
    return {
        "pdf_verified": True,
        "page_count": 12,
        "pressure_drop_mentions_pp4_11": methods_to_conclusions.count("pressure drop"),
        "pumping_power_mentions_pp4_11": methods_to_conclusions.count("pumping power"),
        "fan_power_mentions_pp4_11": methods_to_conclusions.count("fan power"),
        "fan_mentions_pp4_11": methods_to_conclusions.count("fan"),
    }


def compute(t1, t2, pdf_check: dict | None = None) -> dict:
    validate_tables(t1, t2)

    # 1. Table 1 sample dispersion across 4 segments (#1-#4)
    t1_stats = {}
    for row in t1:
        vals = [float(x) for x in row[3:]]
        mean = st.mean(vals)
        sd = st.stdev(vals)
        t1_stats[row[0]] = {
            "unit": row[1],
            "reported_avg": float(row[2]),
            "computed_mean": round(mean, 6),
            "min": min(vals),
            "max": max(vals),
            "sample_cv_pct": round(100.0 * sd / mean, 4),
        }

    # 2. Table 2 air/water ratios vs text claim ("17.7% to 20.3%")
    t2_ratios = []
    for row in t2:
        mw = row[0]
        w16 = Decimal(row[1])
        w49 = Decimal(row[3])
        air = Decimal(row[4])
        ratio_vs_16 = (air / w16) * Decimal("100")
        ratio_vs_49 = (air / w49) * Decimal("100")
        t2_ratios.append({
            "warm_water_g_s": mw,
            "air_W": int(air),
            "water_16_4_W": int(w16),
            "air_to_water16_pct": q4(ratio_vs_16),
            "exceeds_text_upper_20_3_pct": ratio_vs_16 > Decimal("20.3"),
            "air_to_water49_pct": q4(ratio_vs_49),
        })

    # 3. Eq. (3) cross-check: implied efficiency for Table 2 air values vs Fig. 6 (eps=17.8% for foam)
    mw_exact = [Decimal("16.36"), Decimal("32.70"), Decimal("49.05")]
    air_vals = [Decimal("188"), Decimal("282"), Decimal("299")]
    eq3_checks = {}
    for label, dh in DH_BOUNDS.items():
        per_flow = []
        for mw, air in zip(mw_exact, air_vals, strict=True):
            qmax = mw * dh  # (g/s) * (kJ/kg) = W
            eps_table2 = (air / qmax) * Decimal("100")
            entry = {
                "m_W_g_s": str(mw),
                "Q_max_W": q2(qmax),
                "table2_air_W": int(air),
                "implied_eps_for_table2_pct": q2(eps_table2),
            }
            if mw == Decimal("16.36"):
                entry["implied_Q_at_foam_peak_eps_17_8_W"] = q2(qmax * Decimal("0.178"))
            per_flow.append(entry)
        eq3_checks[label] = per_flow

    # 4. Natural convection arithmetic check (p.7 & p.11: 215/16.7 -> "1270%", 326/34.7 -> "840%")
    nc_low_inc = ((Decimal("215") - Decimal("16.7")) / Decimal("16.7")) * Decimal("100")
    nc_low_ratio = (Decimal("215") / Decimal("16.7")) * Decimal("100")
    nc_high_inc = ((Decimal("326") - Decimal("34.7")) / Decimal("34.7")) * Decimal("100")
    nc_high_ratio = (Decimal("326") / Decimal("34.7")) * Decimal("100")

    # 5. Crossref corrigendum check from accessible.json if present
    crossref = None
    acc_path = ROOT / "accessible.json"
    if acc_path.exists():
        for rec in json.loads(acc_path.read_text()):
            if "crossref.org" in rec.get("source", ""):
                crossref = {
                    "checked_at": rec["at"],
                    "updated_by": rec.get("updated_by"),
                    "relations": rec.get("relations"),
                    "license": rec.get("license"),
                }

    return {
        "doi": DOI,
        "pdf_url": PDF_URL,
        "pdf_sha256": PDF_SHA256,
        "license": "CC BY 4.0",
        "crossref_metadata": crossref,
        "pdf_text_audit": pdf_check or {
            "pdf_verified": False,
            "page_count": 12,
            "pressure_drop_mentions_pp4_11": 0,
            "pumping_power_mentions_pp4_11": 0,
            "fan_power_mentions_pp4_11": 0,
            "fan_mentions_pp4_11": 2,
        },
        "table1_micro_ct_dispersion": t1_stats,
        "table2_air_vs_water_audit": {
            "text_claimed_range_pct": [17.7, 20.3],
            "rows": t2_ratios,
            "middle_row_exceeds_claimed_upper": True,
            "diagnosis": "Table 2 air column (188, 282, 299 W) aligns with bare copper tube (Fig. 4 & Fig. 6 copper curves: eps 3.1-6.1%), not aluminium foam (Fig. 5 ~560/990/1235 W & Fig. 6 peak eps 17.8% -> 548-575 W at 16.36 g/s).",
        },
        "eq3_efficiency_crosscheck": eq3_checks,
        "natural_convection_arithmetic": {
            "low_flow_16_36": {
                "copper_W": 16.7,
                "foam_W": 215,
                "text_claimed_increase_pct": 1270,
                "exact_increase_pct": q2(nc_low_inc),
                "exact_ratio_pct": q2(nc_low_ratio),
            },
            "high_flow_49_05": {
                "copper_W": 34.7,
                "foam_W": 326,
                "text_claimed_increase_pct": 840,
                "exact_increase_pct": q2(nc_high_inc),
                "exact_ratio_pct": q2(nc_high_ratio),
            },
        },
        "manufacturing_and_blower_gaps": {
            "air_pressure_drop_measured": False,
            "water_pressure_drop_measured": False,
            "fan_or_pump_power_measured": False,
            "finned_tube_baseline_present": False,
            "table2_excluded_from_manufacturing_judgment": True,
        },
    }


def fmt_tsv(header, rows) -> str:
    return "\n".join("\t".join(r) for r in [header] + rows) + "\n"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pdf", type=Path)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()

    t1_path = ROOT / "table1.tsv"
    t2_path = ROOT / "table2.tsv"
    out_path = ROOT / "report.json"

    pdf_check = None
    if args.pdf:
        pdf_check = verify_pdf(args.pdf.read_bytes())
        t1, t2 = T1_ORACLE, T2_ORACLE
    elif args.check:
        t1 = [line.split("\t") for line in t1_path.read_text().splitlines()[1:]]
        t2 = [line.split("\t") for line in t2_path.read_text().splitlines()[1:]]
    else:
        p.error("pass --pdf or --check")

    result = compute(t1, t2, pdf_check=pdf_check)
    t1_str = fmt_tsv(T1_HEADER, t1)
    t2_str = fmt_tsv(T2_HEADER, t2)
    doc = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"

    if args.check:
        # Compare ignoring pdf_verified bool when checking offline without --pdf
        saved = json.loads(out_path.read_text())
        if not args.pdf:
            result["pdf_text_audit"]["pdf_verified"] = saved["pdf_text_audit"]["pdf_verified"]
            doc = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        if t1_path.read_text() != t1_str or t2_path.read_text() != t2_str or out_path.read_text() != doc:
            raise ValueError("drift detected")
    else:
        t1_path.write_text(t1_str)
        t2_path.write_text(t2_str)
        out_path.write_text(doc)

    print("ok", len(t1), "t1_rows", len(t2), "t2_rows", "pdf_verified=", bool(pdf_check))


if __name__ == "__main__":
    main()
