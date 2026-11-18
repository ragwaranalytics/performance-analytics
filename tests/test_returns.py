import pytest

from ragwar_analytics.performance import simple_return


def test_simple_return_gain():
    assert simple_return(100.0, 110.0) == pytest.approx(0.10)


def test_simple_return_loss():
    assert simple_return(100.0, 90.0) == pytest.approx(-0.10)


def test_reject_nonpositive_beginning_value():
    with pytest.raises(ValueError, match="positive"):
        simple_return(0.0, 100.0)
