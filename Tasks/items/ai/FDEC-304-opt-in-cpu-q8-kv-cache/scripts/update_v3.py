#!/usr/bin/env python3
"""Bind reviewed test fixes before starting the v3 build."""
import prepare_vps
import update_vps

OLD = '/root/fdec304-q8kv-20261206'
NEW = '/root/fdec304-q8kv-v3-20261206'
prepare_vps.ROOT = NEW
prepare_vps.VERIFY = prepare_vps.VERIFY.replace(OLD,NEW)
update_vps.ROOT = NEW
update_vps.CHECK = update_vps.CHECK.replace(OLD,NEW)

if __name__ == '__main__':
    update_vps.main()
