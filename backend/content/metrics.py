"""Anonymous interaction counters; never accepts form text or contact details."""
import json
import uuid
import hashlib
from urllib.parse import urlsplit
from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from .models import InteractionEvent

@csrf_exempt
@require_http_methods(['POST','OPTIONS'])
def collect(request):
    origin=request.headers.get('Origin','')
    if origin not in settings.PUBLIC_FRONTEND_ORIGINS:
        return JsonResponse({'error':'Origen no permitido'},status=403)
    def response(status=204):
        r=HttpResponse(status=status)
        r['Access-Control-Allow-Origin']=origin
        r['Vary']='Origin'
        r['Access-Control-Allow-Methods']='POST, OPTIONS'
        r['Access-Control-Allow-Headers']='Content-Type'
        r['Cache-Control']='no-store'
        return r
    if request.method=='OPTIONS':return response()
    if len(request.body)>2048:return response(413)
    key='metrics:'+hashlib.sha256((settings.SECRET_KEY+request.META.get('REMOTE_ADDR','')).encode()).hexdigest()
    if cache.add(key,1,60):count=1
    else:
        try:count=cache.incr(key)
        except ValueError:count=1
    if count>120:return response(429)
    try:
        data=json.loads(request.body)
        if not isinstance(data,dict):raise ValueError()
        if set(data)-{'event_id','session','kind','path','area','source','campaign'}:raise ValueError()
        kind=data['kind'];session=uuid.UUID(data['session']);event_id=uuid.UUID(data['event_id'])
        if kind not in dict(InteractionEvent._meta.get_field('kind').choices):raise ValueError()
        path=data.get('path','/')
        if not isinstance(path,str) or not path.startswith('/') or path.startswith('//') or len(path)>250 or urlsplit(path).query or urlsplit(path).fragment:raise ValueError()
        area=data.get('area','');source=data.get('source','');campaign=data.get('campaign','')
        if area not in ('','ventas','servicio','repuestos') or source not in ('','link','banner','formulario','asistente'):raise ValueError()
        if not isinstance(campaign,str) or len(campaign)>80:raise ValueError()
    except (ValueError,TypeError,KeyError,AttributeError):return response(400)
    InteractionEvent.objects.get_or_create(event_id=event_id,defaults=dict(session=session,kind=kind,path=path,area=area,source=source,campaign=campaign))
    return response()
