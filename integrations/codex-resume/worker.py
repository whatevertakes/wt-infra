#!/usr/bin/env python3
"""Opt-in, single-owner Codex CLI job runner. Never attaches to a Herdr pane."""
import argparse
import fcntl
import datetime as dt
import json
import os
from pathlib import Path
import queue
import re
import shutil
import stat
import subprocess
import sys
import threading
import time
import uuid

CONTINUE = ('Continue the previous unfinished user request using the existing session and artifacts. '
            'Inspect current state first, do not repeat completed or externally visible actions, '
            'and stop for any approval, uncertain ownership, or ambiguous previous result.')


def save(path, state):
    tmp = path.with_name('.state.tmp')
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w') as f:
        json.dump(state, f, sort_keys=True); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, path)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)


def rate_snapshot(binary="codex", timeout=15):
    """Read a fresh snapshot from an owned short-lived stdio app server; never mutate quota."""
    proc = subprocess.Popen([binary, 'app-server'], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True, bufsize=1)
    lines = queue.Queue()
    def read():
        for line in proc.stdout: lines.put(line)
    threading.Thread(target=read, daemon=True).start()
    def send(x): proc.stdin.write(json.dumps(x) + '\n'); proc.stdin.flush()
    try:
        send({'id': 1, 'method': 'initialize', 'params': {'clientInfo': {'name': 'wt-quota-read', 'version': '1'}}})
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            try: x = json.loads(lines.get(timeout=min(1, max(.001, end-time.monotonic()))))
            except queue.Empty: continue
            if x.get('id') == 1:
                if 'error' in x: raise ValueError('app-server initialization failed')
                send({'method': 'initialized'}); send({'id': 2, 'method': 'account/rateLimits/read'})
            elif x.get('id') == 2:
                if 'error' in x or not isinstance(x.get('result'), dict): raise ValueError('quota read failed')
                return x['result']
        raise ValueError('quota read timed out')
    finally:
        proc.terminate()
        try: proc.wait(timeout=3)
        except subprocess.TimeoutExpired: proc.kill(); proc.wait()


def quota_ready(result, now, failed_reset):
    if result.get('ordinaryUsageAllowed') is not True or now < failed_reset: return False
    limit = result.get('rateLimits')
    if not isinstance(limit, dict) or limit.get('limitId') != 'codex' or limit.get('spendControlReached') is not False: return False
    if limit.get('individualLimit') is not None or limit.get('rateLimitReachedType') is not None: return False
    pools = result.get('rateLimitsByLimitId')
    if not isinstance(pools, dict) or set(pools) != {'codex'} or pools['codex'] != limit: return False
    for name, minutes in [('primary', 300), ('secondary', 10080)]:
        w = limit.get(name)
        if not isinstance(w, dict) or w.get('windowDurationMins') != minutes: return False
        used = w.get('usedPercent'); reset = w.get('resetsAt')
        if type(used) not in (int, float) or not 0 <= used < 100 or type(reset) is not int or reset <= now: return False
    return True


def session_path(thread):
    codex_dir = Path(os.environ['CODEX_HOME']) if os.environ.get('CODEX_HOME') else Path.home()/'.codex'
    paths = list((codex_dir/'sessions').glob('*/*/*/*' + thread + '.jsonl'))
    if len(paths) != 1 or paths[0].is_symlink(): raise ValueError('session transcript missing or ambiguous')
    return paths[0]


def latest_result(thread):
    path = session_path(thread); start = None; terminal = None; last_rates = {}; rate_time = None; terminal_time = None; user_texts = []
    with path.open(encoding='utf8') as f:
        for line in f:
            item = json.loads(line); payload = item.get('payload') or {}
            if item.get('type') == 'response_item' and payload.get('type') == 'message' and payload.get('role') == 'user':
                if terminal is not None: raise ValueError('user input arrived after the last completed turn')
                if start is not None:
                    user_texts.extend(part.get('text') for part in payload.get('content', []) if isinstance(part, dict) and part.get('type') == 'input_text' and isinstance(part.get('text'), str))
            if item.get('type') != 'event_msg': continue
            kind = payload.get('type')
            if kind == 'token_count':
                limits = payload.get('rate_limits') or {}
                if limits.get('limit_id') == 'codex': last_rates = limits; rate_time = item.get('timestamp')
            elif kind == 'task_started': start = payload.get('turn_id'); terminal = None; last_rates = {}; rate_time = None; user_texts = []
            elif kind == 'task_complete' and payload.get('turn_id') == start:
                terminal = payload; terminal_time = item.get('timestamp')
            elif kind == 'turn_aborted': terminal = None
    if not start or not terminal: raise ValueError('latest turn is active or has no terminal result')
    if terminal.get('error') is not None:
        try:
            age = (dt.datetime.fromisoformat(terminal_time.replace('Z','+00:00')) - dt.datetime.fromisoformat(rate_time.replace('Z','+00:00'))).total_seconds()
        except (AttributeError, ValueError, TypeError): raise ValueError('quota sample time unavailable')
        if not 0 <= age <= 120: raise ValueError('quota sample is stale')
    return start, terminal, last_rates, user_texts


