"""A forward may listen on an IPv6 address."""
import socket

import pytest

from dvsynq.tunnels import _Server


@pytest.mark.parametrize("host,family", [("127.0.0.1", socket.AF_INET), ("", socket.AF_INET), ("::1", socket.AF_INET6), ("[::1]", socket.AF_INET6)])
def test_listener_family(host, family):
    s = None
    try:
        s = _Server((host, 0), None, bind_and_activate=False)
        assert s.socket.family == family and "[" not in s.server_address[0]
        if family == socket.AF_INET6:
            try:
                s.server_bind()
            except OSError:
                pytest.skip("no IPv6 on this machine")
            assert s.server_address[1] > 0
    except OSError:
        pytest.skip("no IPv6 on this machine")
    finally:
        if s:
            s.server_close()
