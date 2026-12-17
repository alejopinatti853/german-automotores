from django import forms
from .models import Inquiry

# Motivo de la consulta (formulario de Contacto). No se guarda aparte: va al principio del mensaje.
TOPIC_CHOICES = [
    ('unidad', 'Consultar por una unidad'),
    ('usado', 'Cotizar mi usado'),
    ('financiacion', 'Financiación'),
    ('visita', 'Coordinar una visita'),
    ('otra', 'Otra consulta'),
]


class InquiryForm(forms.ModelForm):
    topic = forms.ChoiceField(label='Motivo', choices=[('', '')] + TOPIC_CHOICES, required=False)

    class Meta:
        model = Inquiry
        fields = ['full_name', 'phone', 'email', 'message', 'vehicle']
        widgets = {
            'full_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Tu nombre completo',
                'required': True
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: 358 1234567',
                'required': True
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'tunombre@correo.com'
            }),
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Qué auto te interesa, si tenés usado para entregar, cómo querés pagar…'
            }),
            'vehicle': forms.HiddenInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # El mensaje es opcional en la ficha: si viene vacio se completa en la vista
        self.fields['message'].required = False
