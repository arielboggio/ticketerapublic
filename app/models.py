from app import db
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), index=True, unique=True, nullable=False)
    nombre_completo = db.Column(db.String(120), nullable=True)
    password_hash = db.Column(db.String(256))
    is_admin = db.Column(db.Boolean, default=False)
    tickets_creados = db.relationship('Ticket', foreign_keys='Ticket.usuario_id', backref='creador', lazy='dynamic')
    tickets_asignados = db.relationship('Ticket', foreign_keys='Ticket.asignado_a_id', backref='asignado', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    def __repr__(self):
        return f'<User {self.nombre_completo or self.email}>'

class Ticket(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(200), nullable=False)
    mes_realizacion = db.Column(db.String(50))
    prioridad = db.Column(db.String(20), nullable=False, default='3')
    descripcion = db.Column(db.Text, nullable=False)
    estado = db.Column(db.String(20), nullable=False, default='Iniciado')
    fecha_creacion = db.Column(db.DateTime, index=True, default=datetime.utcnow)
    fecha_finalizado = db.Column(db.DateTime, nullable=True)
    url = db.Column(db.String(500), nullable=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    asignado_a_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    notas = db.relationship('Nota', backref='ticket', lazy='dynamic', cascade="all, delete-orphan")
    observaciones = db.relationship('Observacion', backref='ticket', lazy='dynamic', cascade="all, delete-orphan")
    fotos = db.relationship('Foto', backref='ticket', lazy='dynamic', cascade="all, delete-orphan")
    archivos = db.relationship('Archivo', backref='ticket', lazy='dynamic', cascade="all, delete-orphan")

class Nota(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    contenido = db.Column(db.Text, nullable=False)
    fecha_creacion = db.Column(db.DateTime, index=True, default=datetime.utcnow)
    ticket_id = db.Column(db.Integer, db.ForeignKey('ticket.id'), nullable=False)

class Observacion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    contenido = db.Column(db.Text, nullable=False)
    fecha_creacion = db.Column(db.DateTime, index=True, default=datetime.utcnow)
    ticket_id = db.Column(db.Integer, db.ForeignKey('ticket.id'), nullable=False)

class Foto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre_archivo = db.Column(db.String(100), nullable=False)
    ticket_id = db.Column(db.Integer, db.ForeignKey('ticket.id'), nullable=False)

class Archivo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre_archivo = db.Column(db.String(100), nullable=False)
    ticket_id = db.Column(db.Integer, db.ForeignKey('ticket.id'), nullable=False)