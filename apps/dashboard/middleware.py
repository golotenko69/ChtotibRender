from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.urls import reverse
from django.utils.cache import add_never_cache_headers


class StaffAreaMiddleware:
    """Apply the same access policy to both panels, including future routes."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info
        if not path.startswith(("/admin/", "/manage/")):
            return self.get_response(request)

        user = request.user
        if user.is_authenticated and not (user.is_active and user.is_staff):
            raise PermissionDenied
        if not user.is_authenticated and path != reverse("dashboard:login"):
            target = reverse("admin:index") if path == reverse("admin:login") else request.get_full_path()
            return redirect_to_login(target, login_url="dashboard:login")

        response = self.get_response(request)
        add_never_cache_headers(response)
        response["X-Robots-Tag"] = "noindex, nofollow"
        return response
