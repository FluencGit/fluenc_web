import json
import time
from django.urls import resolve, Resolver404
from django.utils.deprecation import MiddlewareMixin
from django.utils.encoding import force_str
from .models import RequestLog
from rest_framework.authtoken.models import Token

def get_request_data(request):
    """Format full request data as a single string."""
    # Query params
    query_params = {k: request.GET.getlist(k) for k in request.GET.keys()}

    # Headers
    headers = {k: v for k, v in request.headers.items()}

    # Cookies
    cookies = request.COOKIES

    # Client IP
    client_ip = request.META.get("REMOTE_ADDR")

    data = {
        "method": request.method,
        "url": request.build_absolute_uri(),
        "path": request.path,
        "query_params": query_params,
        "headers": headers,
        "cookies": cookies,
        "client_ip": client_ip,
        "body": getattr(request, "_cached_body", ""),
    }

    return "REQUEST DATA:\n" + json.dumps(data, indent=2, default=str)


class RequestResponseLoggingMiddleware(MiddlewareMixin):

    def process_request(self, request):
        request._start_time = time.time()
        request._method = request.method
        request._full_url = request.build_absolute_uri()
        request._user_token = request.headers.get("Authorization", "").split(" ")[-1] if "Authorization" in request.headers else None

        try:
            if request.method in ["POST", "PUT", "PATCH"]:
                request._cached_body = force_str(request.body, errors="replace")
            else:
                request._cached_body = ""
        except Exception as e:
            request._cached_body = f"Failed to read body: {str(e)}"
        

    def process_response(self, request, response):
        duration = time.time() - getattr(request, "_start_time", time.time())
        method = getattr(request, "_method", "")
        full_url = getattr(request, "_full_url", request.path)
        usr_token = getattr(request, "_user_token", None)
        path = request.path
        user = None
        ph = None

        if usr_token:
            try:
                token_obj = Token.objects.get(key=usr_token)
                user_obj= token_obj.user
                user = user_obj.email if hasattr(user_obj, "email") else "Unknown User"
                ph = user_obj.mobile if hasattr(user_obj, "mobile") else ""
            except Token.DoesNotExist:
                token_obj = None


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
        
        if path == "/":
            return response

        # Check if URL is a REAL Django endpoint
        try:
            resolve(path)
        except Resolver404:
            return response   # Skip unknown URLs

        # Now only REAL API endpoints remain 
        # Get request body safely
        # try:
        #     if request.content_type == "application/json":
        #         raw_body = force_str(request.body, errors="replace")
        #     elif request.content_type and request.content_type.startswith("multipart/form-data"):
        #         raw_body = "Multipart form data not logged"
        #     else:
        #         raw_body = force_str(request.body, errors="replace")
        # except Exception as e:
        #     raw_body = f"Failed to read body: {str(e)}"
        
        # Format full request data
        formatted_body = get_request_data(request)

        # Response details
        response_status = response.status_code

        # Determine response body safely
        content_type = response.get("Content-Type", "")

        if content_type.startswith(("application/pdf", "image/", "application/octet-stream")):
            response_body = "[BINARY DATA NOT LOGGED]"
        else:
            response_body = force_str(response.content, errors="replace") if response.content else ""

        # Save log to DB
        RequestLog.objects.create(
            method=method,
            url=full_url,
            user_token=usr_token,
            user=user,
            ph=ph,
            body=formatted_body,
            duration=duration,
            response_status=response_status,
            response_body=response_body,
        )

        return response
