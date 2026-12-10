"""Monte-Carlo robustness analysis and Pareto filtering for channel designs."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
import pandas as pd

from coldstage.channel import ChannelGeometry, screen_geometry
from coldstage.heat_exchanger import RecuperatorParameters


def pareto_mask(values: np.ndarray) -> np.ndarray:
    """Return candidates that are not dominated in both columns (lower better)."""
    mask = np.ones(len(values), dtype=bool)
    for i, candidate in enumerate(values):
        dominates = np.all(values <= candidate, axis=1) & np.any(values < candidate, axis=1)
        if np.any(dominates):
            mask[i] = False
    return mask


def main() -> None:
    rng = np.random.default_rng(20261209)
    base = [
        ChannelGeometry(width=w, height=h, channels=n)
        for w in (0.30e-3, 0.60e-3, 1.00e-3)
        for h in (0.10e-3, 0.20e-3, 0.40e-3)
        for n in (4, 8, 16)
    ]
    rows = []
    samples = 40
    for index, geometry in enumerate(base):
        jt = []
        dp = []
        recovered = []
        for _ in range(samples):
            # Input uncertainty is deliberately explicit and reproducible.
            flow_factor = rng.normal(1.0, 0.10)
            supply_factor = rng.normal(1.0, 0.03)
            ua_factor = rng.normal(1.0, 0.15)
            p = RecuperatorParameters(
                mass_flow=max(1e-9, 14e-6 * flow_factor),
                supply_temperature=180.0 * supply_factor,
            )
            result = screen_geometry(geometry, p)
            jt.append(result.jt_temperature_K)
            dp.append(result.pressure_drop_high_Pa)
            recovered.append(result.heat_recovered_W * ua_factor)
        rows.append({
            "candidate": index,
            "width_mm": geometry.width * 1e3,
            "height_mm": geometry.height * 1e3,
            "channels": geometry.channels,
            "jt_p50_K": np.percentile(jt, 50),
            "jt_p95_K": np.percentile(jt, 95),
            "dp_high_p95_kPa": np.percentile(dp, 95) / 1e3,
            "heat_recovered_p05_W": np.percentile(recovered, 5),
        })

    table = pd.DataFrame(rows)
    # Robust design objective: worst-case JT temperature and pressure penalty.
    table["robust_score"] = table["jt_p95_K"] + 0.20 * table["dp_high_p95_kPa"]
    table["pareto_optimal"] = pareto_mask(
        table[["jt_p95_K", "dp_high_p95_kPa"]].to_numpy()
    )
    table = table.sort_values(["pareto_optimal", "robust_score"], ascending=[False, True])
    output = ROOT / "outputs" / "uncertainty_pareto.csv"
    output.parent.mkdir(exist_ok=True)
    table.to_csv(output, index=False)
    print(table.head(15).to_string(index=False))
    print(f"\nPareto candidates: {int(table['pareto_optimal'].sum())}")
    print(f"Saved uncertainty analysis to {output}")


if __name__ == "__main__":
    main()


