from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('productos/', views.products_view, name='products'),
    path('profesional/<int:pk>/', views.pro_detail, name='pro_detail'),
    path('ingresar/', views.login_view, name='login'),
    path('salir/', views.logout_view, name='logout'),
    path('registro/', views.register_view, name='register'),
    path('carrito/', views.cart_view, name='cart'),
    path('carrito/agregar/', views.cart_add, name='cart_add'),
    path('carrito/agregar-producto/', views.cart_add_product, name='cart_add_product'),
    path('carrito/quitar/<int:index>/', views.cart_remove, name='cart_remove'),
    path('pagar/', views.checkout_view, name='checkout'),
    path('confirmacion/<str:tx_group>/', views.confirmation_view, name='confirmation'),
    path('mis-reservas/', views.my_bookings_view, name='my_bookings'),
    path('calificar/<str:codigo_tx>/', views.rate_booking_view, name='rate_booking'),
    path('panel-profesional/', views.vendor_dashboard_view, name='vendor_dashboard'),
    path('panel-admin/', views.admin_dashboard_view, name='admin_dashboard'),
    path('arquitectura-psp/', views.flow_architecture_view, name='flow_architecture'),
]
