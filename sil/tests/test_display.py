"""SIL tests for ele_monitor2.ino (MKR WiFi 1010): mocked WiFi/HTTP in, LCD + LEDs out."""
import pytest
from conftest import api_json

GREEN, YELLOW, RED = 3, 4, 5


def booted(display):
    """setup() done; WiFi connects on the first attempt (takes 5 s of fake time)."""
    return display.setup()


def test_boot_shows_init_message_and_all_leds_on_until_first_data(display):
    booted(display).dump()
    r = display.execute()
    d = r.dumps[0]
    assert d["lcd0"] == "Alustetaan...   "
    assert d["levels"] == {GREEN: 1, YELLOW: 1, RED: 1}   # lamp test at boot
    assert d["counts"]["wifi_begins"] == 1
    assert d["counts"]["ota_begins"] == 1


def test_first_request_at_10s_then_every_10s(display):
    booted(display)
    for _ in range(4):
        display.http(200, api_json())
    display.run(40000)  # setup took 5 s, so this ends at t=45 s
    assert display.execute().requests() == [10000, 20000, 30000, 40000]


def test_all_requests_target_api_endpoint(display):
    booted(display).http(200, api_json()).run(10001)
    r = display.execute()
    assert [p for t, _, p in r.events if t == "REQ"] == ["GET /api"]


def test_lcd_text_for_a_normal_response(display):
    booted(display).http(200, api_json(price=3.5, avg_power=0.456, daily_cost=1.234))
    display.run(10001).dump()
    d = display.execute().dumps[0]
    assert d["lcd0"] == "Hinta nyt:  3.50"
    assert d["lcd1"] == "kW:0.46 P:1.23e "
    assert len(d["lcd1"]) == 16


@pytest.mark.parametrize("flags,expected", [
    ((1, 0, 0), {GREEN: 1, YELLOW: 0, RED: 0}),
    ((0, 1, 0), {GREEN: 0, YELLOW: 1, RED: 0}),
    ((0, 0, 1), {GREEN: 0, YELLOW: 0, RED: 1}),
    ((0, 0, 0), {GREEN: 0, YELLOW: 0, RED: 0}),
])
def test_leds_follow_api_flags(display, flags, expected):
    g, y, r = flags
    booted(display).http(200, api_json(green=g, yellow=y, red=r))
    display.run(10001).dump()
    assert display.execute().dumps[0]["levels"] == expected


def test_led_tier_changes_between_polls(display):
    booted(display)
    display.http(200, api_json(price=1.0, green=1, yellow=0, red=0))
    display.http(200, api_json(price=15.0, green=0, yellow=0, red=1))
    display.run(10001).dump().run(10000).dump()
    first, second = display.execute().dumps
    assert first["levels"] == {GREEN: 1, YELLOW: 0, RED: 0}
    assert second["levels"] == {GREEN: 0, YELLOW: 0, RED: 1}
    assert second["lcd0"] == "Hinta nyt:  15.00"[:16]


def test_row1_is_always_16_chars_and_truncated_when_too_long(display):
    booted(display).http(200, api_json(avg_power=12.34, daily_cost=123.45))
    display.run(10001).dump()
    d = display.execute().dumps[0]
    assert d["lcd1"] == "kW:12.34 P:123.4"
    assert len(d["lcd1"]) == 16


def test_negative_price_is_clipped_to_visible_columns(display):
    """Characterisation: 'Hinta nyt:  -0.50' is 17 chars; the 17th is off-screen."""
    booted(display).http(200, api_json(price=-0.5, green=1, yellow=0, red=0))
    display.run(10001).dump()
    assert display.execute().dumps[0]["lcd0"] == "Hinta nyt:  -0.5"


