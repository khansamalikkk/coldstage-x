"""Benchmark the reduced-order model against reported literature operating data."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd

from coldstage.heat_exchanger import RecuperatorParameters, simulate_recuperator


def main() -> None:
    # Qi et al., Applied Thermal Engineering (2023),
    # DOI: 10.1016/j.applthermaleng.2023.120361.
    # Reported case: 11.1 MPa high side, 0.24 MPa low side,
    # 295 K start, 88.5 K endpoint, 30 min cooldown.
    literature = {
        "source": "Qi et al. 2023, Applied Thermal Engineering",
        "high_pressure_MPa": 11.1,
        "low_pressure_MPa": 0.24,
        "supply_temperature_K": 295.0,
        "reported_endpoint_K": 88.5,
        "reported_cooldown_s": 1800.0,
    }
    p = RecuperatorParameters(
        high_pressure=11.1e6,
        low_pressure=0.24e6,
        supply_temperature=295.0,
        overall_ua=0.018,
    )
    result = simulate_recuperator(p)
    row = {
        **literature,
        "model_jt_temperature_K": result.jt_temperature,
        "temperature_error_K": result.jt_temperature - literature["reported_endpoint_K"],
        "absolute_percentage_error": abs(result.jt_temperature - literature["reported_endpoint_K"])
        / literature["reported_endpoint_K"] * 100.0,
        "cooldown_comparison": "not_identical: model thermal mass and experimental heat leaks are not published here",
    }
    table = pd.DataFrame([row])
    output = ROOT / "outputs" / "literature_validation.csv"
    output.parent.mkdir(exist_ok=True)
    table.to_csv(output, index=False)
    print(table.to_string(index=False))
    print(f"\nSaved literature benchmark to {output}")


if __name__ == "__main__":
    main()


