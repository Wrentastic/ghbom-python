import pytest
import time
from unittest.mock import patch, MagicMock
from ghbom.rate_limiter import RateLimiter, RateLimitError, GhCliNotFoundError, GhCliNotAuthenticatedError, RateLimitStatus


def test_rate_limiter_check_success():
    limiter = RateLimiter()
    mock_result = MagicMock()
    mock_result.stdout = '{"resources": {"core": {"remaining": 4500, "limit": 5000, "reset": 1743000000}}}'

    with patch("subprocess.run", return_value=mock_result):
        status = limiter.check()
        assert status.remaining == 4500
        assert status.limit == 5000
        assert status.reset_timestamp == 1743000000


def test_rate_limiter_check_gh_not_found():
    limiter = RateLimiter()
    with patch("subprocess.run", side_effect=FileNotFoundError()):
        with pytest.raises(GhCliNotFoundError):
            limiter.check()


def test_rate_limiter_check_not_authenticated():
    limiter = RateLimiter()
    from subprocess import CalledProcessError
    mock_err = CalledProcessError(4, "gh")
    with patch("subprocess.run", side_effect=mock_err):
        with pytest.raises(GhCliNotAuthenticatedError):
            limiter.check()


def test_rate_limiter_acquire_success():
    limiter = RateLimiter()
    mock_status = RateLimitStatus(remaining=4500, limit=5000, reset_timestamp=time.time() + 3600)
    with patch.object(limiter, 'check', return_value=mock_status):
        limiter.acquire()


def test_rate_limiter_acquire_rate_limited():
    limiter = RateLimiter(max_retries=1)
    future_time = time.time() + 60
    mock_status = RateLimitStatus(remaining=0, limit=5000, reset_timestamp=future_time)
    with patch.object(limiter, 'check', return_value=mock_status):
        with patch("time.sleep"):
            with pytest.raises(RateLimitError):
                limiter.acquire()


def test_rate_limiter_wait_if_needed():
    limiter = RateLimiter()
    with patch("time.sleep"):
        limiter.wait_if_needed(retry_count=2)
