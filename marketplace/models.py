from decimal import Decimal
from django.db import models
from django.contrib.auth.models import User
from django.db.models import Avg
from django.utils import timezone


class PlatformConfig(models.Model):
    """Configuración global editable desde el Panel de Administración (RF-47)."""
    service_fee_pct = models.DecimalField('Service Fee cliente (%)', max_digits=5, decimal_places=2, default=Decimal('5.00'))
    take_rate_pct = models.DecimalField('Take Rate profesional (%)', max_digits=5, decimal_places=2, default=Decimal('10.00'))
    claim_window_days = models.PositiveSmallIntegerField('Plazo de reclamo (días)', default=3)
    min_rating = models.DecimalField('Nota mínima de alerta', max_digits=3, decimal_places=2, default=Decimal('3.50'))
    psp_name = models.CharField('Proveedor de pagos (PSP)', max_length=120, default='Mercado Pago Marketplace (Split Payment)')
    direccion_tienda = models.CharField('Dirección tienda física', max_length=200, default='Curicó, Región del Maule, Chile')
    horario_tienda = models.CharField('Horario de atención', max_length=160, default='Lun a Vie 09:30 – 19:00 · Sáb 10:00 – 14:00')
    google_maps_url = models.URLField('Enlace Google Maps', default='https://maps.app.goo.gl/hBwcZzdMkMpRkj2c6')
    google_maps_embed_query = models.CharField('Búsqueda para mapa embebido', max_length=200, default='Somos Multiespacio Curico, Maule, Chile')

    class Meta:
        verbose_name = 'Configuración de la Plataforma'
        verbose_name_plural = 'Configuración de la Plataforma'

    def __str__(self):
        return f"Somos Config (Fee {self.service_fee_pct}% / Take {self.take_rate_pct}%)"

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def calcular_desglose(self, subtotal: int) -> dict:
        subtotal_int = int(subtotal or 0)
        service_fee = int(round(subtotal_int * float(self.service_fee_pct) / 100.0))
        take_rate = int(round(subtotal_int * float(self.take_rate_pct) / 100.0))
        return {
            'subtotal': subtotal_int,
            'service_fee_pct': float(self.service_fee_pct),
            'take_rate_pct': float(self.take_rate_pct),
            'service_fee': service_fee,
            'take_rate': take_rate,
            'total_cliente': subtotal_int + service_fee,
            'neto_profesional': subtotal_int - take_rate,
            'ingreso_somos': service_fee + take_rate,
        }


