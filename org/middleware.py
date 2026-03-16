from .models import SuAdmChangeNotify
from hostorg.models import HostAdm

from django.utils.timezone import now
from org.models import Student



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
    
class LastActivityMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        if request.user.is_authenticated:
            try:
                student = request.user.student  # since Student has OneToOne with User
                student.last_seen = now()
                student.save(update_fields=["last_seen"])
            except Student.DoesNotExist:
                pass

        return response
