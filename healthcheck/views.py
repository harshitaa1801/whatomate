from django.http import JsonResponse
from django.db import connections
from django.views import View
from rest_framework.permissions import AllowAny
from rest_framework.decorators import permission_classes

@permission_classes([AllowAny])
class healthcheck(View):
    def get(self, request, *args, **kwargs):
        try:
            with connections['default'].cursor() as cursor:
                cursor.execute('SELECT 1')

            response_data = {'status': 'ok', 'message': 'Health check passed'}
            return JsonResponse(response_data)

        except Exception as e:
            response_data = {'status': 'error', 'message': f'Health check failed: {str(e)}'}
            return JsonResponse(response_data, status=500)
