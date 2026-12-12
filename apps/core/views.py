from django.conf import settings
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache

from apps.dashboard.decorators import staff_required
from apps.products.models import Product


@staff_required
@never_cache
def private_upload(request, path):
    file = (settings.MEDIA_ROOT / path).resolve()
    if not file.is_relative_to(settings.MEDIA_ROOT.resolve()) or ".." in path.split("/"):
        raise Http404
    try:
        stream = file.open("rb")
    except (OSError, ValueError) as exc:
        raise Http404 from exc
    if path.startswith("print_requests/models/"):
        return FileResponse(stream, as_attachment=True, content_type="application/octet-stream")
    return FileResponse(stream)


def home(request):
    featured_products = (
        Product.objects.featured().in_stock()
        .exclude(main_image="", images__isnull=True)
        .exclude(main_image__isnull=True, images__isnull=True)
        .select_related("category").prefetch_related("images")[:4]
    )
    context = {"featured_products": featured_products}
    return render(request, "core/home.html", context)


def about(request):
    return render(request, "core/about.html")


def contact(request):
    return render(request, "core/contact.html")


def robots_txt(request):
    lines = [
        "User-agent: *",
        "Disallow: /admin/",
        "Disallow: /manage/",
        "Disallow: /cart/",
        "Disallow: /request/",
        "",
        f"Sitemap: {request.scheme}://{request.get_host()}/sitemap.xml",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")
