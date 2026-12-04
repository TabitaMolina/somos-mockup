from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .decorators import role_required
from .forms import (
    ClientRegisterForm,
    PlatformConfigForm,
    ProductForm,
    ProfessionalRegisterForm,
    ServiceForm,
)
from .models import (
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
from .validators import formatear_rut, validar_rut_chileno


def _redirect_by_role(user):
    profile = getattr(user, 'profile', None)
    role = profile.role if profile else ('admin' if user.is_superuser else 'cliente')
    if role == 'admin':
        return redirect('admin_dashboard')
    if role == 'profesional':
        return redirect('vendor_dashboard')
    return redirect('home')


def home(request):
    q = request.GET.get('q', '').strip()
    region = request.GET.get('region', 'Todas')
    especialidades = request.GET.getlist('especialidad')
    modalidades = request.GET.getlist('modalidad')
    precio_max_raw = request.GET.get('precio_max', '90000')
    ordenar = request.GET.get('ordenar', 'rating')

    try:
        precio_max = int(precio_max_raw)
    except ValueError:
        precio_max = 90000

    pros_qs = (
        ProfessionalProfile.objects.filter(estado_validacion='aprobado', suspendido=False)
        .select_related('user')
        .prefetch_related('services')
    )

    if region and region != 'Todas':
        pros_qs = pros_qs.filter(region=region)
    if especialidades:
        pros_qs = pros_qs.filter(especialidad__in=especialidades)
    if q:
        pros_qs = pros_qs.filter(
            Q(user__first_name__icontains=q)
            | Q(user__last_name__icontains=q)
            | Q(especialidad__icontains=q)
            | Q(bio__icontains=q)
            | Q(services__nombre__icontains=q)
        ).distinct()

    pros_list = []
    for p in pros_qs:
        p_min = p.precio_minimo
        if p_min == 0 or p_min > precio_max:
            continue
        if modalidades:
            mods_text = p.modalidades_texto
            if not any(m in mods_text for m in modalidades):
                continue
        pros_list.append(p)

    if ordenar == 'precio_asc':
        pros_list.sort(key=lambda x: x.precio_minimo)
    elif ordenar == 'precio_desc':
        pros_list.sort(key=lambda x: x.precio_minimo, reverse=True)
    else:
        pros_list.sort(key=lambda x: (-float(x.rating_promedio), -x.total_resenas))

    productos_destacados = Product.objects.filter(activo=True, stock__gt=0).select_related('profesional__user')[:4]

    context = {
        'pros': pros_list,
        'productos_destacados': productos_destacados,
        'q': q,
        'region': region,
        'especialidades_sel': especialidades,
        'modalidades_sel': modalidades,
        'precio_max': precio_max,
        'ordenar': ordenar,
        'regiones': [r[0] for r in ProfessionalProfile.REGIONES],
        'especialidades_opts': [e[0] for e in ProfessionalProfile.ESPECIALIDADES],
        'modalidades_opts': ['Presencial', 'En línea', 'Domicilio'],
    }
    return render(request, 'marketplace/home.html', context)


def products_view(request):
    q = request.GET.get('q', '').strip()
    categoria = request.GET.get('categoria', 'Todas')
    ordenar = request.GET.get('ordenar', 'destacado')

    qs = Product.objects.filter(activo=True).select_related('profesional__user')
    if categoria and categoria != 'Todas':
        qs = qs.filter(categoria=categoria)
    if q:
        qs = qs.filter(Q(nombre__icontains=q) | Q(descripcion__icontains=q) | Q(categoria__icontains=q))

    if ordenar == 'precio_asc':
        qs = qs.order_by('precio')
    elif ordenar == 'precio_desc':
        qs = qs.order_by('-precio')
    else:
        qs = qs.order_by('-destacado', 'precio')

    return render(
        request,
        'marketplace/products.html',
        {
            'productos': qs,
            'q': q,
            'categoria': categoria,
            'ordenar': ordenar,
            'categorias': [c[0] for c in Product.CATEGORIAS],
        },
    )


def pro_detail(request, pk):
    pro = get_object_or_404(
        ProfessionalProfile.objects.select_related('user').prefetch_related('services', 'slots', 'reviews'),
        pk=pk,
        estado_validacion='aprobado',
        suspendido=False,
    )
    servicios = pro.services.filter(activo=True)
    slots = pro.slots.all()
    dias_unicos = []
    for s in slots:
        if s.dia_etiqueta not in dias_unicos:
            dias_unicos.append(s.dia_etiqueta)
    return render(
        request,
        'marketplace/pro_detail.html',
        {
            'pro': pro,
            'servicios': servicios,
            'slots': slots,
            'dias_unicos': dias_unicos,
            'resenas': pro.reviews.all()[:15],
        },
    )


def login_view(request):
    if request.user.is_authenticated:
        return _redirect_by_role(request.user)

    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')
        user = authenticate(request, username=email, password=password)
        if user is None:
            matched = User.objects.filter(email__iexact=email).first()
            if matched:
                user = authenticate(request, username=matched.username, password=password)
        if user is not None:
            login(request, user)
            next_url = request.POST.get('next') or request.GET.get('next')
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
            return _redirect_by_role(user)
        messages.error(request, 'Correo o contraseña incorrectos.')

    return render(request, 'marketplace/login.html', {'next': request.GET.get('next', '')})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, 'Has cerrado sesión correctamente.')
    return redirect('home')


