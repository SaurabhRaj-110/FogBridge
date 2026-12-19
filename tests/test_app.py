import sys, tempfile, unittest, json, os
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
sys.path.insert(0,'app')
import engine as e
import server as srv


class TestTrip(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir='.')
        self.addCleanup(self.tmp.cleanup)
        srv.DB=os.path.join(self.tmp.name,'test.sqlite')
        self.room=srv.api({'action':'new'})[1]
        self.req={k:self.room[k] for k in ('room','token','rev')}

    def post(self, action, **kw):
        return srv.api({**self.req,'action':action,**kw})

    def test_policy(self):
        s=e.initial()
        self.assertEqual(e.plan(s)['best']['d'],17)
        s['ready'][2]+=15
        self.assertEqual(e.plan(s)['best']['d'],11)
        self.assertEqual(e.plan(s)['chance'][2],0)
        s['limit']=0
        self.assertEqual(e.plan(s)['best']['d'],0)

    def test_weights_and_capacity(self):
        for stale in (True,False):
            s=dict(e.initial(),stale=[False,stale,True],capacity=10)
            self.assertAlmostEqual(sum(p for _,p in e.worlds(s)),1)
            for row in e.plan(s)['curve']:
                self.assertLessEqual(row['boarded'],10)
            self.assertEqual(e.plan(s)['best']['d'],0)

    def test_rider_privileges(self):
        self.assertEqual(self.post('approve',token='')[0],403)
        self.assertNotIn('token',self.post('read',token='')[1])
        self.assertNotIn('owner',self.post('read',token='')[1])
        with self.assertRaises(ValueError):
            self.post('claim',seat=1)

    def test_version(self):
        self.assertEqual(self.post('approve')[0],200)
        self.assertEqual(self.post('reset')[0],409)

    def test_expiry(self):
        with patch('server.time.time', return_value=10**11):
            self.assertEqual(self.post('read')[0],404)

    def test_concurrent_last_seat(self):
        self.post('edit',capacity=1,limit=20,count1=4,count2=8,ready1=9,ready2=15)
        self.post('approve',rev=2)
        with ThreadPoolExecutor(8) as pool:
            codes=list(pool.map(lambda i:self.post('claim',seat=i,rev=3,token='')[0],range(8)))
        self.assertEqual(sorted(codes),[200]+[409]*7)
        self.assertEqual(len(self.post('read')[1]['state']['seated']),1)
        with self.assertRaises(ValueError):
            self.post('claim',seat=9,rev=4)
        with self.assertRaises(ValueError):
            self.post('edit',rev=4,capacity=4)

    def test_lambda(self):
        ev={'requestContext':{'http':{'method':'POST'}},'rawPath':'/api',
            'headers':{'content-type':'application/json'},'body':'{"action":"new"}'}
        self.assertEqual(srv.handler(ev,None)['statusCode'],200)
        for body in ['null','{}','bad','[]',' '*4100]:
            self.assertEqual(srv.handler(dict(ev,body=body),None)['statusCode'],400)

    def test_sam_header_case(self):
        event = {'requestContext':{'http':{'method':'POST'}}, 'rawPath':'/api',
                 'headers':{'Content-Type':'application/json; charset=utf-8'},
                 'body':json.dumps({'action':'new'})}
        self.assertEqual(srv.handler(event,None)['statusCode'],200)

    def test_dynamo_contract(self):
        class Fake:
            class exceptions:
                class ConditionalCheckFailedException(Exception): pass
            def get_item(self, **kw):
                return getattr(self,'row',{})
            def put_item(self, **kw):
                if hasattr(self,'row') and kw['ExpressionAttributeValues'][':v']!=self.row['Item']['rev']:
                    raise self.exceptions.ConditionalCheckFailedException()
                self.row={'Item':kw['Item']}
        with patch.object(srv,'TABLE','test'),patch.object(srv,'store',Fake(),create=True):
            item=srv.api({'action':'new'})[1]
            prev=srv.read(item['room'])
            self.assertEqual(srv.api(dict(item,action='approve'))[0],200)
            self.assertFalse(srv.save(item['room'],prev,1))
