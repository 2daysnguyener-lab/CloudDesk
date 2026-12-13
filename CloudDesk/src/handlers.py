import os, json, uuid, hmac, logging, re
from datetime import datetime, timezone
from functools import wraps
import boto3
from botocore.exceptions import ClientError
from jsonschema import validate, ValidationError

log = logging.getLogger(__name__)
def table(): return boto3.resource('dynamodb').Table(os.environ['TABLE_NAME'])
def response(code, data):
    return {'statusCode': code, 'headers': {'Content-Type':'application/json','Access-Control-Allow-Origin':os.environ['ALLOWED_ORIGIN']}, 'body':json.dumps(data)}
def protected(fn):
    @wraps(fn)
    def handler(event, context):
        try:
            headers = {k.lower():v for k,v in (event.get('headers') or {}).items()}
            token = boto3.client('ssm').get_parameter(Name=os.environ['TOKEN_PARAMETER'],WithDecryption=True)['Parameter']['Value']
            if not hmac.compare_digest(str(headers.get('x-api-token','')).encode(),token.encode()): return response(401,{'error':'Unauthorized'})
            return fn(event, context)
        except (ValueError, ValidationError, TypeError): return response(400,{'error':'Invalid request data'})
        except ClientError as exc:
            if exc.response['Error']['Code']=='ConditionalCheckFailedException': return response(404,{'error':'Ticket not found'})
            log.error('AWS operation failed: %s',exc.response['Error']['Code'])
            return response(500,{'error':'Service operation failed'})
    return handler

def body(e):
    data=json.loads(e.get('body') or '{}')
    if not isinstance(data,dict): raise ValueError()
    return data
def key(e): return {'ticketId':e['pathParameters']['id']}
def now(): return datetime.now(timezone.utc).isoformat()
FIELDS={'title':{'type':'string','minLength':1,'maxLength':120},'description':{'type':'string','minLength':1,'maxLength':2000},'priority':{'enum':['Low','Medium','High']},'status':{'enum':['Open','In progress','Resolved']}}
def check(data, required):
    validate(data,{'type':'object','properties':FIELDS,'required':required,'additionalProperties':False,'minProperties':1})
def notify(item):
    try:
        boto3.client('sns').publish(TopicArn=os.environ['TOPIC_ARN'],Subject='CloudDesk ticket update',Message=f"Ticket {item['ticketId']} is {item['status']}.")
        return True
    except ClientError:
        log.warning('Notification failed'); return False
@protected
def create(e,c):
    data=body(e); check(data,['title','description','priority'])
    item={**data,'ticketId':str(uuid.uuid4()),'status':'Open','createdAt':now(),'updatedAt':now()}
    table().put_item(Item=item,ConditionExpression='attribute_not_exists(ticketId)')
    return response(201,{**item,'notificationSent':notify(item)})
@protected
def list(e,c):
    items=[]; args={}
    while True:
        page=table().scan(**args); items.extend(page['Items'])
        if not page.get('LastEvaluatedKey'): break
        args={'ExclusiveStartKey':page['LastEvaluatedKey']}
    return response(200,sorted(items,key=lambda x:x['createdAt'],reverse=True))
@protected
def get(e,c):
    item=table().get_item(Key=key(e)).get('Item')
    return response(200,item) if item else response(404,{'error':'Ticket not found'})
@protected
def update(e,c):
    data=body(e); check(data,[]); data['updatedAt']=now()
    names={f'#k{i}':k for i,k in enumerate(data)}; values={f':v{i}':v for i,v in enumerate(data.values())}
    item=table().update_item(Key=key(e),UpdateExpression='SET '+', '.join(f'#k{i} = :v{i}' for i in range(len(data))),ExpressionAttributeNames=names,ExpressionAttributeValues=values,ConditionExpression='attribute_exists(ticketId)',ReturnValues='ALL_NEW')['Attributes']
    return response(200,{**item,'notificationSent':notify(item)})
@protected
def delete(e,c):
    table().delete_item(Key=key(e),ConditionExpression='attribute_exists(ticketId)')
    return response(200,{'deleted':True})
@protected
def attachment(e,c):
    if not table().get_item(Key=key(e)).get('Item'): return response(404,{'error':'Ticket not found'})
    data=body(e); name=data.get('filename',''); mime=data.get('contentType','')
    if not re.fullmatch(r'[A-Za-z0-9_.-]{1,100}',name) or mime not in ('image/png','image/jpeg','application/pdf','text/plain'): raise ValueError()
    object_key=f"tickets/{key(e)['ticketId']}/{uuid.uuid4()}-{name}"
    from botocore.config import Config
    url=boto3.client('s3',config=Config(signature_version='s3v4')).generate_presigned_url('put_object',Params={'Bucket':os.environ['BUCKET_NAME'],'Key':object_key,'ContentType':mime},ExpiresIn=300)
    return response(200,{'uploadUrl':url,'key':object_key})