def register_view(request):
    if request.user.is_authenticated:
        return _redirect_by_role(request.user)

    tab = request.GET.get('tipo', 'cliente')
    cli_form = ClientRegisterForm()
    pro_form = ProfessionalRegisterForm()

    if request.method == 'POST':
        form_type = request.POST.get('form_type', 'cliente')
        tab = form_type
        if form_type == 'cliente':
            cli_form = ClientRegisterForm(request.POST)
            if cli_form.is_valid():
                cd = cli_form.cleaned_data
                with transaction.atomic():
                    user = User.objects.create_user(
                        username=cd['email'],
                        email=cd['email'],
                        password=cd['password'],
                        first_name=cd['nombre_entidad'][:30],
                    )
                    UserProfile.objects.create(
                        user=user,
                        role='cliente',
                        tipo_cliente=cd['tipo_cliente'],
                        rut=cd['rut'],
                        nombre_entidad=cd['nombre_entidad'],
                        proyecto_fondo=cd.get('proyecto_fondo', ''),
                        acepta_intermediacion=True,
                        fecha_aceptacion_tc=timezone.now(),
                    )
                login(request, user)
                messages.success(request, 'Cuenta de Cliente registrada exitosamente.')
                return redirect('home')
        else:
            pro_form = ProfessionalRegisterForm(request.POST)
            if pro_form.is_valid():
                cd = pro_form.cleaned_data
                partes = cd['nombre'].split(' ', 1)
                first = partes[0]
                last = partes[1] if len(partes) > 1 else ''
                with transaction.atomic():
                    user = User.objects.create_user(
                        username=cd['email'],
                        email=cd['email'],
                        password=cd['password'],
                        first_name=first,
                        last_name=last,
                    )
                    UserProfile.objects.create(
                        user=user,
                        role='profesional',
                        rut=cd['rut'],
                        nombre_entidad=cd['nombre'],
                        acepta_intermediacion=True,
                        fecha_aceptacion_tc=timezone.now(),
                    )
                    pro = ProfessionalProfile.objects.create(
                        user=user,
                        especialidad=cd['especialidad'],
                        region=cd['region'],
                        bio=cd.get('bio') or f"Especialista en {cd['especialidad']} en región {cd['region']}.",
                        credenciales=cd['credenciales'],
                        color_avatar='#009494',
                        estado_validacion='pendiente',
                    )
                    Service.objects.create(
                        profesional=pro,
                        nombre=f"Sesión de {cd['especialidad']}",
                        precio=25000,
                        duracion_min=60,
                        modalidad='Presencial, En línea',
                    )
                    for dia in ['Lun 16', 'Mié 18', 'Vie 20']:
                        for hora in ['10:00', '15:00']:
                            TimeSlot.objects.create(profesional=pro, dia_etiqueta=dia, hora_etiqueta=hora)
                login(request, user)
                messages.success(request, 'Postulación registrada. Tu perfil quedó pendiente de validación por Administración.')
                return redirect('vendor_dashboard')

    return render(
        request,
        'marketplace/register.html',
        {'tab': tab, 'cli_form': cli_form, 'pro_form': pro_form},
    )


