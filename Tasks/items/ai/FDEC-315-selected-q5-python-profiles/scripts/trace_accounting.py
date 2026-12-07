#!/usr/bin/env python3
"""Account for private diagnostic role traces without returning message data."""
import re

INPUT = re.compile(r'^FDEC315 input=(\d+) event=(begin|end)$')
GENERAL = re.compile(r'^FDEC315 role=([01]) general=(begin|ok|error)(?: origin=(UncalibratedModel|SafeFallback) attempts=(\d+)| category=(context|verification|backend|classifier))?$')
SECURITY = re.compile(r'^FDEC315 role=2 security=(begin|ok|context|verification|classifier)$')
PHASE = re.compile(r'^FDEC315 phase=(first|retry|restore|end)$')
GUARD = re.compile(r'^FDEC315 guard=denied purpose=(general|security)$')
NATIVE = re.compile(r'^FDEC315 native=(guard-enter|tokenize-enter|generate-enter|security-enter)$')
COMPOSE = re.compile(r'^FDEC315 compose=fallback-(833|1234)$')


def account(data, mask, expected, outcomes, denial=False):
    if type(mask) is not int or not 1 <= mask <= 7 or type(expected) is not int or not 1 <= expected <= 24:
        raise ValueError('invalid trace scope')
    if denial and (mask not in (1, 2, 4) or expected != 1):
        raise ValueError('invalid denial scope')
    if (not isinstance(outcomes, dict) or set(outcomes) != set(range(expected))
            or any(value not in ('valid', 'error', 'rejected_unattributed') for value in outcomes.values())):
        raise ValueError('incomplete result accounting')
    if not isinstance(data, bytes) or len(data) > 16 * 1024 * 1024 or not data.endswith(b'\n'):
        raise ValueError('incomplete trace')
    text = data.decode('utf-8', errors='strict')
    seen, current, active = {}, None, None
    for raw in text.splitlines():
        at = raw.find('FDEC315 ')
        if at < 0:
            continue
        line = raw[at:]
        match = INPUT.fullmatch(line)
        if match:
            index, event = int(match[1]), match[2]
            if event == 'begin':
                if current is not None or index != len(seen) or index >= expected:
                    raise ValueError('unexpected input start')
                current = {'phases': [], 'roles': {}, 'guards': [], 'native': {}, 'compositions': []}
                seen[index] = current
            else:
                if current is None or index != len(seen) - 1 or active is not None:
                    raise ValueError('unexpected input end')
                if not current['phases'] or current['phases'][0] != 'first' or current['phases'][-1] != 'end':
                    raise ValueError('incomplete worker phases')
                current = None
            continue
        if current is None:
            raise ValueError('telemetry outside input')
        match = PHASE.fullmatch(line)
        if match:
            phase = match[1]
            if active is not None or phase in current['phases']:
                raise ValueError('duplicate or overlapping phase')
            current['phases'].append(phase)
            if current['phases'] not in (['first'], ['first', 'end'], ['first', 'retry'],
                                          ['first', 'retry', 'restore'], ['first', 'retry', 'restore', 'end']):
                raise ValueError('unexpected worker phase order')
            continue
        match = GENERAL.fullmatch(line) or SECURITY.fullmatch(line)
        if match:
            general = bool(GENERAL.fullmatch(line))
            role = int(match[1]) if general else 2
            outcome = match[2] if general else match[1]
            if not mask & (1 << role) or not current['phases'] or current['phases'][-1] not in ('first', 'retry'):
                raise ValueError('unexpected role')
            key = (current['phases'][-1], role)
            if outcome == 'begin':
                if (active is not None or key in current['roles']
                        or (general and any(value is not None for value in (match[3], match[4], match[5])))):
                    raise ValueError('duplicate role begin')
                previous = [entry[1] for entry in current['roles'] if entry[0] == key[0]]
                if previous and role <= previous[-1]:
                    raise ValueError('out-of-order role')
                active = key
                current['roles'][key] = {'end': None, 'origin': None, 'attempts': None, 'category': None}
                current['native'][key] = []
            else:
                if active != key:
                    raise ValueError('unpaired role result')
                if general:
                    origin, attempts, category = match[3], match[4], match[5]
                    if ((outcome == 'ok' and (origin is None or attempts is None or category is not None))
                            or (outcome == 'error' and (category is None or origin is not None or attempts is not None))):
                        raise ValueError('invalid general result')
                    current['roles'][key].update(end=outcome, origin=origin,
                                                 attempts=int(attempts) if attempts else None, category=category)
                else:
                    current['roles'][key]['end'] = outcome
                    current['roles'][key]['category'] = outcome if outcome != 'ok' else None
                active = None
            continue
        match = NATIVE.fullmatch(line)
        if match:
            if active is None:
                raise ValueError('native call outside role')
            current['native'][active].append(match[1])
            continue
        match = GUARD.fullmatch(line)
        if match:
            if active is None or match[1] != ('security' if active[1] == 2 else 'general'):
                raise ValueError('guard outside matching role')
            current['guards'].append((active, match[1]))
            continue
        match = COMPOSE.fullmatch(line)
        if match:
            if active is not None:
                raise ValueError('composition inside role')
            current['compositions'].append(match[1])
            continue
        raise ValueError('unknown diagnostic marker')
    if current is not None or len(seen) != expected:
        raise ValueError('incomplete input accounting')

    totals = {'inputs': expected, 'full_paths': 0, 'fallbacks': 0, 'guard_denials': 0, 'retries': 0}
    for index, item in seen.items():
        totals['fallbacks'] += sum(key[1] != 2 and route['origin'] == 'SafeFallback'
                                   for key, route in item['roles'].items())
        phases = item['phases']
        if 'retry' in phases:
            if not any(key[0] == 'first' and route['category'] == 'context'
                       for key, route in item['roles'].items()):
                raise ValueError('retry without context failure')
            totals['retries'] += 1
        selected_phase = 'retry' if 'retry' in phases else 'first'
        roles = [(selected_phase, role) for role in range(3) if mask & (1 << role)]
        if denial:
            route = item['roles'].get(roles[0], {})
            expected_end, expected_category = ('classifier', 'classifier') if mask == 4 else ('error', 'backend')
            if (phases != ['first', 'end'] or outcomes[index] != 'rejected_unattributed'
                    or set(item['roles']) != {roles[0]} or len(item['guards']) != 1
                    or item['guards'][0][0] != roles[0] or any(item['native'].values())
                    or route.get('end') != expected_end or route.get('category') != expected_category):
                raise ValueError('guard denial not established')
            totals['guard_denials'] += 1
            continue
        if item['guards']:
            raise ValueError('qualified case had guard denial')
        good = outcomes[index] == 'valid'
        for key in roles:
            route, calls = item['roles'].get(key), item['native'].get(key, [])
            expected_calls = (['guard-enter', 'security-enter'] if key[1] == 2
                              else ['guard-enter', 'tokenize-enter', 'generate-enter'])
            if not route or route['end'] != 'ok' or calls != expected_calls:
                good = False
                continue
            if key[1] != 2:
                good &= route['origin'] == 'UncalibratedModel' and route['attempts'] == 1
        totals['full_paths'] += int(bool(good))
    return totals


