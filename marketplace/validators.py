import re
from django.core.exceptions import ValidationError


def limpiar_rut(rut: str) -> str:
    return re.sub(r'[^0-9kK]', '', (rut or '')).upper()


def formatear_rut(rut: str) -> str:
    limpio = limpiar_rut(rut)
    if len(limpio) < 2:
        return limpio
    cuerpo, dv = limpio[:-1], limpio[-1]
    cuerpo_fmt = f"{int(cuerpo):,}".replace(',', '.') if cuerpo.isdigit() else cuerpo
    return f"{cuerpo_fmt}-{dv}"


def validar_rut_chileno(rut: str) -> bool:
    limpio = limpiar_rut(rut)
    if len(limpio) < 8 or len(limpio) > 9:
        return False
    cuerpo, dv = limpio[:-1], limpio[-1]
    if not cuerpo.isdigit():
        return False
    suma = 0
    mult = 2
    for ch in reversed(cuerpo):
        suma += int(ch) * mult
        mult = 2 if mult == 7 else mult + 1
    res = 11 - (suma % 11)
    dv_esperado = '0' if res == 11 else ('K' if res == 10 else str(res))
    return dv == dv_esperado


def validate_rut(value: str):
    if not validar_rut_chileno(value):
        raise ValidationError('Ingresa un RUT o RUN chileno válido (ej: 11.111.111-1).')
