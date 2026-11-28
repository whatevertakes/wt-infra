#!/usr/bin/env python3
"""Local coordinator prototype; no transport or command execution."""
import argparse
import json
import sqlite3
import sys
import time
import uuid

SCHEMA = '''
CREATE TABLE IF NOT EXISTS jobs (
 id TEXT PRIMARY KEY, task TEXT NOT NULL, state TEXT NOT NULL,
 max_attempts INTEGER NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
 worker TEXT, token TEXT, lease_until REAL, checkpoint TEXT, result TEXT,
 created REAL NOT NULL, updated REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
 seq INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT NOT NULL,
 at REAL NOT NULL, kind TEXT NOT NULL, detail TEXT NOT NULL
);
'''

class QueueError(Exception):
    pass

class Queue:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=10, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.executescript(SCHEMA)

    def event(self, job, now, kind, detail):
        self.db.execute('INSERT INTO events(job_id, at, kind, detail) VALUES(?,?,?,?)',
                        (job, now, kind, json.dumps(detail, ensure_ascii=False)))

    def transaction(self, action):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            result = action()
            self.db.execute('COMMIT')
            return result
        except BaseException:
            self.db.execute('ROLLBACK')
            raise

    def submit(self, task, max_attempts):
        if not task.strip() or not 1 <= max_attempts <= 100:
            raise QueueError('task must be nonempty; max attempts must be 1..100')
        now, job = time.time(), str(uuid.uuid4())
        def op():
            self.db.execute('INSERT INTO jobs(id,task,state,max_attempts,created,updated) VALUES(?,?,?,?,?,?)',
                            (job,task,'queued',max_attempts,now,now))
            self.event(job,now,'submitted',{'max_attempts':max_attempts})
            return job
        return self.transaction(op)

    def recover(self, now):
        rows = self.db.execute("SELECT id,attempts,max_attempts,worker FROM jobs WHERE state='running' AND lease_until<=?",(now,)).fetchall()
        for row in rows:
            state = 'queued' if row['attempts'] < row['max_attempts'] else 'failed'
            self.db.execute('UPDATE jobs SET state=?,worker=NULL,token=NULL,lease_until=NULL,updated=? WHERE id=?', (state,now,row['id']))
            self.event(row['id'],now,'lease_expired',{'worker':row['worker'],'next_state':state})
        return len(rows)

    def claim(self, worker, seconds):
        if not worker.strip() or not 1 <= seconds <= 86400:
            raise QueueError('worker must be nonempty; lease must be 1..86400 seconds')
        def op():
            now=time.time()
            self.recover(now)
            row=self.db.execute("SELECT id FROM jobs WHERE state='queued' ORDER BY created,id LIMIT 1").fetchone()
            if row is None: return None
            token=uuid.uuid4().hex
            self.db.execute("UPDATE jobs SET state='running',worker=?,token=?,lease_until=?,attempts=attempts+1,updated=? WHERE id=?",(worker,token,now+seconds,now,row['id']))
            self.event(row['id'],now,'claimed',{'worker':worker,'lease_seconds':seconds})
            return dict(self.db.execute('SELECT * FROM jobs WHERE id=?',(row['id'],)).fetchone())
        return self.transaction(op)

    def update(self, job, token, kind, value, seconds=0):
        def op():
            now=time.time()
            row=self.db.execute('SELECT * FROM jobs WHERE id=?',(job,)).fetchone()
            if not row or row['state']!='running' or row['token']!=token or row['lease_until']<=now:
                raise QueueError('lease missing, expired, or token no longer current')
            if kind=='heartbeat':
                if not 1 <= seconds <= 86400: raise QueueError('lease must be 1..86400 seconds')
                self.db.execute('UPDATE jobs SET lease_until=?,updated=? WHERE id=?',(now+seconds,now,job))
            elif kind=='checkpoint':
                self.db.execute('UPDATE jobs SET checkpoint=?,updated=? WHERE id=?',(value,now,job))
            elif kind in ('complete','fail'):
                state='done' if kind=='complete' else ('queued' if row['attempts'] < row['max_attempts'] else 'failed')
                self.db.execute('UPDATE jobs SET state=?,result=?,worker=NULL,token=NULL,lease_until=NULL,updated=? WHERE id=?',(state,value,now,job))
            else: raise QueueError('unknown update')
            self.event(job,now,kind,{'value':value} if kind != 'heartbeat' else {'lease_seconds':seconds})
        return self.transaction(op)

    def get(self, job):
        row=self.db.execute('SELECT id,task,state,max_attempts,attempts,worker,lease_until,checkpoint,result,created,updated FROM jobs WHERE id=?',(job,)).fetchone()
        if row is None: raise QueueError('job not found')
        obj=dict(row)
        obj['events']=[dict(r) for r in self.db.execute('SELECT seq,at,kind,detail FROM events WHERE job_id=? ORDER BY seq',(job,))]
        return obj


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',required=True,help='local coordinator database path')
    sub=p.add_subparsers(dest='cmd',required=True)
    q=sub.add_parser('submit'); q.add_argument('task'); q.add_argument('--max-attempts',type=int,default=3)
    q=sub.add_parser('claim'); q.add_argument('worker'); q.add_argument('--lease',type=int,default=60)
    q=sub.add_parser('get'); q.add_argument('job')
    sub.add_parser('recover')
    for name in ('heartbeat','checkpoint','complete','fail'):
        q=sub.add_parser(name); q.add_argument('job'); q.add_argument('token')
        if name=='heartbeat': q.add_argument('--lease',type=int,default=60)
        else: q.add_argument('value',help='checkpoint, result, or failure reference; do not include secrets')
    a=p.parse_args(); queue=Queue(a.db)
    if a.cmd=='submit': result=queue.submit(a.task,a.max_attempts)
    elif a.cmd=='claim': result=queue.claim(a.worker,a.lease)
    elif a.cmd=='get': result=queue.get(a.job)
    elif a.cmd=='recover': result=queue.transaction(lambda: queue.recover(time.time()))
    else:
        queue.update(a.job,a.token,a.cmd,getattr(a,'value',None),getattr(a,'lease',0)); result={'ok':True}
    print(json.dumps(result,ensure_ascii=False))

if __name__=='__main__':
    try: main()
    except (QueueError,sqlite3.Error,OSError) as exc:
        print(str(exc),file=sys.stderr); sys.exit(1)