class UserProfile(models.Model):
    """Perfil de rol (RBAC) y datos tributarios del usuario (RF-01 a RF-09)."""
    ROLE_CHOICES = [
        ('cliente', 'Cliente (Buyer)'),
        ('profesional', 'Profesional (Vendor)'),
        ('admin', 'Administrador Somos'),
    ]
    TIPO_CLIENTE_CHOICES = [
        ('empresa', 'Empresa privada (Factura)'),
        ('institucion', 'Institución / Junta de Vecinos / Org. Comunitaria (Rendición fondos)'),
        ('persona', 'Persona natural (Boleta)'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField('Rol', max_length=20, choices=ROLE_CHOICES, default='cliente')
    tipo_cliente = models.CharField('Tipo de cliente', max_length=20, choices=TIPO_CLIENTE_CHOICES, default='persona', blank=True)
    rut = models.CharField('RUT / RUN', max_length=20, blank=True)
    nombre_entidad = models.CharField('Nombre o Razón Social', max_length=150, blank=True)
    proyecto_fondo = models.CharField('Proyecto / Fondo público a rendir', max_length=200, blank=True)
    acepta_intermediacion = models.BooleanField('Acepta T&C Intermediario Puro', default=False)
    fecha_aceptacion_tc = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'Perfil de Usuario'
        verbose_name_plural = 'Perfiles de Usuario'

    def __str__(self):
        return f"{self.display_name} ({self.get_role_display()})"

    @property
    def display_name(self):
        return self.nombre_entidad or self.user.get_full_name() or self.user.username

    @property
    def documento_tributario_label(self):
        if self.tipo_cliente == 'empresa':
            return 'Factura'
        if self.tipo_cliente == 'institucion':
            return 'Factura / Certificado Rendición Fondos Públicos'
        return 'Boleta'


class ProfessionalProfile(models.Model):
    """Perfil comercial, credenciales y reputación del prestador (RF-10 a RF-15, RF-41 a RF-43)."""
    ESTADO_VALIDACION = [
        ('pendiente', 'Pendiente de revisión'),
        ('aprobado', 'Aprobado y verificado'),
        ('rechazado', 'Rechazado'),
    ]
    ESPECIALIDADES = [
        ('Belleza inclusiva', 'Belleza inclusiva'),
        ('Atención domiciliaria', 'Atención domiciliaria'),
        ('Masoterapia', 'Masoterapia'),
        ('Fonoaudiología', 'Fonoaudiología'),
        ('Psicología online', 'Psicología online'),
        ('Pausa activa', 'Pausa activa'),
        ('Kinesiología', 'Kinesiología'),
    ]
    REGIONES = [
        ('Maule', 'Maule'),
        ('Biobío', 'Biobío'),
        ('Metropolitana', 'Metropolitana'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='professional_profile')
    especialidad = models.CharField(max_length=80, choices=ESPECIALIDADES)
    region = models.CharField(max_length=60, choices=REGIONES, default='Maule')
    bio = models.TextField('Descripción profesional', blank=True)
    credenciales = models.TextField('Credenciales (separadas por coma)', help_text='Ej: Título Kinesiología, Registro SIS, Inicio SII')
    color_avatar = models.CharField(max_length=16, default='#6C2C58')
    imagen = models.CharField('Imagen de portada (ruta estática o URL)', max_length=250, blank=True, default='')
    iniciales = models.CharField(max_length=4, blank=True)
    estado_validacion = models.CharField(max_length=20, choices=ESTADO_VALIDACION, default='pendiente')
    suspendido = models.BooleanField(default=False)
    rating_promedio = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal('5.00'))
    total_resenas = models.PositiveIntegerField(default=0)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Profesional (Vendor)'
        verbose_name_plural = 'Profesionales (Vendors)'
        ordering = ['-rating_promedio', 'user__first_name']

    def __str__(self):
        return f"{self.nombre_completo} · {self.especialidad}"

    @property
    def nombre_completo(self):
        return self.user.get_full_name() or self.user.username

    @property
    def credenciales_lista(self):
        return [c.strip() for c in (self.credenciales or '').split(',') if c.strip()]

    @property
    def precio_minimo(self):
        servicios = self.services.filter(activo=True)
        if not servicios.exists():
            return 0
        return min(s.precio for s in servicios)

    @property
    def modalidades_texto(self):
        mods = set()
        for s in self.services.filter(activo=True):
            for part in s.modalidad.split(','):
                if part.strip():
                    mods.add(part.strip())
        return ', '.join(sorted(mods)) if mods else 'Presencial'

    def recalcular_rating(self):
        qs = self.reviews.all()
        count = qs.count()
        if count == 0:
            self.rating_promedio = Decimal('5.00')
            self.total_resenas = 0
        else:
            avg = qs.aggregate(a=Avg('estrellas'))['a'] or 5.0
            self.rating_promedio = Decimal(str(round(avg, 2)))
            self.total_resenas = count
        self.save(update_fields=['rating_promedio', 'total_resenas'])

    def save(self, *args, **kwargs):
        if not self.iniciales:
            partes = self.nombre_completo.split()
            self.iniciales = ''.join(p[0].upper() for p in partes[:2]) or 'SM'
        super().save(*args, **kwargs)


class Service(models.Model):
    MODALIDAD_CHOICES = [
        ('Presencial', 'Presencial'),
        ('En línea', 'En línea'),
        ('Domicilio', 'Domicilio'),
        ('Presencial, En línea', 'Presencial y En línea'),
        ('Presencial, Domicilio', 'Presencial y Domicilio'),
    ]

    profesional = models.ForeignKey(ProfessionalProfile, on_delete=models.CASCADE, related_name='services')
    nombre = models.CharField('Nombre del servicio', max_length=160)
    descripcion = models.TextField('Descripción', blank=True)
    precio = models.PositiveIntegerField('Precio tarifa (CLP)')
    duracion_min = models.PositiveSmallIntegerField('Duración (minutos)', default=60)
    modalidad = models.CharField(max_length=40, choices=MODALIDAD_CHOICES, default='Presencial')
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Servicio del Catálogo'
        verbose_name_plural = 'Servicios del Catálogo'
        ordering = ['precio']

    def __str__(self):
        return f"{self.nombre} (${self.precio:,})"


class TimeSlot(models.Model):
    profesional = models.ForeignKey(ProfessionalProfile, on_delete=models.CASCADE, related_name='slots')
    dia_etiqueta = models.CharField('Día', max_length=30)
    hora_etiqueta = models.CharField('Hora', max_length=20)
    ocupado = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Bloque Horario'
        verbose_name_plural = 'Bloques Horarios'
        unique_together = ('profesional', 'dia_etiqueta', 'hora_etiqueta')
        ordering = ['id']

    def __str__(self):
        estado = 'Ocupado' if self.ocupado else 'Disponible'
        return f"{self.profesional.nombre_completo} · {self.dia_etiqueta} {self.hora_etiqueta} ({estado})"


class Booking(models.Model):
    """Reserva con máquina de 8 estados, Split Payment y Escrow (RF-27 a RF-37)."""
    ESTADO_CHOICES = [
        ('pendiente_pago', 'Pendiente de pago'),
        ('cancelada', 'Cancelada'),
        ('pagada', 'Pagada (Dinero retenido en Escrow)'),
        ('finalizada', 'Finalizada (Plazo de reclamo activo)'),
        ('en_reclamo', 'En reclamo (Revisión Admin)'),
        ('reembolsada', 'Reembolsada 100% al cliente'),
        ('liquidada', 'Liquidada (Fondos al profesional)'),
        ('calificada', 'Calificada'),
    ]

    codigo_tx = models.CharField('ID Transacción', max_length=30, unique=True)
    tx_group = models.CharField('Lote de pago', max_length=30, db_index=True)
    cliente = models.ForeignKey(User, on_delete=models.PROTECT, related_name='bookings')
    profesional = models.ForeignKey(ProfessionalProfile, on_delete=models.PROTECT, related_name='bookings')
    servicio = models.ForeignKey(Service, on_delete=models.PROTECT, related_name='bookings')
    slot = models.ForeignKey(TimeSlot, on_delete=models.SET_NULL, null=True, blank=True)

    dia_etiqueta = models.CharField(max_length=30)
    hora_etiqueta = models.CharField(max_length=20)

    precio_servicio = models.PositiveIntegerField()
    service_fee = models.PositiveIntegerField()
    take_rate = models.PositiveIntegerField()
    total_pagado = models.PositiveIntegerField()
    neto_profesional = models.PositiveIntegerField()
    ingreso_somos = models.PositiveIntegerField()

    tipo_cliente = models.CharField(max_length=20)
    rut_cliente = models.CharField(max_length=20)
    nombre_cliente = models.CharField(max_length=150)
    proyecto_fondo = models.CharField(max_length=200, blank=True)
    documento_tributario = models.CharField(max_length=80)

    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='pagada')
    motivo_reclamo = models.TextField(blank=True)
    fecha_reclamo = models.DateTimeField(null=True, blank=True)

    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Reserva / Transacción'
        verbose_name_plural = 'Reservas / Transacciones'
        ordering = ['-creado_en']

    def __str__(self):
        return f"{self.codigo_tx} · {self.servicio.nombre} ({self.get_estado_display()})"

    def registrar_auditoria(self, actor: str, accion: str):
        AuditLog.objects.create(booking=self, actor=actor, accion=accion)


class AuditLog(models.Model):
    """Trazabilidad obligatoria de cambios de estado, pagos y reembolsos (RF-37, RNF-11)."""
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='audit_logs')
    actor = models.CharField(max_length=120)
    accion = models.TextField()
    creado_en = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = 'Registro de Auditoría'
        verbose_name_plural = 'Registros de Auditoría'
        ordering = ['creado_en']

    def __str__(self):
        return f"[{self.creado_en:%d/%m %H:%M}] {self.actor}: {self.accion[:50]}"


