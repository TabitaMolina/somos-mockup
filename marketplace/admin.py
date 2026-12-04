from django.contrib import admin
from .models import (
    AuditLog,
    Booking,
    PlatformConfig,
    Product,
    ProductOrder,
    ProfessionalProfile,
    Review,
    Service,
    TimeSlot,
    UserProfile,
)


@admin.register(PlatformConfig)
class PlatformConfigAdmin(admin.ModelAdmin):
    list_display = ('service_fee_pct', 'take_rate_pct', 'claim_window_days', 'min_rating', 'psp_name')


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('display_name', 'role', 'tipo_cliente', 'rut', 'acepta_intermediacion')
    list_filter = ('role', 'tipo_cliente')
    search_fields = ('nombre_entidad', 'rut', 'user__email')


@admin.register(ProfessionalProfile)
class ProfessionalProfileAdmin(admin.ModelAdmin):
    list_display = ('nombre_completo', 'especialidad', 'region', 'estado_validacion', 'suspendido', 'rating_promedio')
    list_filter = ('estado_validacion', 'suspendido', 'region', 'especialidad')


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'profesional', 'precio', 'duracion_min', 'modalidad', 'activo')
    list_filter = ('modalidad', 'activo')


@admin.register(TimeSlot)
class TimeSlotAdmin(admin.ModelAdmin):
    list_display = ('profesional', 'dia_etiqueta', 'hora_etiqueta', 'ocupado')
    list_filter = ('ocupado',)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('codigo_tx', 'servicio', 'profesional', 'nombre_cliente', 'total_pagado', 'estado', 'creado_en')
    list_filter = ('estado', 'tipo_cliente')
    search_fields = ('codigo_tx', 'nombre_cliente', 'rut_cliente')


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('booking', 'actor', 'accion', 'creado_en')


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('profesional', 'estrellas', 'autor_nombre', 'creado_en')


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'categoria', 'precio', 'stock', 'destacado', 'activo')
    list_filter = ('categoria', 'destacado', 'activo')


@admin.register(ProductOrder)
class ProductOrderAdmin(admin.ModelAdmin):
    list_display = ('codigo_tx', 'producto', 'cantidad', 'nombre_cliente', 'total_pagado', 'modo_entrega', 'estado')
    list_filter = ('estado', 'modo_entrega')