def account_prefix(data, mask, expected, outcomes, explicit_unrun=(), denial=False):
    """Account only complete validated prefixes; never discard an uncertain tail.

    Outcomes and explicit unrun indexes must be validated from the protected
    case record by the caller. Missing markers are not evidence of no work.
    """
    if (not isinstance(data, bytes) or len(data) > 16 * 1024 * 1024
            or type(mask) is not int or not 1 <= mask <= 7
            or type(expected) is not int or not 1 <= expected <= 24 or not isinstance(outcomes, dict)
            or (denial and (mask not in (1, 2, 4) or expected != 1))):
        raise ValueError('invalid partial accounting input')
    if any(type(index) is not int or not 0 <= index < expected
           or value not in ('valid', 'error', 'rejected_unattributed') for index, value in outcomes.items()):
        raise ValueError('invalid partial result')
    unrun = set(explicit_unrun)
    if any(type(index) is not int or not 0 <= index < expected for index in unrun) or unrun & set(outcomes):
        raise ValueError('invalid unrun indexes')
    if unrun:
        first = min(unrun)
        if first == 0 or unrun != set(range(first, expected)) or outcomes.get(first - 1) != 'error':
            raise ValueError('unrun tail lacks an explicit preceding error')
    complete_lines = data.splitlines(keepends=True)
    prefix = bytearray()
    completed = 0
    validated_end = 0
    position = 0
    summary = {'inputs': 0, 'full_paths': 0, 'fallbacks': 0, 'guard_denials': 0, 'retries': 0}
    malformed = False
    for line in complete_lines:
        position += len(line)
        if not line.endswith(b'\n'):
            break
        prefix.extend(line)
        marker_at = line.find(b'FDEC315 input=')
        if marker_at < 0 or not line.rstrip(b'\r\n').endswith(b' event=end'):
            continue
        if completed not in outcomes:
            malformed = True
            break
        try:
            summary = account(bytes(prefix), mask, completed + 1,
                              {index: outcomes[index] for index in range(completed + 1)}, denial=denial)
        except (KeyError, ValueError, UnicodeDecodeError):
            malformed = True
            break
        completed += 1
        validated_end = position
    if any(index < completed for index in unrun):
        raise ValueError('completed input cannot be unrun')
    tail = data[validated_end:]
    truncated = bool(data and not data.endswith(b'\n'))
    try:
        tail_lines = tail.decode('utf-8', errors='strict').splitlines()
    except UnicodeDecodeError:
        tail_lines, malformed = [], True
    tail_markers = [line[line.index('FDEC315 '):] for line in tail_lines if 'FDEC315 ' in line]
    if completed == expected and (tail_markers or truncated or malformed):
        # A purported complete log with extra/truncated telemetry is not a
        # qualified complete run, even if an earlier prefix was parseable.
        return {'completed': 0, 'full_paths': 0, 'guard_denials': 0, 'fallbacks': 0,
                'retries': 0, 'explicit_unrun': 0, 'unconfirmed': expected,
                'trailing_partial': truncated, 'malformed_prefix': True}
    if tail_markers:
        opening = INPUT.fullmatch(tail_markers[0])
        if not opening or opening[2] != 'begin' or int(opening[1]) != completed or completed in unrun:
            malformed = True
        for marker in tail_markers[1:]:
            if INPUT.fullmatch(marker) or not any(pattern.fullmatch(marker) for pattern in
                    (GENERAL, SECURITY, PHASE, GUARD, NATIVE, COMPOSE)):
                malformed = True
        if any(INPUT.fullmatch(marker) and int(INPUT.fullmatch(marker)[1]) in unrun for marker in tail_markers):
            unrun = set()
    if malformed or truncated:
        unrun = set()
    return {'completed': completed, 'full_paths': summary['full_paths'],
            'guard_denials': summary['guard_denials'], 'fallbacks': summary['fallbacks'],
            'retries': summary['retries'], 'explicit_unrun': len(unrun),
            'unconfirmed': expected - completed - len(unrun),
            'trailing_partial': truncated, 'malformed_prefix': malformed}
