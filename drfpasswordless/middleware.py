import json
import time
from django.urls import resolve, Resolver404
from django.utils.deprecation import MiddlewareMixin
from django.utils.encoding import force_str
from .models import RequestLog

class RequestResponseLoggingMiddleware(MiddlewareMixin):

    def process_request(self, request):
        request._start_time = time.time()
        request._method = request.method
        
        # FULL URL WITH QUERY PARAMETERS
        request._full_url = request.build_absolute_uri()
        

    def process_response(self, request, response):
        duration = time.time() - getattr(request, "_start_time", time.time())
        method = getattr(request, "_method", "")
        full_url = getattr(request, "_full_url", request.path)

        path = request.path

        # Skip static files, admin, media, favicon
        skip_prefixes = (
            "/static/",
            "/media/",
            "/admin/",
            "/favicon.ico",
        )
        if any(path.startswith(p) for p in skip_prefixes):
            return response
        
        # Skip admin jsi18n or random admin asset URLs
        if "jsi18n" in path:
            return response
        
        first_segment = path.strip("/").split("/")[0]
        if len(first_segment) > 15:  # Django admin auto paths
            return response

        # Skip OPTIONS (CORS preflight)
        if request.method == "OPTIONS":
            return response

        # Check if URL is a REAL Django endpoint
        try:
            resolve(path)
        except Resolver404:
            return response   # Skip unknown URLs

        # Now only REAL API endpoints remain 
        # Get request body safely
        try:
            if request.content_type == "application/json":
                body = force_str(request.body, errors="replace")
            elif request.content_type and request.content_type.startswith("multipart/form-data"):
                body = "Multipart form data not logged"
            else:
                body = force_str(request.body, errors="replace")
        except Exception as e:
            body = f"Failed to read body: {str(e)}"

        # 5️⃣ Response details
        response_status = response.status_code
        response_body = force_str(response.content, errors="replace") if response.content else ""

        # 6️⃣ Save log to DB
        RequestLog.objects.create(
            method=method,
            url=full_url,            # FULL URL stored here
            body=body,
            duration=duration,
            response_status=response_status,
            response_body=response_body,
        )

        return response
