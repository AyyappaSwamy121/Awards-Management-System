"""
URL configuration for awards_ceremony_django project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView
from django.contrib.sitemaps.views import sitemap
from django.http import HttpResponse
from django.views.decorators.http import require_GET
from sitemaps import sitemaps

# Simple robots.txt view
@require_GET
def robots_txt(request):
    lines = [
        "User-Agent: *",
        "Disallow: /admin/",
        "Disallow: /api/",
        "Disallow: /media/nominations/",
        "Disallow: /media/uploads/",
        "Allow: /media/gallery/",
        "Allow: /media/certificates/",
        f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('ceremonies.urls')),
    path('nominations/', include('nominations.urls')),
    path('certificates/', include('certificates.urls')),
    path('payments/', include('payments.urls')),
    path('api/', include('api.urls')),
    path('auth/', include('authentication.urls')),
    path('robots.txt', robots_txt),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='django.contrib.sitemaps.views.sitemap'),
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Custom error handlers
handler404 = 'ceremonies.views.custom_404'
handler500 = 'ceremonies.views.custom_500'

