import json
import unittest
from unittest.mock import Mock
from src.app import handle

class Tests(unittest.TestCase):
    def setUp(self):
        self.s3=Mock(); self.table=Mock()
        self.s3.generate_presigned_post.return_value={'url':'https://example.invalid','fields':{}}
        self.s3.generate_presigned_url.return_value='https://example.invalid'
    def event(self, method='POST', owner='user-a', **kwargs):
        return {'httpMethod':method,'requestContext':{'authorizer':{'claims':{'sub':owner}}},**kwargs}
    def test_unauthorized(self):
        self.assertEqual(handle({},self.s3,self.table,'bucket')['statusCode'],401)
    def test_invalid_name(self):
        self.assertEqual(handle(self.event(body='{"name":"../file"}'),self.s3,self.table,'bucket')['statusCode'],400)
    def test_create(self):
        r=handle(self.event(body='{"name":"report.pdf"}'),self.s3,self.table,'bucket')
        self.assertEqual(r['statusCode'],201)
        self.assertEqual(self.table.put_item.call_args.kwargs['Item']['owner'],'user-a')
        self.assertEqual(self.s3.generate_presigned_post.call_args.kwargs['ExpiresIn'],300)
    def test_read_isolation(self):
        self.table.get_item.return_value={}
        r=handle(self.event('GET',owner='user-b',pathParameters={'id':'00000000-0000-4000-8000-000000000001'}),self.s3,self.table,'bucket')
        self.assertEqual(r['statusCode'],404)
        self.assertEqual(self.table.get_item.call_args.kwargs['Key']['owner'],'user-b')
        self.s3.generate_presigned_url.assert_not_called()
    def test_read(self):
        self.table.get_item.return_value={'Item':{'name':'report.pdf','created_at':'2026-12-02'}}
        r=handle(self.event('GET',pathParameters={'id':'00000000-0000-4000-8000-000000000001'}),self.s3,self.table,'bucket')
        self.assertEqual(r['statusCode'],200)
        self.assertIn('download_url',json.loads(r['body']))
