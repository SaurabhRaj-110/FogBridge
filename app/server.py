"""Shared API for API Gateway HTTP v2 and a loopback development server."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from engine import change, initial, plan

ROOT = Path(__file__).parent
TABLE = None if os.getenv('AWS_SAM_LOCAL') == 'true' else os.getenv('ROOM_TABLE')
DB = os.getenv('ROOM_DB', '/tmp/fogbridge.sqlite' if os.getenv('AWS_SAM_LOCAL') == 'true' else 'fogbridge.sqlite')
if TABLE:
    import boto3
    store = boto3.client('dynamodb')


def read(key):
    if TABLE:
        item = store.get_item(TableName=TABLE, Key={'id': {'S': key}},
                              ConsistentRead=True).get('Item')
        return json.loads(item['body']['S']) if item else None
    with sqlite3.connect(DB) as db:
        db.execute('CREATE TABLE IF NOT EXISTS rooms(id TEXT PRIMARY KEY, rev INTEGER, body TEXT)')
        row = db.execute('SELECT body FROM rooms WHERE id=?', (key,)).fetchone()
        return json.loads(row[0]) if row else None


def save(key, record, old):
    body = json.dumps(record)
    if TABLE:
        args = dict(TableName=TABLE, Item={'id': {'S': key}, 'body': {'S': body},
                    'rev': {'N': str(record['rev'])}, 'expires': {'N': str(record['expires'])}},
                    ConditionExpression='attribute_not_exists(#k)' if old == 0 else '#k = :v',
                    ExpressionAttributeNames={'#k': 'id' if old == 0 else 'rev'})
        if old:
            args['ExpressionAttributeValues'] = {':v': {'N': str(old)}}
        try:
            store.put_item(**args)
            return True
        except store.exceptions.ConditionalCheckFailedException:
            return False
    with sqlite3.connect(DB) as db:
        if old:
            return db.execute('UPDATE rooms SET rev=?,body=? WHERE id=? AND rev=?',
                              (record['rev'], body, key, old)).rowcount == 1
        return db.execute('INSERT OR IGNORE INTO rooms VALUES(?,?,?)', (key, 1, body)).rowcount == 1


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def api(a):
    if not isinstance(a, dict):
        raise ValueError('Expected an object.')
    kind = a.get('action')
    if kind == 'new':
        key, token = secrets.token_hex(12), secrets.token_hex(24)
        r = dict(owner=digest(token), rev=1, expires=int(time.time())+86400, state=initial())
        read(key)
        if not save(key, r, 0):
            return 409, {'error': 'Try again.'}
    else:
        key, token = a.get('room'), a.get('token', '')
        if not isinstance(key, str) or not re.fullmatch('[0-9a-f]{24}', key) or not isinstance(token,str):
            raise ValueError('Invalid room.')
        r = read(key)
        if not r or r['expires'] <= time.time():
            return 404, {'error': 'Room missing or expired.'}
        if kind != 'read':
            if kind != 'claim' and not secrets.compare_digest(digest(token), r['owner']):
                return 403, {'error': 'Coordinator access required.'}
            old = r['rev']
            if a.get('rev') != old:
                return 409, {'error': 'Plan changed. Refreshed, please retry.'}
            r['state'] = change(r['state'], a)
            r['rev'] += 1
            if not save(key, r, old):
                return 409, {'error': 'Another update won. Check seats and retry.'}
    result = dict(room=key, rev=r['rev'], state=r['state'], plan=plan(r['state']),
                  coordinator=secrets.compare_digest(digest(token), r['owner']),
                  runtime='AWS Lambda + DynamoDB' if TABLE else 'Local Python + SQLite')
    if kind == 'new':
        result['token'] = token
    return 200, result


def dispatch(method, path, body, content_type):
    if method == 'GET' and path in ('/', '/app.js', '/style.css', '/night.svg'):
        mime = {'/':'text/html', '/app.js':'text/javascript', '/style.css':'text/css',
                '/night.svg':'image/svg+xml'}[path]
        return 200, mime, (ROOT / (path[1:] or 'index.html')).read_text()
    if method != 'POST' or path != '/api':
        return 404, 'text/plain', 'Not found'
    try:
        if len(body) > 4096 or content_type.split(';')[0] != 'application/json':
            raise ValueError('Expected a small JSON request.')
        data = json.loads(body)
        code, result = api(data)
        if TABLE and data.get('action') != 'read':
            print(json.dumps(dict(action=data.get('action'), status=code, rev=result.get('rev'),
                                  decision=result.get('plan', {}).get('best'))))
    except (ValueError, RecursionError) as exc:
        code, result = 400, {'error': str(exc)}
    return code, 'application/json', json.dumps(result)


def handler(event, context):
    http = event['requestContext']['http']
    body = event.get('body') or ''
    if event.get('isBase64Encoded'):
        body = base64.b64decode(body).decode(errors='replace')
    headers = {key.lower(): value for key, value in (event.get('headers') or {}).items()}
    status, mime, result = dispatch(http['method'], event['rawPath'], body,
                                    headers.get('content-type',''))
    if TABLE and context and status == 200 and mime == 'application/json':
        record = json.loads(result)
        record['execution'] = {'request':context.aws_request_id,
                               'region':os.environ.get('AWS_REGION',''),
                               'operation':'GetItem' if json.loads(body).get('action')=='read' else 'PutItem'}
        result = json.dumps(record)
    return dict(statusCode=status, headers={'content-type':mime+'; charset=utf-8',
                'cache-control':'no-store','referrer-policy':'no-referrer',
                'content-security-policy':"default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"},
                body=result)


class Local(BaseHTTPRequestHandler):
    def do_GET(self):
        n = min(4097, max(0, int(self.headers.get('Content-Length', 0))))
        out = handler({'requestContext':{'http':{'method':self.command}},
                       'rawPath':self.path.split('?')[0],
                       'headers':{'content-type':self.headers.get('Content-Type','')},
                       'body':self.rfile.read(n).decode(errors='replace')}, None)
        self.send_response(out['statusCode'])
        for k,v in out['headers'].items():
            self.send_header(k,v)
        self.end_headers()
        self.wfile.write(out['body'].encode())
    do_POST = do_GET


if __name__ == '__main__':
    ThreadingHTTPServer(('127.0.0.1', 8080), Local).serve_forever()
