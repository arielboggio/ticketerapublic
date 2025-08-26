from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SelectField, SubmitField, PasswordField, BooleanField
# Se importa el validador DataRequired, que ya estabas usando
from wtforms.validators import DataRequired, URL, Optional, Email, EqualTo, ValidationError
from wtforms_sqlalchemy.fields import QuerySelectField
from app.models import User

def user_query():
    return User.query.order_by(User.nombre_completo)

class TicketForm(FlaskForm):
    titulo = StringField('Título', validators=[DataRequired(message="El título es obligatorio.")])
    
    # --- CAMBIO 1: Se añade el validador para hacerlo obligatorio ---
    mes_realizacion = SelectField('Mes a Realizar', choices=[
        ('', '-- Seleccionar Mes --'), ('Enero', 'Enero'), ('Febrero', 'Febrero'), ('Marzo', 'Marzo'), 
        ('Abril', 'Abril'), ('Mayo', 'Mayo'), ('Junio', 'Junio'), ('Julio', 'Julio'), 
        ('Agosto', 'Agosto'), ('Septiembre', 'Septiembre'), ('Octubre', 'Octubre'), 
        ('Noviembre', 'Noviembre'), ('Diciembre', 'Diciembre')
    ], validators=[DataRequired(message="Por favor, seleccioná un mes.")]) # <-- ✨ LÍNEA MODIFICADA
    
    # --- CAMBIO 2: Se hace obligatorio cambiando 'allow_blank' y añadiendo el validador ---
    asignado = QuerySelectField(
        'Asignado a', 
        query_factory=user_query, 
        get_label='nombre_completo', 
        allow_blank=True,  # <-- ✨ ESTE ES EL CAMBIO CLAVE
        blank_text='-- Seleccionar Usuario --',
        validators=[DataRequired(message="Tenés que asignar el ticket a alguien.")] # <-- ✨ LÍNEA MODIFICADA
    )

    prioridad = SelectField('Prioridad', choices=[
        ('3', '3 - Este Mes'), ('2', '2 - Esta Semana'), ('1', '1 - Urgente')
    ], default='3')
    estado = SelectField('Estado', choices=[
        ('Iniciado', 'Iniciado'), ('En Proceso', 'En Proceso'), ('Finalizado', 'Finalizado')
    ], default='Iniciado')
    descripcion = TextAreaField('Descripción', validators=[DataRequired(message="La descripción es obligatoria.")])
    notas = TextAreaField('Notas Iniciales')
    observaciones = TextAreaField('Observaciones Iniciales')
    url = StringField('Acceso URL', validators=[Optional(), URL(message="Ingrese una URL válida.")])
    submit = SubmitField('Guardar Ticket')

class NotaForm(FlaskForm):
    contenido = TextAreaField('Nueva Nota', validators=[DataRequired()])
    submit_nota = SubmitField('Agregar Nota')

class ObservacionForm(FlaskForm):
    contenido = TextAreaField('Nueva Observación', validators=[DataRequired()])
    submit_observacion = SubmitField('Agregar Observación')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Contraseña', validators=[DataRequired()])
    remember_me = BooleanField('Recordarme')
    submit = SubmitField('Iniciar Sesión')

class RegistrationForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    nombre_completo = StringField('Nombre Completo', validators=[DataRequired()])
    password = PasswordField('Contraseña', validators=[DataRequired()])
    password2 = PasswordField(
        'Repetir Contraseña', 
        validators=[DataRequired(), EqualTo('password', message='Las contraseñas deben coincidir.')]
    )
    submit = SubmitField('Registrarse')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user is not None:
            raise ValidationError('Ese email ya está registrado.')