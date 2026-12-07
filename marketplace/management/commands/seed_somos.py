from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from marketplace.models import (
    PlatformConfig,
    Product,
    ProfessionalProfile,
    Review,
    Service,
    TimeSlot,
    UserProfile,
)


class Command(BaseCommand):
    help = 'Crea las 3 cuentas principales (Cliente, Profesional, Admin) y el catálogo inicial de Somos Multiespacio Curicó.'

    def handle(self, *args, **options):
        PlatformConfig.get_solo()

        # 1. Cuenta Administrador Somos
        admin_user, created = User.objects.get_or_create(
            username='admin@somos.cl',
            defaults={
                'email': 'admin@somos.cl',
                'first_name': 'Administración',
                'last_name': 'Somos',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if created:
            admin_user.set_password('AdminSomos2026!')
            admin_user.save()
        UserProfile.objects.get_or_create(
            user=admin_user,
            defaults={
                'role': 'admin',
                'nombre_entidad': 'Administración Somos Curicó',
                'acepta_intermediacion': True,
                'fecha_aceptacion_tc': timezone.now(),
            },
        )

        # 2. Cuenta Cliente B2B (Empresa)
        cli_user, created = User.objects.get_or_create(
            username='cliente@empresa.cl',
            defaults={
                'email': 'cliente@empresa.cl',
                'first_name': 'Agrícola',
                'last_name': 'Valle Central SpA',
            },
        )
        if created:
            cli_user.set_password('Somos2026!')
            cli_user.save()
        UserProfile.objects.get_or_create(
            user=cli_user,
            defaults={
                'role': 'cliente',
                'tipo_cliente': 'empresa',
                'rut': '76.123.456-7',
                'nombre_entidad': 'Agrícola Valle Central SpA',
                'acepta_intermediacion': True,
                'fecha_aceptacion_tc': timezone.now(),
            },
        )

        # 3. Profesionales verificados (incluye cuenta principal andrea@somos.cl + alerta reputación)
        pros_data = [
            {
                'email': 'andrea@somos.cl',
                'first': 'Andrea',
                'last': 'Lagos',
                'esp': 'Pausa activa',
                'region': 'Maule',
                'color': '#009494',
                'imagen': 'img/srv_pausa_activa.jpg',
                'bio': 'Kinesióloga especialista en bienestar corporativo, pausas activas y manejo del estrés laboral para empresas, municipios y juntas de vecinos.',
                'cred': 'Título Kinesiología (SIS), Certificada Pausas Activas Corporativas, Inicio SII',
                'servicios': [
                    ('Pausa activa para equipos (hasta 20 personas)', 45000, 45, 'Presencial'),
                    ('Taller de manejo del estrés laboral', 60000, 90, 'Presencial, En línea'),
                ],
                'dias': ['Vie 20', 'Sáb 21', 'Lun 23'],
                'horas': ['09:00', '11:00', '16:00'],
                'resenas': [
                    (5, 'Contratamos la pausa activa para la oficina en Curicó y al equipo le encantó.', 'Agrícola Valle Central SpA'),
                    (5, 'Excelente puntualidad y factura al día para nuestra empresa.', 'Viña del Maule Ltda.'),
                ],
            },
            {
                'email': 'camila@somos.cl',
                'first': 'Camila',
                'last': 'Rojas',
                'esp': 'Belleza inclusiva',
                'region': 'Maule',
                'color': '#6C2C58',
                'imagen': 'img/srv_espacio_inclusivo.jpg',
                'bio': 'Atención con ritmo propio, sin apuro y en un espacio sensorial tranquilo. Se explica cada paso antes de empezar; ideal para niños y personas neurodivergentes.',
                'cred': 'Certificación Estética Inclusiva, Capacitación Neurodivergencia, Inicio SII',
                'servicios': [
                    ('Corte y peinado inclusivo (ritmo propio)', 18000, 60, 'Presencial, Domicilio'),
                    ('Peinado y preparación para evento', 25000, 90, 'Presencial'),
                ],
                'dias': ['Lun 16', 'Mar 17', 'Mié 18', 'Jue 19'],
                'horas': ['09:00', '10:30', '15:00', '16:30'],
                'resenas': [
                    (5, 'Tuvo muchísima paciencia con mi hijo neurodivergente. Espacio tranquilo y acogedor.', 'Persona natural'),
                    (5, 'Me explicó cada paso antes de comenzar, 100% recomendada.', 'Persona natural'),
                ],
            },
            {
                'email': 'valentina@somos.cl',
                'first': 'Valentina',
                'last': 'Soto',
                'esp': 'Atención domiciliaria',
                'region': 'Maule',
                'color': '#009494',
                'imagen': 'img/srv_enfermeria_domiciliaria.jpg',
                'bio': 'Enfermera universitaria con enfoque comunitario. Atención a domicilio y operativos preventivos en sedes de juntas de vecinos.',
                'cred': 'Título Enfermería Universitaria (SIS), RCP Vigente, Inicio SII',
                'servicios': [
                    ('Operativo preventivo adulto mayor (Junta de Vecinos)', 35000, 120, 'Domicilio'),
                    ('Curación avanzada domiciliaria', 20000, 45, 'Domicilio'),
                ],
                'dias': ['Lun 16', 'Mié 18', 'Vie 20'],
                'horas': ['08:30', '11:00', '14:30'],
                'resenas': [
                    (5, 'Muy puntual en nuestra sede vecinal, excelente documentación para rendir el fondo municipal.', 'Junta de Vecinos Curicó Norte'),
                ],
            },
            {
                'email': 'daniela@somos.cl',
                'first': 'Daniela',
                'last': 'Muñoz',
                'esp': 'Masoterapia',
                'region': 'Biobío',
                'color': '#F03850',
                'imagen': 'img/srv_masoterapia.jpg',
                'bio': 'Alivio de tensiones musculares y bienestar físico corporativo mediante masoterapia descontracturante en silla ergonómica.',
                'cred': 'Técnico en Masoterapia, Diplomado Ergonomía Laboral',
                'servicios': [
                    ('Masaje descontracturante corporativo en silla', 22000, 60, 'Presencial'),
                    ('Masaje relajación profunda', 30000, 90, 'Presencial, En línea'),
                ],
                'dias': ['Mar 17', 'Jue 19', 'Sáb 21'],
                'horas': ['10:00', '12:30', '16:00'],
                'resenas': [
                    (5, 'Jornada increíble para nuestros 15 colaboradores.', 'Empresa Privada'),
                ],
            },
            {
                'email': 'francisca@somos.cl',
                'first': 'Francisca',
                'last': 'Araya',
                'esp': 'Fonoaudiología',
                'region': 'Biobío',
                'color': '#F89C2C',
                'imagen': 'img/srv_psicologia_online.jpg',
                'bio': 'Evaluación y terapia del lenguaje infantil/adulto y talleres de cuidado vocal para equipos docentes y fundaciones.',
                'cred': 'Título Fonoaudiología (SIS), Diplomado Voz Ocupacional',
                'servicios': [
                    ('Evaluación fonoaudiológica integral', 25000, 60, 'Presencial, En línea'),
                    ('Sesión de terapia infantil online', 20000, 45, 'En línea'),
                ],
                'dias': ['Lun 16', 'Mié 18', 'Vie 20'],
                'horas': ['09:30', '11:30', '15:30'],
                'resenas': [
                    (5, 'Sesiones online muy dinámicas, excelente avance.', 'Fundación Educa Maule'),
                ],
            },
            {
                'email': 'constanza@somos.cl',
                'first': 'Constanza',
                'last': 'Vera',
                'esp': 'Psicología online',
                'region': 'Metropolitana',
                'color': '#6C2C58',
                'imagen': 'img/srv_psicologia_online.jpg',
                'bio': 'Psicóloga clínica y organizacional especializada en prevención de burnout y acompañamiento integral por teleconsulta.',
                'cred': 'Título Psicología (SIS), Postítulo Salud Mental Laboral',
                'servicios': [
                    ('Sesión de psicoterapia individual online', 28000, 50, 'En línea'),
                    ('Primera consulta de orientación', 15000, 30, 'En línea'),
                ],
                'dias': ['Lun 16', 'Mié 18', 'Vie 20'],
                'horas': ['18:00', '19:00', '20:00'],
                'resenas': [
                    (5, 'Muy empática, genera un espacio seguro desde la primera sesión.', 'Persona natural'),
                ],
            },
            {
                'email': 'rodrigo@somos.cl',
                'first': 'Rodrigo',
                'last': 'Fuentes',
                'esp': 'Masoterapia',
                'region': 'Maule',
                'color': '#6C2C58',
                'imagen': 'img/srv_masoterapia.jpg',
                'bio': 'Masajes deportivos y relajantes en consulta particular.',
                'cred': 'Certificado Masoterapia',
                'servicios': [
                    ('Masaje deportivo', 24000, 50, 'Presencial'),
                ],
                'dias': ['Mar 17', 'Jue 19'],
                'horas': ['15:00', '17:00'],
                'resenas': [
                    (3, 'Llegó 20 minutos tarde a la sesión agendada.', 'Persona natural'),
                    (3, 'Servicio correcto, pero poca puntualidad.', 'Persona natural'),
                ],
            },
        ]

        for item in pros_data:
            u, created = User.objects.get_or_create(
                username=item['email'],
                defaults={'email': item['email'], 'first_name': item['first'], 'last_name': item['last']},
            )
            if created:
                u.set_password('Somos2026!')
                u.save()
            UserProfile.objects.get_or_create(
                user=u,
                defaults={
                    'role': 'profesional',
                    'nombre_entidad': f"{item['first']} {item['last']}",
                    'acepta_intermediacion': True,
                    'fecha_aceptacion_tc': timezone.now(),
                },
            )
            pro, pro_created = ProfessionalProfile.objects.get_or_create(
                user=u,
                defaults={
                    'especialidad': item['esp'],
                    'region': item['region'],
                    'bio': item['bio'],
                    'credenciales': item['cred'],
                    'color_avatar': item['color'],
                    'imagen': item['imagen'],
                    'estado_validacion': 'aprobado',
                },
            )
            if not pro_created and pro.imagen != item['imagen']:
                pro.imagen = item['imagen']
                pro.save(update_fields=['imagen'])
            if pro_created:
                for nombre, precio, dur, mod in item['servicios']:
                    Service.objects.create(profesional=pro, nombre=nombre, precio=precio, duracion_min=dur, modalidad=mod)
                for d in item['dias']:
                    for h in item['horas']:
                        TimeSlot.objects.create(profesional=pro, dia_etiqueta=d, hora_etiqueta=h)
                for est, txt, autor in item['resenas']:
                    Review.objects.create(profesional=pro, estrellas=est, comentario=txt, autor_nombre=autor)
                pro.recalcular_rating()

        # 4. Profesionales pendientes de validación por Admin (RF-43)
        pendientes = [
            ('marcela@somos.cl', 'Marcela', 'Díaz', 'Kinesiología', 'Maule', 'Título Kinesiología U. de Talca, Registro SIS #88412'),
            ('pablo@somos.cl', 'Pablo', 'Núñez', 'Psicología online', 'Metropolitana', 'Título Psicología PUC, Certificado Antecedentes, Inicio SII'),
        ]
        for em, f, l, esp, reg, cred in pendientes:
            u, created = User.objects.get_or_create(username=em, defaults={'email': em, 'first_name': f, 'last_name': l})
            if created:
                u.set_password('Somos2026!')
                u.save()
            UserProfile.objects.get_or_create(
                user=u,
                defaults={'role': 'profesional', 'nombre_entidad': f"{f} {l}", 'acepta_intermediacion': True, 'fecha_aceptacion_tc': timezone.now()},
            )
            pro, pro_created = ProfessionalProfile.objects.get_or_create(
                user=u,
                defaults={'especialidad': esp, 'region': reg, 'credenciales': cred, 'color_avatar': '#F89C2C', 'estado_validacion': 'pendiente'},
            )
            if pro_created:
                Service.objects.create(profesional=pro, nombre=f"Sesión de {esp}", precio=26000, duracion_min=60, modalidad='Presencial, En línea')
                TimeSlot.objects.create(profesional=pro, dia_etiqueta='Lun 16', hora_etiqueta='10:00')

        # 5. Catálogo inicial de productos en venta (Tienda Somos Multiespacio Curicó)
        pro_andrea = ProfessionalProfile.objects.filter(user__email='andrea@somos.cl').first()
        pro_camila = ProfessionalProfile.objects.filter(user__email='camila@somos.cl').first()
        pro_daniela = ProfessionalProfile.objects.filter(user__email='daniela@somos.cl').first()

        productos_data = [
            (
                'Kit Pausa Activa Corporativa',
                'Bienestar corporativo',
                'Bandas elásticas de resistencia suave, pelota antiestrés ergonómica y guía impresa de estiramientos para equipos de oficina.',
                19900,
                25,
                'bi-activity',
                'img/prod_kit_pausa.jpg',
                '#009494',
                pro_andrea,
                True,
            ),
            (
                'Audífonos Reductores de Ruido Sensorial',
                'Regulación sensorial',
                'Orejeras hipoalergénicas ajustables para reducir sobrecarga acústica en espacios públicos, colegios y traslados.',
                24900,
                14,
                'bi-headphones',
                'img/prod_audifonos.jpg',
                '#6C2C58',
                pro_camila,
                True,
            ),
            (
                'Roll-On Calma & Lavanda Orgánica (30 ml)',
                'Aromaterapia y calma',
                'Mezcla botánica de lavanda del Maule y manzanilla para pausas de respiración, regulación emocional y descanso.',
                12500,
                30,
                'bi-droplet-half',
                'img/prod_lavanda.jpg',
                '#F89C2C',
                pro_daniela,
                True,
            ),
            (
                'Set de Regulación Táctil Inclusivo',
                'Regulación sensorial',
                'Colección de 4 elementos sensoriales silenciosos de silicona segura para concentración en aula, terapias o teletrabajo.',
                15900,
                18,
                'bi-stars',
                'img/prod_tactil.jpg',
                '#F03850',
                pro_camila,
                True,
            ),
            (
                'Agenda Visual de Rutinas Diarias',
                'Autonomía diaria',
                'Tablero magnético reutilizable con pictogramas claros para organizar rutinas en el hogar o sala terapéutica.',
                18500,
                12,
                'bi-calendar2-heart',
                'img/prod_agenda.jpg',
                '#009494',
                None,
                False,
            ),
            (
                'Box Bienestar Institucional (Pack 10 colaboradores)',
                'Bienestar corporativo',
                'Caja corporativa con infusiones naturales, guías de manejo del estrés y elementos de pausa activa. Apta para factura y fondos.',
                89000,
                8,
                'bi-box2-heart',
                'img/prod_box_corporativo.jpg',
                '#6C2C58',
                pro_andrea,
                False,
            ),
        ]
        for nom, cat, desc, precio, stock, ico, img, col, pro_owner, dest in productos_data:
            prod, created = Product.objects.get_or_create(
                nombre=nom,
                defaults={
                    'categoria': cat,
                    'descripcion': desc,
                    'precio': precio,
                    'stock': stock,
                    'icono': ico,
                    'imagen': img,
                    'color_acento': col,
                    'profesional': pro_owner,
                    'destacado': dest,
                },
            )
            if not created and not prod.imagen:
                prod.imagen = img
                prod.save(update_fields=['imagen'])

        self.stdout.write(self.style.SUCCESS('Base de datos Somos Multiespacio Curicó inicializada correctamente.'))
