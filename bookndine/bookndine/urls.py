# bookndine/urls.py
from django.contrib import admin
from django.urls import path, include
from django.conf.urls.static import static
from django.shortcuts import redirect
from django.conf import settings

def home_redirect(request):
    return redirect('login')  

urlpatterns = [
    path('', home_redirect, name='home'),        
    path('accounts/', include('accounts.urls')), 
    path('userpages/',include('userpages.urls')),
    path('adminpages/', include('adminpages.urls')),
    path('ownerpages/',include('ownerpages.urls')),
    path('django-admin/', admin.site.urls), 
    path('', include('ownerpages.urls')),    
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
