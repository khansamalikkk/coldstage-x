"""Rank candidate cold-stage operating points with a transparent objective."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd

from coldstage import ColdStage, ColdStageParameters, design_score


def objective(metrics: dict) -> float:
    """Lower is better; failed target cases receive a clear penalty."""
    if metrics["cooldown_time_s"] == float("inf"):
        return 1.0e6 + 1.0e3 * metrics["final_temperature_K"]
    return metrics["cooldown_time_s"] + 120.0 * metrics["final_temperature_K"] / 300.0


def main() -> None:
    candidates = []
    for inlet_pressure in (8e6, 11e6, 14e6):
        for mass_flow in (8e-6, 14e-6, 20e-6):
            for conductance in (1.0e-4, 2.5e-4, 5.0e-4):
                params = ColdStageParameters(
                    inlet_pressure=inlet_pressure,
                    mass_flow=mass_flow,
                    parasitic_conductance=conductance,
                )
                metrics = design_score(ColdStage(params).run())
                candidates.append({
                    "inlet_pressure_MPa": inlet_pressure / 1e6,
                    "mass_flow_mg_s": mass_flow * 1e6,
                    "conductance_mW_K": conductance * 1e3,
                    **metrics,
                })

    table = pd.DataFrame(candidates)
    table["objective"] = table.apply(lambda row: objective(row.to_dict()), axis=1)
    table = table.sort_values("objective").reset_index(drop=True)
    output = ROOT / "outputs" / "design_candidates.csv"
    output.parent.mkdir(exist_ok=True)
    table.to_csv(output, index=False)
    print(table.head(10).to_string(index=False))
    print(f"\nSaved ranked candidates to {output}")


if __name__ == "__main__":
    main()


