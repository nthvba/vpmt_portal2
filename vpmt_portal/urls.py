"""
URL configuration for vpmt_portal project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('core.urls')),
    path('hr/', include('apps.hr.urls')),
    path('wp/', include('apps.wp.urls')),
    path('api/', include('apps.api.urls')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Customize admin site
admin.site.site_header = f"{settings.SITE_NAME} Administration"
admin.site.site_title = settings.SITE_NAME
admin.site.index_title = "Welcome to Portal Administration"
