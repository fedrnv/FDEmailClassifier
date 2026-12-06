#!/usr/bin/env python3
"""Stage the revised candidate without changing the first failed attempt."""
import prepare_vps

OLD = '/root/fdec304-q8kv-20261206'
NEW = '/root/fdec304-q8kv-v3-20261206'
prepare_vps.ROOT = NEW
prepare_vps.RECEIVER = prepare_vps.RECEIVER.replace(OLD,NEW)
prepare_vps.VERIFY = prepare_vps.VERIFY.replace(OLD,NEW)

if __name__ == '__main__':
    prepare_vps.main()
