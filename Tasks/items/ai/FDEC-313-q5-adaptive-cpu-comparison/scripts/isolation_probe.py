#!/usr/bin/env python3
"""Exercise network and inherited-descriptor controls without private inputs."""
import socket
import sys
import private_prepare


def main(mode):
    if mode == 'isolated':
        unit = 'fdec313-isolation-controls-v1'
        private_prepare.check_isolation(unit)
        with socket.socket(socket.AF_ALG, socket.SOCK_SEQPACKET, 0):
            try:
                private_prepare.check_isolation(unit)
            except RuntimeError as error:
                if str(error) != 'inherited socket':
                    raise
            else:
                raise RuntimeError('open socket was not detected')
        private_prepare.check_isolation(unit)
    elif mode == 'shared-network':
        try:
            private_prepare.check_isolation('fdec313-isolation-denied-v1')
        except RuntimeError as error:
            if str(error) != 'network namespace is not private':
                raise
        else:
            raise RuntimeError('shared network was not rejected')
    else:
        raise ValueError('unknown control')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(1)
    raise SystemExit(private_prepare.run_sanitized(lambda: main(sys.argv[1])))
