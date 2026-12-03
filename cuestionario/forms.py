from django import forms


class CrearSesionForm(forms.Form):
    participante1 = forms.CharField(label='Tu nombre', max_length=100)
    participante2 = forms.CharField(label='Nombre de la otra persona', max_length=100)
