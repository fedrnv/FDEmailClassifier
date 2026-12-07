#!/usr/bin/env python3
"""Validate complete traces; never discard partial or failed case evidence.

The caller must check cache openings separately and account for rejected or
partial traces as errors. A rejection is not an unrun case or a missing result.
"""
import re


def check_cache(log, expected_opens):
    groups = [[]]
    opening = True
    for line in log.splitlines():
        if 'FDEC313 request index=' in line:
            if opening:
                if groups[-1] != [0, 1, 2]:
                    raise RuntimeError('incomplete startup cache')
                opening = False
            continue
        if 'FDEC313 phase=large_open_begin ' in line or 'FDEC313 phase=restore_begin ' in line:
            if opening:
                raise RuntimeError('overlapping cache openings')
            groups.append([])
            opening = True
            continue
        if 'FDEC313 phase=large_open_done ' in line or 'FDEC313 phase=restore_done ' in line:
            if not opening or groups[-1] != [0, 1, 2]:
                raise RuntimeError('incomplete reopen cache')
            opening = False
            continue
        if 'FDEC313 cache ' not in line:
            continue
        if not opening:
            raise RuntimeError('cache observation outside opening')
        match = re.search(r'FDEC313 cache role=(\d+) flags=(-?\d+) ubatch=(\d+)$', line)
        if not match:
            raise RuntimeError('malformed cache observation')
        role, flags, batch = map(int, match.groups())
        if role not in (0, 1, 2) or flags < 0 or flags & 3 or flags & 24 != 24 or batch != 512:
            raise RuntimeError('unexpected cache or microbatch')
        groups[-1].append(role)
    if opening or len(groups) != expected_opens or any(group != [0, 1, 2] for group in groups):
        raise RuntimeError('missing or reordered cache observations')
    return sum(map(len, groups))


def records(log, indices):
    result = {index:{'phases':[],'roles':{},'guards':{},'decodes':{},'generation':{},'order':{}} for index in indices}
    seen = []
    current, phase = None, None
    pattern = re.compile(r'FDEC313 (?:(request|guard|decode|generation) |(phase|role)=)(.*)$')
    for line in log.splitlines():
        if 'FDEC313 cache ' in line:
            continue  # Validated separately by check_cache().
        match = pattern.search(line)
        if not match:
            if 'FDEC313 ' in line:
                raise RuntimeError('malformed telemetry')
            continue
        separated, attached, text = match.groups()
        label = separated or attached
        if attached:
            text = attached + '=' + text
        values = {}
        for field in text.split():
            key, sep, value = field.partition('=')
            if not sep or key in values:
                raise RuntimeError('malformed telemetry fields')
            values[key] = value
        if label == 'request':
            if set(values) != {'index'}:
                raise RuntimeError('bad request marker')
            current = int(values['index'])
            if current not in result or current in seen:
                raise RuntimeError('unexpected request index')
            seen.append(current)
            phase = None
            continue
        if current is None:
            raise RuntimeError('telemetry outside request')
        item = result[current]
        if label == 'phase':
            name = values.get('phase')
            expected = {
                'first_begin':{'phase','context'}, 'first_end':{'phase','context','context_error'},
                'large_open_begin':{'phase','owners'}, 'large_open_done':{'phase','owners','millis'},
                'retry_begin':{'phase','context'}, 'retry_end':{'phase','context_error'},
                'restore_begin':{'phase','owners'}, 'restore_done':{'phase','owners','context','millis'},
            }
            if name not in expected or set(values) != expected[name]:
                raise RuntimeError('bad phase record')
            if name == 'first_begin':
                phase = 'first'
            elif name == 'retry_begin':
                phase = 'retry'
            elif name in ('first_end','retry_end'):
                phase = None
            item['phases'].append(values)
            continue
        if phase not in ('first','retry'):
            raise RuntimeError('role telemetry outside phase')
        if label == 'role':
            role = int(values.get('role','-1'))
            if role in (0,1):
                if set(values) != {'role','kind','outcome','status','attempts'} or values['kind'] != 'general':
                    raise RuntimeError('bad general route')
                valid = ((values['outcome'] == 'error' and values['attempts'] == '0'
                          and values['status'] in ('context','verification','backend','classifier'))
                         or (values['outcome'] == 'SafeFallback' and values['attempts'] == '1'
                             and values['status'] == 'Abstained')
                         or (values['outcome'] == 'UncalibratedModel' and values['attempts'] == '1'
                             and values['status'] in ('Classified','Unknown','Abstained')))
                if not valid:
                    raise RuntimeError('bad origin or attempts')
            elif role == 2:
                if (set(values) != {'role','kind','outcome'} or values['kind'] != 'security'
                        or values['outcome'] not in ('ok','context','verification','classifier')):
                    raise RuntimeError('bad security route')
            else:
                raise RuntimeError('bad role')
            key = (phase,role)
            if key in item['roles']:
                raise RuntimeError('duplicate route')
            item['roles'][key] = values
            item['order'].setdefault(key, []).append('role')
        elif label == 'guard':
            if set(values) != {'role','general','tokens','capacity'}:
                raise RuntimeError('bad guard record')
            role = int(values['role'])
            if role not in (0,1,2) or int(values['general']) != int(role != 2):
                raise RuntimeError('bad guard role')
            tokens, capacity = int(values['tokens']), int(values['capacity'])
            if capacity <= 0 or tokens == 0 or tokens == -2147483648 or tokens > capacity or (tokens < 0 and -tokens <= capacity):
                raise RuntimeError('invalid native guard count')
            item['guards'].setdefault((phase,role),[]).append(values)
            item['order'].setdefault((phase,role), []).append('guard')
        elif label == 'generation':
            if set(values) != {'role','tokens','context','reserve'}:
                raise RuntimeError('bad generation record')
            role = int(values['role'])
            if (role not in (0,1) or (phase,role) in item['generation']
                    or int(values['tokens']) <= 0 or int(values['context']) <= 0 or int(values['reserve']) != 512):
                raise RuntimeError('invalid generation')
            item['generation'][(phase,role)] = values
            item['order'].setdefault((phase,role), []).append('generation')
        elif label == 'decode':
            role = int(values.get('role','-1'))
            expected = {'role','kind','status','tokens','context'} if role == 2 else {'role','kind','status'}
            if set(values) != expected or role not in (0,1,2) or values['kind'] != ('security' if role == 2 else 'general'):
                raise RuntimeError('bad decode record')
            int(values['status'])
            if role == 2 and (int(values['tokens']) <= 0 or int(values['context']) <= 0):
                raise RuntimeError('bad security decode counts')
            key = (phase,role)
            if key in item['decodes']:
                raise RuntimeError('duplicate decode')
            item['decodes'][key] = values
            item['order'].setdefault(key, []).append('decode')
    if seen != indices:
        raise RuntimeError('missing or reordered request markers')
    return result


