"""Authenticated per-user document upload and metadata retrieval."""
import json
import os
import re
import uuid
from datetime import datetime, timezone


def response(status, payload):
    return {'statusCode': status, 'headers': {'Content-Type': 'application/json', 'Cache-Control': 'no-store'}, 'body': json.dumps(payload)}


def handle(event, s3, table, bucket):
    owner = event.get('requestContext', {}).get('authorizer', {}).get('claims', {}).get('sub')
    if not isinstance(owner, str) or not re.fullmatch(r'[a-zA-Z0-9-]{1,128}', owner):
        return response(401, {'error': 'Unauthorized'})
    method = event.get('httpMethod')
    if method == 'POST':
        try:
            body = json.loads(event.get('body') or '{}')
            name = body['name']
            if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._ -]{0,119}', name):
                raise ValueError('invalid name')
        except (ValueError, KeyError, TypeError):
            return response(400, {'error': 'Supply a valid document name'})
        doc_id = str(uuid.uuid4())
        key = f'{owner}/{doc_id}'
        item = {'owner': owner, 'id': doc_id, 'name': name, 'created_at': datetime.now(timezone.utc).isoformat()}
        upload = s3.generate_presigned_post(Bucket=bucket, Key=key, Conditions=[['content-length-range', 1, 5*1024*1024]], ExpiresIn=300)
        table.put_item(Item=item, ConditionExpression='attribute_not_exists(id)')
        return response(201, {'id': doc_id, 'upload': upload})
    if method == 'GET':
        doc_id = (event.get('pathParameters') or {}).get('id', '')
        try:
            if str(uuid.UUID(doc_id)) != doc_id: raise ValueError()
        except (ValueError, TypeError, AttributeError):
            return response(400, {'error': 'Invalid document ID'})
        item = table.get_item(Key={'owner': owner, 'id': doc_id}, ConsistentRead=True).get('Item')
        if not item:
            return response(404, {'error': 'Not found'})
        url = s3.generate_presigned_url('get_object', Params={'Bucket': bucket, 'Key': f'{owner}/{doc_id}', 'ResponseContentDisposition': 'attachment'}, ExpiresIn=300)
        return response(200, {'id': doc_id, 'name': item['name'], 'created_at': item['created_at'], 'download_url': url})
    return response(405, {'error': 'Method not allowed'})


def handler(event, context):
    import boto3
    from botocore.config import Config
    from botocore.exceptions import BotoCoreError, ClientError
    try:
        return handle(event, boto3.client('s3', config=Config(signature_version='s3v4')), boto3.resource('dynamodb').Table(os.environ['TABLE']), os.environ['BUCKET'])
    except (BotoCoreError, ClientError):
        print('AWS dependency failure')
        return response(502, {'error': 'Service unavailable'})