def test_http_error_shows_code_and_keeps_last_leds(display):
    booted(display)
    display.http(200, api_json(green=0, yellow=0, red=1))
    display.http(500, "oops")
    display.run(10001).run(10000).dump()
    d = display.execute().dumps[0]
    assert d["lcd0"] == "HTTP error 500  "
    assert d["levels"] == {GREEN: 0, YELLOW: 0, RED: 1}   # stale but not blanked


def test_server_timeout_shows_negative_error_code(display):
    booted(display).run(10001).dump()          # nothing scripted -> timeout
    r = display.execute()
    assert r.dumps[0]["lcd0"] == "HTTP error -3   "
    assert "HTTP error: -3" in r.serial_lines()


def test_recovers_after_http_error(display):
    booted(display).http(503, "").http(200, api_json(price=4.0))
    display.run(10001).run(10000).dump()
    assert display.execute().dumps[0]["lcd0"] == "Hinta nyt:  4.00"


def test_wifi_connect_retries_until_success(display):
    display.cmd("wifi_fail", 2).setup().dump()
    r = display.execute()
    attempts = [l for l in r.serial_lines() if l.startswith("Attempting")]
    assert len(attempts) == 3
    assert r.dumps[0]["counts"]["wifi_begins"] == 3
    assert "WiFi yritys 3   " == r.dumps[0]["lcd1"]
    assert "WiFi connected" in r.serial_lines()


def test_wifi_loss_triggers_reconnect_and_ota_restart(display):
    booted(display).http(500, "")
    display.cmd("wifi_link", 0).until(10000).dump()  # stop right after the failed poll
    r = display.execute()
    d = r.dumps[0]
    assert "WiFi lost, reconnecting..." in r.serial_lines()
    assert d["lcd0"] == "WiFi katkennut  "
    assert d["counts"]["wifi_begins"] == 2
    assert d["counts"]["ota_begins"] == 2


def test_no_reconnect_when_wifi_is_fine_but_server_errors(display):
    booted(display).http(500, "").run(10001).dump()
    d = display.execute().dumps[0]
    assert d["counts"]["wifi_begins"] == 1


def test_malformed_json_is_reported_and_does_not_crash(display):
    booted(display).http(200, "not json").http(200, api_json(price=2.5))
    display.run(10001).run(10000).dump()
    r = display.execute()
    assert any(l.startswith("Failed to parse JSON") for l in r.serial_lines())
    assert r.dumps[0]["lcd0"] == "Hinta nyt:  2.50"   # next poll recovers


def test_malformed_json_currently_renders_zeros_and_clears_leds(display):
    """Characterisation: the sketch logs the parse error but still renders the
    empty document, so the display shows 0.00 and all LEDs go off."""
    booted(display).http(200, api_json(green=1, yellow=0, red=0)).http(200, "{broken")
    display.run(10001).run(10000).dump()
    d = display.execute().dumps[0]
    assert d["lcd0"] == "Hinta nyt:  0.00"
    assert d["lcd1"] == "kW:0.00 P:0.00e "
    assert d["levels"] == {GREEN: 0, YELLOW: 0, RED: 0}


def test_missing_fields_default_to_zero(display):
    booted(display).http(200, {"avg_power": 1.5})
    display.run(10001).dump()
    d = display.execute().dumps[0]
    assert d["lcd0"] == "Hinta nyt:  0.00"
    assert d["lcd1"] == "kW:1.50 P:0.00e "


def test_polling_catches_up_after_a_long_blocking_reconnect(display):
    """Characterisation: the next-poll deadline advances by a fixed 10 s per
    request, so after a 30 s reconnect the display fires back-to-back polls
    until the schedule has caught up."""
    booted(display).http(500, "")
    display.cmd("wifi_link", 0).cmd("wifi_fail", 5)
    for _ in range(4):
        display.http(200, api_json())
    display.run(10001).run(100)
    reqs = display.execute().requests()
    assert reqs[0] == 10000
    burst = [t for t in reqs if t > 10000]
    assert len(burst) >= 3
    assert burst[-1] - burst[0] <= 5     # consecutive loop iterations