class Review(models.Model):
    """Calificación verificada amarrada 1-a-1 a una transacción liquidada (RF-38, RF-39, RN-06)."""
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='review', null=True, blank=True)
    profesional = models.ForeignKey(ProfessionalProfile, on_delete=models.CASCADE, related_name='reviews')
    autor_nombre = models.CharField(max_length=150)
    estrellas = models.PositiveSmallIntegerField()
    comentario = models.TextField()
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Calificación Verificada'
        verbose_name_plural = 'Calificaciones Verificadas'
        ordering = ['-creado_en']

    def __str__(self):
        return f"{self.profesional.nombre_completo} · {self.estrellas}★"


class Product(models.Model):
    """Productos de venta de bienestar, regulación sensorial y emprendedoras Somos."""
    CATEGORIAS = [
        ('Regulación sensorial', 'Regulación sensorial'),
        ('Bienestar corporativo', 'Bienestar corporativo'),
        ('Aromaterapia y calma', 'Aromaterapia y calma'),
        ('Cuidado inclusivo', 'Cuidado inclusivo'),
        ('Autonomía diaria', 'Autonomía diaria'),
    ]

    profesional = models.ForeignKey(
        ProfessionalProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='products',
        help_text='Opcional: emprendedora o especialista que ofrece el producto',
    )
    nombre = models.CharField('Nombre del producto', max_length=160)
    categoria = models.CharField('Categoría', max_length=60, choices=CATEGORIAS, default='Bienestar corporativo')
    descripcion = models.TextField('Descripción')
    precio = models.PositiveIntegerField('Precio (CLP)')
    stock = models.PositiveIntegerField('Stock disponible', default=10)
    icono = models.CharField('Ícono Bootstrap', max_length=50, default='bi-box2-heart')
    imagen = models.CharField('Imagen del producto (ruta estática o URL)', max_length=250, blank=True, default='')
    color_acento = models.CharField('Color de acento', max_length=16, default='#6C2C58')
    retiro_tienda = models.BooleanField('Retiro en tienda Curicó', default=True)
    envio_chile = models.BooleanField('Despacho a todo Chile', default=True)
    destacado = models.BooleanField('Mostrar en portada', default=True)
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Producto en Venta'
        verbose_name_plural = 'Productos en Venta'
        ordering = ['-destacado', 'precio']

    def __str__(self):
        return f"{self.nombre} (${self.precio:,})"

    @property
    def vendedor_nombre(self):
        return self.profesional.nombre_completo if self.profesional else 'Somos Multiespacio Curicó'