@require_POST
def cart_add(request):
    service_id = request.POST.get('service_id')
    slot_id = request.POST.get('slot_id')
    if not service_id or not slot_id:
        messages.error(request, 'Selecciona un servicio y un bloque horario disponible.')
        return redirect(request.META.get('HTTP_REFERER', '/'))

    service = get_object_or_404(Service, pk=service_id, activo=True)
    slot = get_object_or_404(TimeSlot, pk=slot_id, profesional=service.profesional)
    if slot.ocupado:
        messages.error(request, 'Ese horario ya fue reservado. Por favor elige otro.')
        return redirect('pro_detail', pk=service.profesional.pk)

    cart = request.session.get('somos_cart', [])
    if any(item.get('kind', 'service') == 'service' and item.get('slot_id') == slot.id for item in cart):
        messages.warning(request, 'Ese bloque horario ya está en tu carrito.')
        return redirect('cart')

    cart.append({
        'kind': 'service',
        'service_id': service.id,
        'slot_id': slot.id,
        'pro_id': service.profesional.id,
        'profesional': service.profesional.nombre_completo,
        'servicio': service.nombre,
        'precio': service.precio,
        'subtotal': service.precio,
        'cantidad': 1,
        'duracion': service.duracion_min,
        'dia': slot.dia_etiqueta,
        'hora': slot.hora_etiqueta,
    })
    request.session['somos_cart'] = cart
    request.session.modified = True
    messages.success(request, f'"{service.nombre}" agregado al carrito.')
    return redirect('cart')


@require_POST
def cart_add_product(request):
    product_id = request.POST.get('product_id')
    try:
        cantidad = max(1, min(10, int(request.POST.get('cantidad', '1'))))
    except ValueError:
        cantidad = 1

    product = get_object_or_404(Product, pk=product_id, activo=True)
    if product.stock < cantidad:
        messages.error(request, f'Stock insuficiente para "{product.nombre}" (disponibles: {product.stock}).')
        return redirect(request.META.get('HTTP_REFERER', '/productos/'))

    cart = request.session.get('somos_cart', [])
    existing = next((i for i in cart if i.get('kind') == 'product' and i.get('product_id') == product.id), None)
    if existing:
        nueva_cant = min(product.stock, existing['cantidad'] + cantidad)
        existing['cantidad'] = nueva_cant
        existing['subtotal'] = existing['precio'] * nueva_cant
    else:
        cart.append({
            'kind': 'product',
            'product_id': product.id,
            'profesional': product.vendedor_nombre,
            'servicio': product.nombre,
            'categoria': product.categoria,
            'precio': product.precio,
            'cantidad': cantidad,
            'subtotal': product.precio * cantidad,
        })
    request.session['somos_cart'] = cart
    request.session.modified = True
    messages.success(request, f'Producto "{product.nombre}" agregado al carrito.')
    return redirect('cart')


@require_POST
def cart_remove(request, index):
    cart = request.session.get('somos_cart', [])
    if 0 <= index < len(cart):
        cart.pop(index)
        request.session['somos_cart'] = cart
        request.session.modified = True
        messages.info(request, 'Servicio eliminado del carrito.')
    return redirect('cart')


def cart_view(request):
    cart = request.session.get('somos_cart', [])
    subtotal = sum(int(i.get('subtotal', i['precio'])) for i in cart)
    config = PlatformConfig.get_solo()
    desglose = config.calcular_desglose(subtotal)
    return render(
        request,
        'marketplace/cart.html',
        {'cart': cart, 'desglose': desglose},
    )


