from functools import wraps
from django.shortcuts import redirect, render


def role_required(*allowed_roles):
    """Restringe una vista estrictamente a usuarios autenticados con alguno de los roles permitidos."""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect(f"/ingresar/?next={request.path}")
            profile = getattr(request.user, 'profile', None)
            user_role = profile.role if profile else ('admin' if request.user.is_superuser else 'cliente')
            if user_role not in allowed_roles:
                return render(
                    request,
                    'marketplace/access_denied.html',
                    {
                        'required_roles': allowed_roles,
                        'current_role': user_role,
                    },
                    status=403,
                )
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator
