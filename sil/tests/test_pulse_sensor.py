"""SIL tests for pulse_sensor.ino (Seeeduino XIAO): LDR waveform in, serial CSV out."""
import pytest
from conftest import flash, parse_csv, pulse_train


def csv_lines(res):
    return [(ms, parse_csv(l)) for ms, l in res.serial()]


def test_ambient_light_only_reports_zero_pulses_and_peak(pulse):
    pulse.setup().ldr(90).run(10000)
    (ms, (peak, pulses, avg, inst)), = csv_lines(pulse.execute())
    assert (ms, peak, pulses, avg, inst) == (10000, 90, 0, 0.0, 0.0)


def test_reports_every_10_seconds(pulse):
    pulse.setup().ldr(90).run(35000)
    assert [ms for ms, _ in csv_lines(pulse.execute())] == [10000, 20000, 30000]


def test_counts_pulses_and_computes_average_and_instant_power(pulse):
    # Rising edges 2 s apart. Count happens on the falling edge, so the
    # first pulse has no predecessor (instant stays 0) and the second
    # gives 3600000 / (2000 ms * 1000 pulses/kWh) = 1.8 kW.
    pulse.setup().run(100)
    pulse_train(pulse, 2000, 2)
    pulse.run(10000 - 100 - 4000)
    (_, (peak, pulses, avg, inst)), = csv_lines(pulse.execute())
    assert pulses == 2
    assert peak == 900
    assert avg == pytest.approx(0.720)      # 2 pulses / 10 s -> 0.72 kW
    assert inst == pytest.approx(1.800)


def test_one_kilowatt_load_gives_3600ms_pulse_period(pulse):
    pulse.setup().run(100)
    pulse_train(pulse, 3600, 3)             # falling edges at ~150, 3750, 7350 ms
    (_, (_, pulses, _, inst)), = csv_lines(pulse.execute())
    assert pulses == 3
    assert inst == pytest.approx(1.000)


def test_noise_spike_shorter_than_5ms_is_ignored(pulse):
    pulse.setup().run(100)
    flash(pulse, width_ms=3)
    pulse.run(10000)
    (_, (peak, pulses, *_)), = csv_lines(pulse.execute())
    assert pulses == 0
    assert peak == 900  # the spike is still visible in the peak diagnostic


def test_pulse_of_exactly_min_width_is_counted(pulse):
    pulse.setup().run(100)
    flash(pulse, width_ms=5)
    pulse.run(10000)
    (_, (_, pulses, *_)), = csv_lines(pulse.execute())
    assert pulses == 1


def test_hysteresis_value_between_thresholds_does_not_end_pulse(pulse):
    # 900 -> 300 (still above thresholdLow=200) -> 900 is one flash, not two.
    pulse.setup().run(100)
    pulse.ldr(900).run(50).ldr(300).run(50).ldr(900).run(50).ldr(90)
    pulse.run(10000)
    (_, (_, pulses, *_)), = csv_lines(pulse.execute())
    assert pulses == 1


def test_value_between_thresholds_never_starts_a_pulse(pulse):
    pulse.setup().ldr(400).run(10000)
    (_, (peak, pulses, *_)), = csv_lines(pulse.execute())
    assert (peak, pulses) == (400, 0)


def test_led_stuck_on_counts_nothing(pulse):
    pulse.setup().ldr(950).run(30000)
    assert all(p == 0 for _, (_, p, *_) in csv_lines(pulse.execute()))


def test_window_resets_pulse_count_and_peak(pulse):
    pulse.setup().run(100)
    flash(pulse)
    pulse.run(10000 - 150)          # first report at 10000
    pulse.ldr(120).run(10000)       # second window: dimmer, no flash
    (_, first), (_, second) = csv_lines(pulse.execute())
    assert first[:2] == (900, 1)
    assert second[:2] == (120, 0)


def test_pulse_just_before_report_belongs_to_that_window(pulse):
    pulse.setup().run(9900)
    flash(pulse, width_ms=50)      # falls at 9950, reported at 10000
    pulse.run(10100)
    (_, a), (_, b) = csv_lines(pulse.execute())
    assert (a[1], b[1]) == (1, 0)


def test_low_power_window_without_pulse_reads_zero(pulse):
    """Characterisation: a 15 s pulse period (0.24 kW) leaves some 10 s
    windows empty, and an empty window reports 0 kW avg *and* instant."""
    pulse.setup().run(100)
    pulse_train(pulse, 15000, 4)
    lines = csv_lines(pulse.execute())
    empty = [l for _, l in lines if l[1] == 0]
    assert empty, "expected at least one empty 10 s window"
    assert all(l[2] == 0.0 and l[3] == 0.0 for l in empty)


def test_output_format_is_what_read_energy_py_expects(pulse):
    pulse.setup().run(100)
    flash(pulse)
    pulse.run(10000)
    for line in pulse.execute().serial_lines():
        parse_csv(line)   # asserts peak;pulses;avg(3dp);instant(3dp)
