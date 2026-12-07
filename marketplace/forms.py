from django import forms
from django.contrib.auth.models import User
from .models import UserProfile, ProfessionalProfile, Service, PlatformConfig, Product
from .validators import validate_rut, formatear_rut


class ClientRegisterForm(forms.Form):
    tipo_cliente = forms.ChoiceField(choices=UserProfile.TIPO_CLIENTE_CHOICES, label='Tipo de cliente')
    rut = forms.CharField(max_length=20, label='RUT / RUN', validators=[validate_rut])
    nombre_entidad = forms.CharField(max_length=150, label='Nombre o Razón Social')
    proyecto_fondo = forms.CharField(max_length=200, required=False, label='Proyecto / Fondo público a rendir (opcional)')
    email = forms.EmailField(label='Correo electrónico')
    password = forms.CharField(min_length=6, widget=forms.PasswordInput, label='Contraseña')
    acepta_intermediacion = forms.BooleanField(
        required=True,
        label='Acepto los Términos y Condiciones: declaro que Somos actúa como Intermediario Puro de Servicios.'
    )

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError('Ya existe una cuenta registrada con este correo.')
        return email

    def clean_rut(self):
        return formatear_rut(self.cleaned_data['rut'])


class ProfessionalRegisterForm(forms.Form):
    nombre = forms.CharField(max_length=120, label='Nombre completo')
    rut = forms.CharField(max_length=20, label='RUT / RUN', validators=[validate_rut])
    especialidad = forms.ChoiceField(choices=ProfessionalProfile.ESPECIALIDADES, label='Especialidad')
    region = forms.ChoiceField(choices=ProfessionalProfile.REGIONES, label='Región')
    credenciales = forms.CharField(max_length=300, label='Credenciales (Título / Registro SIS / SII)')
    bio = forms.CharField(widget=forms.Textarea(attrs={'rows': 2}), required=False, label='Presentación profesional')
    email = forms.EmailField(label='Correo electrónico')
    password = forms.CharField(min_length=6, widget=forms.PasswordInput, label='Contraseña')
    acepta_intermediacion = forms.BooleanField(
        required=True,
        label='Acepto T&C: registro gratuito, Somos actúa como Intermediario Puro y mi cuenta requiere validación previa.'
    )

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError('Ya existe una cuenta registrada con este correo.')
        return email

    def clean_rut(self):
        return formatear_rut(self.cleaned_data['rut'])


class ServiceForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = ['nombre', 'precio', 'duracion_min', 'modalidad', 'descripcion']
        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 2}),
        }


class PlatformConfigForm(forms.ModelForm):
    class Meta:
        model = PlatformConfig
        fields = [
            'service_fee_pct',
            'take_rate_pct',
            'claim_window_days',
            'min_rating',
            'psp_name',
            'direccion_tienda',
            'horario_tienda',
            'google_maps_url',
            'google_maps_embed_query',
        ]


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['nombre', 'categoria', 'precio', 'stock', 'descripcion', 'imagen', 'retiro_tienda', 'envio_chile']
        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 2}),
        }
