from datetime import date

import pytest

from src.risk import RiskManager


def _rm(**kwargs) -> RiskManager:
    defaults = dict(
        quote_per_trade=100.0,
        max_open_positions=2,
        stop_loss_pct=2.0,
        take_profit_pct=4.0,
        max_daily_loss=50.0,
    )
    defaults.update(kwargs)
    return RiskManager(**defaults)


def test_can_open_initial():
    rm = _rm()
    assert rm.can_open() is True


def test_max_positions_blocks_open():
    rm = _rm(max_open_positions=1)
    rm.build_position(1000.0)
    assert rm.can_open() is False


def test_daily_loss_blocks_open():
    # quote=100, price=1000 → amount=0.1, zarar=%2 = 2 USDT → limit=1 USDT ile tetiklenir
    rm = _rm(max_daily_loss=1.0)
    pos = rm.build_position(1000.0)
    rm.record_close(pos, 1000.0 * 0.98)  # zarar = 0.1 * 20 = 2 USDT > 1 USDT
    assert rm.can_open() is False


def test_stop_and_target_calculation():
    rm = _rm(stop_loss_pct=2.0, take_profit_pct=4.0)
    pos = rm.build_position(1000.0)
    assert abs(pos.stop - 980.0) < 0.01
    assert abs(pos.target - 1040.0) < 0.01


def test_check_exits_stop():
    rm = _rm()
    pos = rm.build_position(1000.0)
    hits = rm.check_exits(979.0)
    assert pos in hits


def test_check_exits_target():
    rm = _rm()
    pos = rm.build_position(1000.0)
    hits = rm.check_exits(1041.0)
    assert pos in hits


def test_check_exits_no_trigger():
    rm = _rm()
    rm.build_position(1000.0)
    hits = rm.check_exits(1010.0)
    assert hits == []


def test_record_close_pnl_accumulates():
    rm = _rm()
    pos = rm.build_position(1000.0)
    pnl = rm.record_close(pos, 1040.0)
    assert pnl > 0
    assert rm.cumulative_pnl > 0
    assert len(rm.open_positions) == 0


def test_daily_loss_limit_hit():
    # quote=100, price=1000 → amount=0.1, zarar=%2 = 2 USDT → limit=1 USDT ile tetiklenir
    rm = _rm(max_daily_loss=1.0)
    pos = rm.build_position(1000.0)
    rm.record_close(pos, 980.0)  # zarar = 0.1 * 20 = 2 USDT > 1 USDT
    assert rm.daily_loss_limit_hit() is True


def test_daily_reset():
    rm = _rm(max_daily_loss=10.0)
    pos = rm.build_position(1000.0)
    rm.record_close(pos, 980.0)
    rm._daily_loss_date = date(2000, 1, 1)  # geçmiş tarih
    rm._reset_daily_if_needed()
    assert rm._daily_loss == 0.0