@role_required('cliente')
def checkout_view(request):
    cart = request.session.get('somos_cart', [])
    if not cart:
        messages.warning(request, 'Tu carrito está vacío.')
        return redirect('cart')

    config = PlatformConfig.get_solo()
    profile = request.user.profile
    subtotal = sum(int(i.get('subtotal', i['precio'])) for i in cart)
    desglose = config.calcular_desglose(subtotal)
    has_products = any(i.get('kind') == 'product' for i in cart)

    if request.method == 'POST':
        accion = request.POST.get('accion', 'pagar')
        if accion == 'simular_rechazo':
            messages.error(
                request,
                'Pago rechazado por el PSP (fondos insuficientes o tarjeta rechazada). La orden permanece Pendiente de Pago; puedes reintentar.',
            )
            return redirect('checkout')

        tipo_cliente = request.POST.get('tipo_cliente', profile.tipo_cliente or 'persona')
        rut_raw = request.POST.get('rut', '').strip()
        nombre = request.POST.get('nombre', '').strip()
        proyecto = request.POST.get('proyecto_fondo', '').strip()
        modo_entrega = request.POST.get('modo_entrega', 'retiro')
        acepta_tc = request.POST.get('acepta_tc') == 'on'

        if not acepta_tc:
            messages.error(request, 'Debes aceptar los términos de Intermediario Puro de Servicios para continuar.')
        elif not rut_raw or not nombre:
            messages.error(request, 'Completa el RUT/RUN y el nombre o razón social.')
        elif not validar_rut_chileno(rut_raw):
            messages.error(request, 'El RUT/RUN ingresado no es válido (ejemplo: 11.111.111-1).')
        else:
            rut_fmt = formatear_rut(rut_raw)
            doc_tipo = (
                'Factura'
                if tipo_cliente == 'empresa'
                else ('Factura / Certificado Rendición Fondos Públicos' if tipo_cliente == 'institucion' else 'Boleta')
            )
            base_num = 1001 + Booking.objects.count() + ProductOrder.objects.count()
            tx_group = f"TX-{base_num}"

            try:
                with transaction.atomic():
                    for idx, item in enumerate(cart):
                        kind = item.get('kind', 'service')
                        codigo_tx = tx_group if len(cart) == 1 else f"{tx_group}-{idx + 1}"

                        if kind == 'product':
                            product = Product.objects.select_for_update().get(pk=item['product_id'])
                            cant = int(item.get('cantidad', 1))
                            if product.stock < cant:
                                raise ValueError(f'Stock insuficiente para "{product.nombre}".')
                            product.stock -= cant
                            product.save(update_fields=['stock'])

                            sub_item = product.precio * cant
                            d_prod = config.calcular_desglose(sub_item)
                            ProductOrder.objects.create(
                                codigo_tx=f"PR-{codigo_tx}",
                                tx_group=tx_group,
                                cliente=request.user,
                                producto=product,
                                cantidad=cant,
                                precio_unitario=product.precio,
                                subtotal=sub_item,
                                service_fee=d_prod['service_fee'],
                                total_pagado=d_prod['total_cliente'],
                                tipo_cliente=tipo_cliente,
                                rut_cliente=rut_fmt,
                                nombre_cliente=nombre,
                                documento_tributario=doc_tipo,
                                modo_entrega=modo_entrega,
                                estado='pagada',
                            )
                        else:
                            service = Service.objects.select_related('profesional').get(pk=item['service_id'])
                            slot = TimeSlot.objects.select_for_update().get(pk=item['slot_id'])
                            if slot.ocupado:
                                raise ValueError(f"El horario {slot.dia_etiqueta} {slot.hora_etiqueta} ya no está disponible.")

                            slot.ocupado = True
                            slot.save(update_fields=['ocupado'])

                            d = config.calcular_desglose(service.precio)
                            booking = Booking.objects.create(
                                codigo_tx=codigo_tx,
                                tx_group=tx_group,
                                cliente=request.user,
                                profesional=service.profesional,
                                servicio=service,
                                slot=slot,
                                dia_etiqueta=slot.dia_etiqueta,
                                hora_etiqueta=slot.hora_etiqueta,
                                precio_servicio=d['subtotal'],
                                service_fee=d['service_fee'],
                                take_rate=d['take_rate'],
                                total_pagado=d['total_cliente'],
                                neto_profesional=d['neto_profesional'],
                                ingreso_somos=d['ingreso_somos'],
                                tipo_cliente=tipo_cliente,
                                rut_cliente=rut_fmt,
                                nombre_cliente=nombre,
                                proyecto_fondo=proyecto,
                                documento_tributario=doc_tipo,
                                estado='pagada',
                            )
                            booking.registrar_auditoria(
                                f"Cliente ({nombre})",
                                f"Pago aprobado por PSP (${d['total_cliente']:,}). Fondos retenidos en Escrow ({doc_tipo}).",
                            )

                    profile.tipo_cliente = tipo_cliente
                    profile.rut = rut_fmt
                    profile.nombre_entidad = nombre
                    profile.proyecto_fondo = proyecto
                    profile.acepta_intermediacion = True
                    profile.fecha_aceptacion_tc = timezone.now()
                    profile.save()

                    request.session['somos_cart'] = []
                    request.session.modified = True
                return redirect('confirmation', tx_group=tx_group)
            except ValueError as err:
                messages.error(request, str(err))
                return redirect('cart')

    return render(
        request,
        'marketplace/checkout.html',
        {'cart': cart, 'desglose': desglose, 'profile': profile, 'has_products': has_products},
    )