def failure_reset(terminal, limits, now):
    error = terminal.get('error')
    if not isinstance(error, dict) or error.get('codex_error_info') != 'usage_limit_exceeded':
        raise ValueError('failure is not an explicit usage-limit error')
    failed_at = terminal.get('completed_at')
    if type(failed_at) is not int or failed_at <= 0 or failed_at > now + 60: raise ValueError('invalid failure timestamp')
    primary = limits.get('primary'); secondary = limits.get('secondary')
    if not isinstance(primary, dict) or primary.get('window_minutes') != 300: raise ValueError('five-hour window unavailable')
    if not isinstance(secondary, dict) or secondary.get('window_minutes') != 10080: raise ValueError('weekly window unavailable')
    exhausted = []
    for w in (primary, secondary):
        used, reset = w.get('used_percent'), w.get('resets_at')
        if type(used) not in (int, float) or not 0 <= used <= 100 or type(reset) is not int: raise ValueError('invalid limit window')
        if used >= 100:
            if reset <= failed_at or reset > now + 8*86400: raise ValueError('invalid reset')
            exhausted.append(reset)
    if not exhausted: raise ValueError('no exhausted window evidenced')
    return max(exhausted)


def confirm_receipt(user_texts, sent_prompt, marker):
    if sent_prompt.count(marker) != 1 or user_texts.count(sent_prompt) != 1:
        raise ValueError('prompt receipt is missing or ambiguous')
    if sum(marker in text for text in user_texts) != 1:
        raise ValueError('attempt marker is missing or duplicated')


