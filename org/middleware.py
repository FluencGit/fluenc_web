from .models import SuAdmChangeNotify
from hostorg.models import HostAdm


class NotifyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # print("middleware", request.user)

        # adm=HostAdm.objects.get(user = request.user)

        if request.user.is_authenticated:
            notify_count = SuAdmChangeNotify.objects.filter(
                host_adm__user=request.user, status="new"
            ).count()

            request.notify_count = notify_count

        response = self.get_response(request)

        # logging.info(f"Log request: {str(request)}")
        # logging.info(f"Log response: {str(response)}")

        return response