@role_required('cliente')
def confirmation_view(request, tx_group):
    bookings = Booking.objects.filter(tx_group=tx_group, cliente=request.user).select_related('servicio', 'profesional__user')
    product_orders = ProductOrder.objects.filter(tx_group=tx_group, cliente=request.user).select_related('producto')
    if not bookings.exists() and not product_orders.exists():
        messages.warning(request, 'No se encontró ese comprobante de transacción.')
        return redirect('my_bookings')
    first = bookings.first() or product_orders.first()
    total_grupo = sum(b.total_pagado for b in bookings) + sum(o.total_pagado for o in product_orders)
    return render(
        request,
        'marketplace/confirmation.html',
        {
            'bookings': bookings,
            'product_orders': product_orders,
            'first': first,
            'total_grupo': total_grupo,
            'tx_group': tx_group,
        },
    )


@role_required('cliente')
def my_bookings_view(request):
    if request.method == 'POST':
        booking_id = request.POST.get('booking_id')
        accion = request.POST.get('accion')
        booking = get_object_or_404(Booking, pk=booking_id, cliente=request.user)

        if accion == 'confirmar_liberar' and booking.estado == 'finalizada':
            booking.estado = 'liquidada'
            booking.save(update_fields=['estado', 'actualizado_en'])
            booking.registrar_auditoria(
                f"Cliente ({booking.nombre_cliente})",
                f"Servicio confirmado sin reclamos. PSP ejecuta Split Payment: libera ${booking.neto_profesional:,} al profesional y ${booking.ingreso_somos:,} a Somos.",
            )
            messages.success(request, f'Reserva {booking.codigo_tx} liquidada. Ya puedes calificar el servicio.')
        elif accion == 'abrir_reclamo' and booking.estado in ('pagada', 'finalizada'):
            motivo = request.POST.get('motivo', '').strip()
            if not motivo:
                messages.error(request, 'Describe brevemente el motivo del reclamo.')
            else:
                booking.estado = 'en_reclamo'
                booking.motivo_reclamo = motivo
                booking.fecha_reclamo = timezone.now()
                booking.save(update_fields=['estado', 'motivo_reclamo', 'fecha_reclamo', 'actualizado_en'])
                booking.registrar_auditoria(
                    f"Cliente ({booking.nombre_cliente})",
                    f'Reclamo abierto: "{motivo}". Liberación de fondos Escrow detenida hasta resolución de Administración.',
                )
                messages.warning(request, f'Reclamo registrado en {booking.codigo_tx}. Administración revisará el caso.')
        return redirect('my_bookings')

    bookings = (
        Booking.objects.filter(cliente=request.user)
        .select_related('servicio', 'profesional__user')
        .prefetch_related('audit_logs')
    )
    product_orders = ProductOrder.objects.filter(cliente=request.user).select_related('producto')
    return render(request, 'marketplace/my_bookings.html', {'bookings': bookings, 'product_orders': product_orders})