def run_turn(state, path, prompt, first):
    state['phase'] = 'starting' if first else 'dispatching'
    state['current_marker'] = 'WT_ATTEMPT_' + uuid.uuid4().hex
    save(path, state)  # Crash before or after submission is ambiguous and will not be retried.
    args = [state['codex_binary'], '-s', state['sandbox'], 'exec', '--json']
    if first: args += ['-C', state['cwd'], '-']
    else: args += ['resume', state['thread'], '-']
    logfile = path.parent / ('attempt-%02d.jsonl' % (state['attempts'] + 1))
    errfile = path.parent / ('attempt-%02d.stderr' % (state['attempts'] + 1))
    state['attempts'] += 1; save(path, state)
    with logfile.open('x') as out, errfile.open('x') as err:
        p = subprocess.Popen(args, cwd=state['cwd'], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=err, text=True, bufsize=1)
        sent_prompt = prompt + '\n\nExecution marker (metadata only): ' + state['current_marker'] + '\n'
        p.stdin.write(sent_prompt); p.stdin.close()
        seen_thread = None; started = False; completed = False
        for line in p.stdout:
            out.write(line); out.flush()
            event = json.loads(line)
            if event.get('type') == 'thread.started':
                candidate = str(uuid.UUID(event['thread_id']))
                if seen_thread or (state.get('thread') and state['thread'] != candidate): raise ValueError('thread identity mismatch')
                seen_thread = candidate; state['thread'] = candidate; save(path, state)
            elif event.get('type') == 'turn.started': started = True
            elif event.get('type') == 'turn.completed': completed = True
        rc = p.wait()
    if not seen_thread: raise ValueError('thread ID not observed')
    turn, terminal, limits, user_texts = latest_result(seen_thread)
    confirm_receipt(user_texts, sent_prompt, state['current_marker'])
    if not first and turn == state.get('last_turn'):
        raise ValueError('new turn was not observed in the session transcript')
    if rc == 0 and started and completed and terminal.get('error') is None:
        state.update(phase='completed', last_turn=turn); save(path,state); return
    reset = failure_reset(terminal, limits, int(time.time()))
    state.update(phase='waiting_quota', last_turn=turn, reset_at=reset); save(path,state)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('job_dir',type=Path); p.add_argument('--create',action='store_true'); p.add_argument('--prepare',action='store_true', help='create an inactive registered job for systemd')
    p.add_argument('--prompt-file',type=Path); p.add_argument('--cwd',type=Path)
    p.add_argument('--sandbox', choices=('read-only','workspace-write'),default='read-only')
    p.add_argument('--max-resumes', type=int, default=2); p.add_argument('--poll-seconds', type=int, default=300); p.add_argument('--max-quota-checks', type=int, default=12)
    a=p.parse_args(); job=a.job_dir
    if a.create and a.prepare: p.error('use only one of --create and --prepare')
    if a.create or a.prepare:
        if not a.prompt_file or not a.cwd or not 1 <= a.max_resumes <= 10 or not 60 <= a.poll_seconds <= 3600 or not 1 <= a.max_quota_checks <= 100: p.error('create requires prompt-file, cwd and bounded retry settings')
        os.mkdir(job,0o700)
    info=job.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077: raise ValueError('job directory must be owned and private')
    fd=os.open(job/'lock',os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    try: fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError: raise ValueError('job is already owned by another worker')
    path=job/'state.json'
    if a.create or a.prepare:
        cwd=a.cwd.resolve(strict=True)
        if not cwd.is_dir():raise ValueError('cwd must be directory')
        prompt=a.prompt_file.read_text()
        if not prompt.strip() or len(prompt.encode())>65536:raise ValueError('prompt empty or too large')
        binary=shutil.which('codex')
        if not binary: raise ValueError('codex binary not found')
        state={'version':1,'phase':'new','cwd':str(cwd),'codex_binary':str(Path(binary).resolve()),'sandbox':a.sandbox,'max_resumes':a.max_resumes,'poll_seconds':a.poll_seconds,'max_quota_checks':a.max_quota_checks,'attempts':0,'thread':None}
        prompt_path=job/'prompt.txt'
        prompt_fd=os.open(prompt_path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(prompt_fd,'w') as f: f.write(prompt);f.flush();os.fsync(f.fileno())
        state['phase']='ready';save(path,state)
        if a.prepare: print(json.dumps({'phase':'ready','job':str(job)}));return 0
    else:
        if path.is_symlink() or not path.is_file(): raise ValueError('state must be a regular file')
        state=json.loads(path.read_text())
    if state['phase']=='ready':
        if (job/'prompt.txt').is_symlink() or not (job/'prompt.txt').is_file(): raise ValueError('prompt must be a regular file')
        prompt=(job/'prompt.txt').read_text();run_turn(state,path,prompt,True)
    if state['phase'] in ('starting','dispatching','new'):
        state.update(phase='manual',reason='uncertain process or delivery after interruption');save(path,state);return 1
    while state['phase']=='waiting_quota':
        if state['attempts']-1 >= state['max_resumes']:
            state.update(phase='manual',reason='resume limit reached');save(path,state);return 1
        delay = max(0,state['reset_at']-int(time.time())+30)
        if delay: time.sleep(delay)
        turn, terminal, _, user_texts = latest_result(state['thread'])
        if sum(state['current_marker'] in text for text in user_texts) != 1:
            raise ValueError('attempt marker no longer matches')
        if turn != state['last_turn'] or (terminal.get('error') or {}).get('codex_error_info') != 'usage_limit_exceeded':
            raise ValueError('session changed after quota failure; refusing continuation')
        try: allowed=quota_ready(rate_snapshot(state['codex_binary']),int(time.time()),state['reset_at'])
        except (OSError,ValueError,subprocess.SubprocessError) as exc:
            allowed=False;state['last_quota_error']=str(exc)
        if not allowed:
            # A time window or model-specific limit may still be in force; no paid reset or switch.
            state['quota_checks'] = state.get('quota_checks',0)+1;save(path,state)
            if state['quota_checks'] >= state['max_quota_checks']:
                state.update(phase='manual',reason='quota did not become verifiably available');save(path,state);return 1
            time.sleep(state['poll_seconds']);continue
        state['quota_checks']=0;run_turn(state,path,CONTINUE,False)
    print(json.dumps({'phase':state['phase'],'thread':state.get('thread'),'attempts':state['attempts']}))
    return 0 if state['phase']=='completed' else 1

if __name__=='__main__':
    try: sys.exit(main())
    except (OSError,ValueError,KeyError,json.JSONDecodeError,subprocess.SubprocessError) as exc:
        print('Stopped for manual review:',exc,file=sys.stderr);sys.exit(1)
