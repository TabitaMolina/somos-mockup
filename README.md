# Somos Multiespacio Curicó — Plataforma Web B2B en Django

Marketplace B2B Administrado (Multivendor) de bienestar integral e inclusivo desarrollado en **Django**, con identidad visual y paleta oficial extraída del logo de **Somos Multiespacio Curicó** (`#6C2C58`, `#009494`, `#F03850`, `#F89C2C`).

## 1. Las 3 Cuentas y Privilegios (RBAC)

El comando `seed_somos` (ejecutado automáticamente en el primer arranque en Vercel) crea las 3 cuentas base:

| Rol | Correo | Contraseña | Privilegios |
| :--- | :--- | :--- | :--- |
| **Cliente (Buyer)** | `cliente@empresa.cl` | `Somos2026!` | Explorar especialistas, tienda de productos, bolsa unificada, pago con RUT/Factura/Fondos Públicos/Boleta, seguimiento de pago protegido, reclamos y calificación 1–5★. |
| **Profesional (Vendor)** | `andrea@somos.cl` | `Somos2026!` | Gestionar catálogo, horarios, ver ingresos netos (descontado Take Rate) y marcar reservas como **Finalizado**. |
| **Administrador (Somos)** | `admin@somos.cl` | `AdminSomos2026!` | Control Maestro (`/panel-admin/`) + Django Admin (`/django-admin/`): comisiones, dirección/mapa, validar credenciales, alertas de reputación/suspensión, reembolsos y gestión de tienda. |

## 2. Despliegue en Vercel (Recomendado — Rápido y sin espera de arranque en frío)

El proyecto está configurado de forma nativa para **Vercel Python Runtime (Fluid Compute)** con `vercel.json`, `pyproject.toml`, `STATIC_ROOT` automático en Vercel CDN y bootstrap automático de base de datos en `somos_core/wsgi.py`.

1. Entra a https://vercel.com/new e inicia sesión con **GitHub**.
2. Importa el repositorio **`TabitaMolina/somos-mockup`** (rama `main`).
3. *(Opcional recomendado)* Agrega la variable de entorno `SECRET_KEY` con una clave segura.
4. Haz clic en **Deploy**: en ~1 minuto tendrás tu sitio vivo en `https://somos-mockup.vercel.app` (o el nombre que elijas), con todas las imágenes servidas desde el CDN global de Vercel.
5. **Para base de datos persistente gratuita (recomendado):** dentro de tu proyecto en Vercel ve a **Storage → Create Database → Neon (Serverless Postgres)** y conéctala al proyecto. Vercel inyectará `DATABASE_URL` / `POSTGRES_URL` automáticamente y en el siguiente despliegue tus usuarios, reservas y compras quedarán guardados de forma permanente.
6. **Para tu dominio propio (`.cl`):** en Vercel ve a **Settings → Domains**, agrega `somosmultiespacio.cl` y configura los registros DNS en NIC Chile / Cloudflare.

## 3. Ejecución local

```bash
python manage.py migrate
python manage.py seed_somos
python manage.py runserver
```

Abrir en el navegador: `http://127.0.0.1:8000/`