@role_required('cliente')
def rate_booking_view(request, codigo_tx):
    booking = get_object_or_404(
        Booking.objects.select_related('profesional__user', 'servicio'),
        codigo_tx=codigo_tx,
        cliente=request.user,
    )
    if booking.estado != 'liquidada':
        messages.warning(request, 'Solo se pueden calificar servicios en estado Liquidada (transacción finalizada).')
        return redirect('my_bookings')

    if request.method == 'POST':
        try:
            estrellas = int(request.POST.get('estrellas', '0'))
        except ValueError:
            estrellas = 0
        comentario = request.POST.get('comentario', '').strip()

        if estrellas < 1 or estrellas > 5 or not comentario:
            messages.error(request, 'Selecciona una valoración de 1 a 5 estrellas y escribe tu comentario.')
        else:
            with transaction.atomic():
                Review.objects.create(
                    booking=booking,
                    profesional=booking.profesional,
                    autor_nombre=f"{booking.nombre_cliente} ({booking.codigo_tx})",
                    estrellas=estrellas,
                    comentario=comentario,
                )
                booking.estado = 'calificada'
                booking.save(update_fields=['estado', 'actualizado_en'])
                booking.registrar_auditoria(
                    f"Cliente ({booking.nombre_cliente})",
                    f'Calificación verificada registrada: {estrellas}★ ("{comentario}").',
                )
                booking.profesional.recalcular_rating()
            messages.success(request, '¡Gracias! Tu calificación fue registrada y actualizada en el directorio.')
            return redirect('my_bookings')

    return render(request, 'marketplace/rate_booking.html', {'booking': booking})


@role_required('profesional')
def vendor_dashboard_view(request):
    pro = getattr(request.user, 'professional_profile', None)
    if pro is None:
        messages.error(request, 'No tienes un perfil profesional asociado.')
        return redirect('home')

    config = PlatformConfig.get_solo()
    srv_form = ServiceForm()

    if request.method == 'POST' and pro.estado_validacion == 'aprobado':
        accion = request.POST.get('accion')
        if accion == 'marcar_finalizado':
            booking = get_object_or_404(Booking, pk=request.POST.get('booking_id'), profesional=pro, estado='pagada')
            booking.estado = 'finalizada'
            booking.save(update_fields=['estado', 'actualizado_en'])
            booking.registrar_auditoria(
                f"Profesional ({pro.nombre_completo})",
                f'Servicio marcado como "Finalizado". Se activa plazo de {config.claim_window_days} días de garantía antes de liquidar.',
            )
            messages.success(request, f'Reserva {booking.codigo_tx} marcada como Finalizada.')
            return redirect('vendor_dashboard')
        elif accion == 'agregar_servicio':
            srv_form = ServiceForm(request.POST)
            if srv_form.is_valid():
                srv = srv_form.save(commit=False)
                srv.profesional = pro
                srv.save()
                messages.success(request, f'Servicio "{srv.nombre}" publicado en tu catálogo.')
                return redirect('vendor_dashboard')
        elif accion == 'agregar_horario':
            dia = request.POST.get('dia_etiqueta', '').strip()
            hora = request.POST.get('hora_etiqueta', '').strip()
            if dia and hora:
                _, created = TimeSlot.objects.get_or_create(profesional=pro, dia_etiqueta=dia, hora_etiqueta=hora)
                if created:
                    messages.success(request, f'Bloque horario {dia} {hora} agregado a tu agenda.')
                else:
                    messages.info(request, 'Ese bloque horario ya existe en tu agenda.')
            return redirect('vendor_dashboard')

    bookings = pro.bookings.select_related('servicio', 'cliente').all()
    retenido = sum(b.neto_profesional for b in bookings if b.estado in ('pagada', 'finalizada', 'en_reclamo'))
    liquidado = sum(b.neto_profesional for b in bookings if b.estado in ('liquidada', 'calificada'))

    servicios_con_neto = []
    for s in pro.services.filter(activo=True):
        servicios_con_neto.append({'service': s, 'desglose': config.calcular_desglose(s.precio)})

    return render(
        request,
        'marketplace/vendor_dashboard.html',
        {
            'pro': pro,
            'bookings': bookings,
            'retenido': retenido,
            'liquidado': liquidado,
            'servicios_con_neto': servicios_con_neto,
            'slots': pro.slots.all(),
            'srv_form': srv_form,
        },
    )