def phase_names(trace):
    return [record['phase'] for record in trace['phases']]


def check_result_trace(mode, row, trace):
    if mode not in ('small', 'large', 'adaptive', 'long'):
        raise RuntimeError('invalid comparison mode')
    if row.get('outcome') not in ('schema_valid', 'error'):
        raise RuntimeError('invalid request outcome')
    phases = trace['phases']
    names = phase_names(trace)
    if names[:2] != ['first_begin','first_end']:
        raise RuntimeError('missing first phase')
    expected_context = '1280' if mode in ('small','adaptive') else '2048'
    if phases[0]['context'] != expected_context or phases[1]['context'] != expected_context:
        raise RuntimeError('wrong first context')
    if phases[1]['context_error'] not in ('true','false'):
        raise RuntimeError('bad context signal')
    if mode == 'adaptive' and phases[1]['context_error'] != 'true':
        raise RuntimeError('adaptive long case did not overflow')
    if mode == 'adaptive' and phases[1]['context_error'] == 'true':
        expected = ['first_begin','first_end','large_open_begin','large_open_done','retry_begin','retry_end','restore_begin','restore_done']
        if names != expected[:len(names)] or (row['outcome'] == 'schema_valid' and names != expected):
            raise RuntimeError('invalid adaptive phase sequence')
        by_name = {part['phase']:part for part in phases}
        for name,owner in (('large_open_begin','0'),('large_open_done','1'),('restore_begin','0'),('restore_done','1')):
            if name in by_name and by_name[name]['owners'] != owner:
                raise RuntimeError('unexpected owner during reopen')
        if 'retry_begin' in by_name and by_name['retry_begin']['context'] != '2048':
            raise RuntimeError('wrong retry context')
        if 'retry_end' in by_name and by_name['retry_end']['context_error'] not in ('true', 'false'):
            raise RuntimeError('invalid retry context signal')
        if row['outcome'] == 'schema_valid' and ('retry_end' not in by_name or by_name['retry_end']['context_error'] != 'false'):
            raise RuntimeError('valid result has failed retry')
        if 'restore_done' in by_name and by_name['restore_done']['context'] != '1280':
            raise RuntimeError('wrong restored context')
        for name in ('large_open_done','restore_done'):
            if name in by_name and int(by_name[name]['millis']) < 0:
                raise RuntimeError('invalid reopen timing')
        overflow = False
        for role in (0, 1, 2):
            outcome = trace['roles'].get(('first', role), {})
            role_context = ((role == 2 and outcome.get('outcome') == 'context')
                            or (role != 2 and outcome.get('outcome') == 'error' and outcome.get('status') == 'context'))
            guards = trace['guards'].get(('first', role), [])
            order = trace['order'].get(('first', role), [])
            max_guards = 1 if role == 2 else 2
            guard_overflow = (0 < len(guards) <= max_guards
                              and all(int(v['tokens']) > 0 for v in guards[:-1])
                              and int(guards[-1]['tokens']) < 0
                              and -int(guards[-1]['tokens']) > int(guards[-1]['capacity'])
                              and order == ['guard'] * len(guards) + ['role'])
            generation = trace['generation'].get(('first', role))
            generation_overflow = bool(role != 2 and generation and len(guards) == 2
                                       and all(int(v['tokens']) > 0 for v in guards)
                                       and int(generation['tokens']) + int(generation['reserve']) > int(generation['context'])
                                       and order == ['guard', 'guard', 'generation', 'role'])
            overflow |= role_context and (guard_overflow or generation_overflow)
        if not overflow:
            raise RuntimeError('retry lacks matching native context overflow')
    elif names != ['first_begin','first_end']:
        raise RuntimeError('unexpected adaptive phase')
    elif row['outcome'] == 'schema_valid' and phases[1]['context_error'] != 'false':
        raise RuntimeError('valid result has failed first context')
    general_count = sum(1 for (phase,role),value in trace['decodes'].items() if role in (0,1))
    if general_count != row['native_decode_calls']:
        raise RuntimeError('decode counter mismatch')
    for (phase,role),guard in trace['guards'].items():
        context = 2048 if phase == 'retry' else int(expected_context)
        if any(int(v['capacity']) != context for v in guard):
            raise RuntimeError('guard context mismatch')
    for (phase,role),value in trace['generation'].items():
        context = 2048 if phase == 'retry' else int(expected_context)
        if int(value['context']) != context or int(value['reserve']) != 512:
            raise RuntimeError('generation reservation mismatch')
    for (phase,role),value in trace['decodes'].items():
        if role == 2:
            context = 2048 if phase == 'retry' else int(expected_context)
            if int(value['context']) != context or not 0 < int(value['tokens']) <= context:
                raise RuntimeError('security decode context mismatch')
    if row['outcome'] == 'schema_valid':
        final = 'retry' if 'retry_begin' in names else 'first'
        for role in (0,1,2):
            if (final,role) not in trace['roles']:
                raise RuntimeError('valid result lacks a role outcome')
            required = 1 if role == 2 else 2
            if len(trace['guards'].get((final,role),[])) != required or any(int(v['tokens']) <= 0 for v in trace['guards'][(final,role)]):
                raise RuntimeError('valid result lacks completed guards')
            outcome = trace['roles'][(final,role)]['outcome']
            if outcome in ('error','context','verification','classifier','backend'):
                raise RuntimeError('valid result contains failed role')
            # A selected usable general output or a security decision requires
            # a completed native decode. A general SafeFallback can still be
            # composed with the other provider; retain rather than hide it.
            if role == 2 or outcome == 'UncalibratedModel':
                if (final,role) not in trace['decodes'] or trace['decodes'][(final,role)]['status'] != '0':
                    raise RuntimeError('selected result lacks successful native decode')
                expected_order = ['guard', 'decode', 'role'] if role == 2 else ['guard', 'guard', 'generation', 'decode', 'role']
                if trace['order'].get((final,role)) != expected_order:
                    raise RuntimeError('selected role trace is incomplete or out of order')
                if role != 2:
                    generated = trace['generation'][(final,role)]
                    if int(generated['tokens']) + int(generated['reserve']) > int(generated['context']):
                        raise RuntimeError('successful role exceeded native context')
        if trace['roles'][(final,2)]['outcome'] != 'ok':
            raise RuntimeError('valid result lacks security completion')
    return names


def all_roles_completed(mode, row, trace):
    """Distinguish a validated full result from error or provider fallback."""
    check_result_trace(mode, row, trace)
    if row['outcome'] != 'schema_valid':
        return False
    final = 'retry' if 'retry_begin' in phase_names(trace) else 'first'
    return all(trace['roles'].get((final, role), {}).get('outcome') == 'UncalibratedModel' for role in (0, 1)) and trace['roles'].get((final, 2), {}).get('outcome') == 'ok'
