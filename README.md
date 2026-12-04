# Somos Multiespacio Curicó — Plataforma Web B2B en Django

Marketplace B2B Administrado (Multivendor) de bienestar integral e inclusivo desarrollado en **Django**, con identidad visual y paleta oficial extraída del logo de **Somos Multiespacio Curicó** (`#6C2C58`, `#009494`, `#F03850`, `#F89C2C`).

## 1. Las 3 Cuentas y Privilegios (RBAC)

Al ejecutar `python manage.py seed_somos` se crean las 3 cuentas base:

| Rol | Correo | Contraseña | Privilegios |
| :--- | :--- | :--- | :--- |
| **Cliente (Buyer)** | `cliente@empresa.cl` | `Somos2026!` | Explorar, carrito multi-servicio, pagar con RUT/Factura/Fondos Públicos/Boleta, seguir Escrow, reclamar y calificar servicios liquidados. |
| **Profesional (Vendor)** | `andrea@somos.cl` | `Somos2026!` | Gestionar catálogo, horarios, ver ingresos netos (descontado Take Rate) y marcar reservas como **Finalizado**. |
| **Administrador (Somos)** | `admin@somos.cl` | `AdminSomos2026!` | Control Maestro (`/panel-admin/`) + Django Admin (`/django-admin/`): comisiones globales, validar credenciales, alertas de reputación/suspensión y reembolsos de Escrow. |

## 2. Ejecución local

```bash
python manage.py makemigrations marketplace
python manage.py migrate
python manage.py seed_somos
python manage.py runserver
```

Abrir en el navegador: `http://127.0.0.1:8000/`

## 3. Despliegue a producción con dominio propio (`.cl` / `.com`)

El proyecto incluye `requirements.txt`, `Procfile`, `Dockerfile`, `render.yaml`, `runtime.txt` y `.env.example`:

### Opción A: Render o Railway (recomendado, HTTPS automático)
1. Sube esta carpeta a un repositorio en GitHub.
2. En **Render** (usando `render.yaml`) o **Railway** (detecta `Dockerfile` / `Procfile`), conecta el repositorio y adjunta una base de datos **PostgreSQL**.
3. Configura las variables de entorno según `.env.example`:
   - `SECRET_KEY`: clave segura generada aleatoriamente.
   - `DEBUG=False`
   - `ALLOWED_HOSTS=tudominio.cl,www.tudominio.cl`
   - `CSRF_TRUSTED_ORIGINS=https://tudominio.cl,https://www.tudominio.cl`
   - `DATABASE_URL`: cadena de conexión PostgreSQL.
4. En el panel de tu proveedor de hosting, agrega tu **Custom Domain** (`tudominio.cl` y `www.tudominio.cl`) y apunta los registros DNS (`A` / `CNAME`) en **NIC Chile** (o tu registrador). El certificado SSL (HTTPS) se emite automáticamente.
