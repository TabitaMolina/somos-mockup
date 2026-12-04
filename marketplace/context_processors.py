from .models import PlatformConfig


def somos_context(request):
    config = PlatformConfig.get_solo()
    cart = request.session.get('somos_cart', [])
    user_role = None
    user_display = None
    if request.user.is_authenticated:
        profile = getattr(request.user, 'profile', None)
        user_role = profile.role if profile else ('admin' if request.user.is_superuser else 'cliente')
        user_display = profile.display_name if profile else request.user.username
    return {
        'somos_config': config,
        'cart_count': len(cart),
        'user_role': user_role,
        'user_display': user_display,
    }