class ProductOrder(models.Model):
    """Orden de compra de productos integrada al mismo flujo Split Payment y tributario."""
    ENTREGA_CHOICES = [
        ('retiro', 'Retiro en tienda Somos Curicó'),
        ('despacho', 'Despacho a domicilio / oficina'),
    ]
    ESTADO_CHOICES = [
        ('pagada', 'Pagada (Preparando pedido)'),
        ('lista_retiro', 'Lista para retiro / Despachada'),
        ('entregada', 'Entregada'),
    ]

    codigo_tx = models.CharField('ID Orden', max_length=30, unique=True)
    tx_group = models.CharField('Lote de pago', max_length=30, db_index=True)
    cliente = models.ForeignKey(User, on_delete=models.PROTECT, related_name='product_orders')
    producto = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='orders')
    cantidad = models.PositiveSmallIntegerField(default=1)

    precio_unitario = models.PositiveIntegerField()
    subtotal = models.PositiveIntegerField()
    service_fee = models.PositiveIntegerField()
    total_pagado = models.PositiveIntegerField()

    tipo_cliente = models.CharField(max_length=20)
    rut_cliente = models.CharField(max_length=20)
    nombre_cliente = models.CharField(max_length=150)
    documento_tributario = models.CharField(max_length=80)
    modo_entrega = models.CharField(max_length=20, choices=ENTREGA_CHOICES, default='retiro')
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='pagada')
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Orden de Producto'
        verbose_name_plural = 'Órdenes de Productos'
        ordering = ['-creado_en']

    def __str__(self):
        return f"{self.codigo_tx} · {self.producto.nombre} x{self.cantidad}"