@role_required('admin')
def admin_dashboard_view(request):
    config = PlatformConfig.get_solo()
    cfg_form = PlatformConfigForm(instance=config)

    if request.method == 'POST':
        accion = request.POST.get('accion')
        if accion == 'guardar_config':
            cfg_form = PlatformConfigForm(request.POST, instance=config)
            if cfg_form.is_valid():
                cfg_form.save()
                messages.success(request, 'Reglas de comisión, plazo y nota mínima actualizadas globalmente.')
                return redirect('admin_dashboard')
        elif accion in ('aprobar_pro', 'rechazar_pro'):
            pro = get_object_or_404(ProfessionalProfile, pk=request.POST.get('pro_id'))
            pro.estado_validacion = 'aprobado' if accion == 'aprobar_pro' else 'rechazado'
            pro.save(update_fields=['estado_validacion'])
            messages.success(request, f'Profesional {pro.nombre_completo}: estado actualizado a {pro.get_estado_validacion_display()}.')
            return redirect('admin_dashboard')
        elif accion == 'toggle_suspension':
            pro = get_object_or_404(ProfessionalProfile, pk=request.POST.get('pro_id'))
            pro.suspendido = not pro.suspendido
            pro.save(update_fields=['suspendido'])
            estado_txt = 'suspendida' if pro.suspendido else 'reactivada'
            messages.info(request, f'Cuenta de {pro.nombre_completo} {estado_txt}.')
            return redirect('admin_dashboard')
        elif accion in ('reembolsar', 'liberar_escrow'):
            booking = get_object_or_404(Booking, pk=request.POST.get('booking_id'), estado='en_reclamo')
            if accion == 'reembolsar':
                booking.estado = 'reembolsada'
                booking.save(update_fields=['estado', 'actualizado_en'])
                booking.registrar_auditoria(
                    'Administración Somos',
                    f'Reclamo aprobado. PSP ejecuta reembolso del 100% (${booking.total_pagado:,}) al cliente.',
                )
                messages.success(request, f'Reembolso 100% ejecutado para {booking.codigo_tx}.')
            else:
                booking.estado = 'liquidada'
                booking.save(update_fields=['estado', 'actualizado_en'])
                booking.registrar_auditoria(
                    'Administración Somos',
                    f'Reclamo desestimado tras revisión. PSP libera ${booking.neto_profesional:,} al profesional.',
                )
                messages.success(request, f'Fondos liberados al profesional para {booking.codigo_tx}.')
            return redirect('admin_dashboard')

        elif accion == 'agregar_producto':
            pform = ProductForm(request.POST)
            if pform.is_valid():
                pform.save()
                messages.success(request, 'Producto publicado en la Tienda Somos.')
                return redirect('admin_dashboard')

    all_bookings = Booking.objects.select_related('servicio', 'profesional__user', 'cliente').all()
    all_orders = ProductOrder.objects.select_related('producto', 'cliente').all()
    all_products = Product.objects.all()
    en_escrow = sum(b.total_pagado for b in all_bookings if b.estado in ('pagada', 'finalizada', 'en_reclamo'))
    ingresos_somos = sum(b.ingreso_somos for b in all_bookings if b.estado in ('liquidada', 'calificada')) + sum(o.service_fee for o in all_orders)
    reclamos_abiertos = sum(1 for b in all_bookings if b.estado == 'en_reclamo')

    pendientes = ProfessionalProfile.objects.filter(estado_validacion='pendiente').select_related('user')
    alertas_reputacion = ProfessionalProfile.objects.filter(
        Q(rating_promedio__lt=config.min_rating) | Q(suspendido=True),
        estado_validacion='aprobado',
    ).select_related('user')

    return render(
        request,
        'marketplace/admin_dashboard.html',
        {
            'cfg_form': cfg_form,
            'total_reservas': all_bookings.count(),
            'total_pedidos_prod': all_orders.count(),
            'en_escrow': en_escrow,
            'ingresos_somos': ingresos_somos,
            'reclamos_abiertos': reclamos_abiertos,
            'pendientes': pendientes,
            'alertas_reputacion': alertas_reputacion,
            'bookings': all_bookings,
            'product_orders': all_orders,
            'productos': all_products,
            'categorias_prod': [c[0] for c in Product.CATEGORIAS],
        },
    )


def flow_architecture_view(request):
    return render(request, 'marketplace/flow_architecture.html')
