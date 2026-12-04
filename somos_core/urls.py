from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

admin.site.site_header = 'Somos Multiespacio Curicó · Administración Django'
admin.site.site_title = 'Somos Admin'
admin.site.index_title = 'Gestión de Base de Datos'

urlpatterns = [
    path('django-admin/', admin.site.urls),
    path('', include('marketplace.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
