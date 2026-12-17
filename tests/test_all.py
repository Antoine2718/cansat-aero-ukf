from cansat import telemetry
from cansat.physics import chute_diameter
from cansat.flight import StateMachine
from cansat.simulate import monte_carlo

def test_frame_roundtrip_and_corruption():
    f = telemetry.encode({"alt": 12.5})
    assert telemetry.decode(f) == {"alt": 12.5}
    assert telemetry.decode(f.replace(b"12.5", b"13.5")) is None

def test_chute_size():
    assert 0.3 < chute_diameter(0.6, 7) < 0.55

def test_state_machine():
    sm = StateMachine()
    assert sm.step(0, False, 0) == "ARMED"
    for i in range(1, 300):
        s = sm.step(i * 0.1, True, max(120 - 0.7 * i, 0))
    assert s == "LANDED"

def test_filter_identifies_drag():
    assert monte_carlo(8)["k_rel_err"] < 0.15
