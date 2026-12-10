import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

import numpy as np
import pytest

from coldstage import ColdStage, ColdStageParameters, jt_outlet_temperature
from coldstage.channel import ChannelGeometry, screen_geometry
from coldstage.heat_exchanger import RecuperatorParameters, simulate_recuperator
from coldstage.two_phase import homogeneous_pressure_drop
from CoolProp.CoolProp import PropsSI


def test_pressure_increase_does_not_create_a_throttle_drop():
    assert jt_outlet_temperature("Nitrogen", 1e5, 300.0, 2e5) == pytest.approx(300.0)


def test_simulation_has_finite_monotonic_time():
    result = ColdStage(ColdStageParameters(time_end=30.0)).run()
    assert len(result.time) == 31
    assert np.all(np.diff(result.time) > 0)
    assert np.all(np.isfinite(result.temperature))


def test_baseline_has_a_precooled_jt_stage():
    result = ColdStage(ColdStageParameters(time_end=30.0)).run()
    assert result.jt_temperature < 120.0


def test_invalid_thermal_mass_is_rejected():
    with pytest.raises(ValueError):
        ColdStage(ColdStageParameters(thermal_mass=0.0))


def test_recuperator_improves_jt_temperature():
    no_recuperator = simulate_recuperator(RecuperatorParameters(overall_ua=0.0))
    recuperated = simulate_recuperator(RecuperatorParameters(overall_ua=0.018))
    assert recuperated.jt_temperature < no_recuperator.jt_temperature
    assert recuperated.high_pressure_outlet_temperature < 180.0


def test_channel_screen_returns_positive_hydraulic_and_thermal_metrics():
    result = screen_geometry(ChannelGeometry())
    assert result.ua_W_K > 0.0
    assert result.pressure_drop_high_Pa > 0.0
    assert result.pressure_drop_low_Pa > 0.0
    assert result.cold_tip_capacity_W >= 0.0


def test_external_cooling_can_be_passed_into_transient_stage():
    stage = ColdStage(ColdStageParameters(time_end=30.0))
    result = stage.run_with_cooling(100.0, 0.20)
    assert result.temperature[-1] < result.temperature[0]


def test_two_phase_pressure_drop_is_finite_and_positive():
    p = RecuperatorParameters()
    recup = simulate_recuperator(p)
    enthalpy = PropsSI("H", "P", p.high_pressure, "T", recup.high_pressure_outlet_temperature, p.fluid)
    result = homogeneous_pressure_drop(
        p.fluid, p.low_pressure, enthalpy, p.mass_flow,
        ChannelGeometry(width=0.60e-3, height=0.20e-3, channels=16),
    )
    assert 0.0 <= result.inlet_quality <= 1.0
    assert result.pressure_drop_Pa >= 0.0
    assert np.all(np.isfinite(result.pressure_profile_Pa))


