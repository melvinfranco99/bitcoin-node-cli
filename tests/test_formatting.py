from bitcoin_node_cli.formatting import btc_to_sats, format_btc, format_duration, sats_to_btc


def test_format_btc_uses_fixed_eight_decimals():
    assert format_btc(1) == "1.00000000 BTC"
    assert format_btc(0.5) == "0.50000000 BTC"


def test_btc_to_sats_roundtrip():
    assert btc_to_sats(1.0) == 100_000_000
    assert btc_to_sats(0.00000001) == 1
    assert sats_to_btc(100_000_000) == 1.0


def test_format_duration_components():
    assert format_duration(5) == "5s"
    assert format_duration(65) == "1m 5s"
    assert format_duration(3661) == "1h 1m 1s"
    assert format_duration(90061) == "1d 1h 1m 1s"
