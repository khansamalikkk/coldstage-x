"""Compare JT performance with and without a distributed recuperator."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib.pyplot as plt
import pandas as pd

from coldstage.heat_exchanger import RecuperatorParameters, simulate_recuperator


def main() -> None:
    output_dir = ROOT / "outputs"
    output_dir.mkdir(exist_ok=True)
    cases = []
    for ua in (0.0, 0.006, 0.012, 0.018, 0.030):
        p = RecuperatorParameters(overall_ua=ua)
        result = simulate_recuperator(p)
        cases.append({
            "ua_W_K": ua,
            "hp_outlet_K": result.high_pressure_outlet_temperature,
            "jt_temperature_K": result.jt_temperature,
            "lp_return_K": result.low_pressure_return_temperature,
            "heat_recovered_W": result.heat_recovered,
            "iterations": result.iterations,
        })
    table = pd.DataFrame(cases)
    table.to_csv(output_dir / "recuperator_study.csv", index=False)

    result = simulate_recuperator(RecuperatorParameters(overall_ua=0.018))
    x = range(len(result.high_pressure_profile))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].plot(x, result.high_pressure_profile, label="High-pressure stream", linewidth=2)
    axes[0].plot(x, result.low_pressure_profile, label="Low-pressure return", linewidth=2)
    axes[0].set(xlabel="Cell index", ylabel="Temperature [K]",
                title="Distributed counter-flow recuperator")
    axes[0].legend()
    axes[1].plot(table["ua_W_K"], table["jt_temperature_K"], marker="o", linewidth=2)
    axes[1].set(xlabel="Overall UA [W/K]", ylabel="JT temperature [K]",
                title="Precooler effectiveness")
    axes[1].grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(output_dir / "recuperator_study.png", dpi=180)
    print(table.to_string(index=False))
    print(f"\nSaved results to {output_dir}")


if __name__ == "__main__":
    main()


