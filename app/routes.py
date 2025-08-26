from flask import render_template, redirect, url_for, flash, current_app, Blueprint, request, jsonify, send_from_directory
from app import db
from app.models import Ticket, Foto, Archivo, Nota, Observacion, User
from app.forms import TicketForm, LoginForm, RegistrationForm, NotaForm, ObservacionForm
from flask_login import current_user, login_user, logout_user, login_required
import os
from werkzeug.utils import secure_filename
from datetime import datetime
import uuid
from sqlalchemy import or_, and_


bp = Blueprint('main', __name__)

# Extensiones permitidas
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'doc', 'docx', 'xls', 'xlsx', 'zip', 'rar', 'webp', 'bmp'}
ALLOWED_IMAGES = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}

def allowed_file(filename, file_type='all'):
    """Verifica si el archivo tiene una extensión permitida"""
    if not filename or '.' not in filename:
        return False
    
    extension = filename.rsplit('.', 1)[1].lower()
    
    if file_type == 'image':
        return extension in ALLOWED_IMAGES
    else:
        return extension in ALLOWED_EXTENSIONS

def save_uploaded_file(file, prefix=''):
    """Guarda un archivo subido y retorna el nombre seguro"""
    if not file or not file.filename:
        return None
    
    if not allowed_file(file.filename):
        return None
    
    # Generar nombre único para evitar conflictos
    original_filename = secure_filename(file.filename)
    name, ext = os.path.splitext(original_filename)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    unique_filename = f"{prefix}_{timestamp}_{uuid.uuid4().hex[:6]}_{name}{ext}"
    
    try:
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)
        return unique_filename
    except Exception as e:
        print(f"Error guardando archivo: {e}")
        return None

# --- RUTAS DE AUTENTICACIÓN ---
@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user is None or not user.check_password(form.password.data):
            flash('Email o contraseña inválidos', 'danger')
            return redirect(url_for('main.login'))
        login_user(user, remember=form.remember_me.data)
        flash(f'¡Bienvenido/a {user.nombre_completo or user.email}!', 'success')
        return redirect(url_for('main.dashboard'))
    return render_template('login.html', form=form)





@bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Sesión cerrada correctamente', 'info')
    return redirect(url_for('main.login'))




@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(email=form.email.data, nombre_completo=form.nombre_completo.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('¡Registro exitoso! Ya podés iniciar sesión.', 'success')
        return redirect(url_for('main.login'))
    return render_template('register.html', form=form)


# Tu archivo de rutas (.py)

@bp.route('/dashboard')
@login_required
def dashboard():
    # Los contadores para las tarjetas se mantienen igual
    total_asignados = Ticket.query.filter_by(asignado_a_id=current_user.id).filter(Ticket.estado != 'Finalizado').count()
    total_creados = Ticket.query.filter_by(usuario_id=current_user.id).filter(Ticket.estado != 'Finalizado').count()
    urgentes = Ticket.query.filter(
        Ticket.prioridad == '1',
        Ticket.estado != 'Finalizado',
        or_(
            Ticket.asignado_a_id == current_user.id,
            Ticket.usuario_id == current_user.id
        )
    ).count()

    # --- CAMBIO: Se eliminan estas líneas que buscan los tickets, ya no se muestran ---
    # tickets_asignados = Ticket.query.filter_by...
    # tickets_creados = Ticket.query.filter_by...

    return render_template('dashboard.html',
                           total_asignados=total_asignados,
                           total_creados=total_creados,
                           urgentes=urgentes)
                           # --- CAMBIO: Ya no se pasan las listas de tickets ---

@bp.route('/todos-los-tickets')
@login_required
def lista_tickets():
    # 1. Obtenemos el número de página de la URL. Si no viene, es la página 1.
    page = request.args.get('page', 1, type=int)
    
    # Obtenemos todos los parámetros de los filtros desde la URL
    estado = request.args.get('estado', 'todos')
    usuario_filtro = request.args.get('usuario_filtro', 'todos')
    prioridad = request.args.get('prioridad', 'todas')
    buscar = request.args.get('buscar', '')
    mes = request.args.get('mes', 'todos')

    # Iniciamos la consulta base a la base de datos
    query = Ticket.query

    # Aplicamos los filtros uno por uno
    # 1. Filtro por ESTADO
    if estado in ['Iniciado', 'En Proceso', 'Finalizado']:
        query = query.filter_by(estado=estado)
    elif estado == 'pendientes':
        query = query.filter(Ticket.estado != 'Finalizado')

    # 2. Filtro por USUARIO
    if usuario_filtro == 'asignados_a_mi':
        query = query.filter_by(asignado_a_id=current_user.id)
    elif usuario_filtro == 'creados_por_mi':
        query = query.filter_by(usuario_id=current_user.id)
    elif usuario_filtro == 'relacionados_a_mi':
        query = query.filter(or_(
            Ticket.asignado_a_id == current_user.id,
            Ticket.usuario_id == current_user.id
        ))
    elif usuario_filtro.isdigit():
        query = query.filter_by(asignado_a_id=int(usuario_filtro))

    # 3. Filtro por PRIORIDAD
    if prioridad in ['1', '2', '3']:
        query = query.filter_by(prioridad=prioridad)

    # 4. Filtro por MES
    if mes != 'todos' and mes:
        query = query.filter_by(mes_realizacion=mes)

    # 5. Búsqueda por texto en título o descripción
    if buscar:
        query = query.filter(
            or_(
                Ticket.titulo.ilike(f'%{buscar}%'),
                Ticket.descripcion.ilike(f'%{buscar}%')
            )
        )

    # 2. El cambio clave: usamos .paginate() en lugar de .all()
    #    Mantenemos tu ordenamiento original.
    #    per_page=20 significa que mostraremos 20 tickets por página. Puedes cambiar este valor.
    pagination = query.order_by(Ticket.prioridad.asc(), Ticket.fecha_creacion.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    # Los tickets de la página actual se obtienen con .items
    tickets_de_esta_pagina = pagination.items
    
    # Obtenemos datos adicionales para los filtros del formulario
    usuarios = User.query.order_by(User.nombre_completo).all()
    meses = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 
             'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']

    # 3. Renderizamos la plantilla pasando todas las variables necesarias
    return render_template('lista_tickets.html',
                           tickets=tickets_de_esta_pagina, # Pasamos solo los tickets de la página actual
                           pagination=pagination,          # ¡Pasamos el objeto de paginación completo!
                           usuarios=usuarios,
                           estado_actual=estado,
                           usuario_filtro_actual=usuario_filtro,
                           prioridad_actual=prioridad,
                           buscar_actual=buscar,
                           meses=meses,
                           mes_actual=mes)
                           
# TU CÓDIGO ACTUAL, QUE YA ES CORRECTO ✅
#
@bp.route('/ticket/<int:ticket_id>', methods=['GET', 'POST'])
@login_required
def detalle_ticket(ticket_id):
    ticket = Ticket.query.get_or_404(ticket_id)
    nota_form = NotaForm()
    observacion_form = ObservacionForm()
    
    # Esta parte se ejecuta si enviás un formulario de nota/observación
    # desde la misma página. Si los quitaste del HTML, esta parte ya no se usa,
    # pero no hace daño dejarla.
    if nota_form.submit_nota.data and nota_form.validate_on_submit():
        # ... código para agregar nota ...
        return redirect(url_for('main.detalle_ticket', ticket_id=ticket.id))
    
    elif observacion_form.submit_observacion.data and observacion_form.validate_on_submit():
        # ... código para agregar observación ...
        return redirect(url_for('main.detalle_ticket', ticket_id=ticket.id))
    
    # --- ESTA ES LA PARTE IMPORTANTE ---
    # Cuando la página se carga por GET (ya sea la primera vez, o después de una
    # redirección desde "cambiar_estado_ticket"), este código se ejecuta SÍ o SÍ.
    
    # 1. Busca las notas en la base de datos y las ordena.
    notas_ordenadas = ticket.notas.order_by(Nota.fecha_creacion.desc()).all()
    
    # 2. Busca las observaciones en la base de datos y las ordena.
    observaciones_ordenadas = ticket.observaciones.order_by(Observacion.fecha_creacion.desc()).all()
    
    # 3. Pasa esas listas (con los datos actualizados) al template HTML.
    return render_template('detalle_ticket.html', 
                           ticket=ticket, 
                           nota_form=nota_form, 
                           observacion_form=observacion_form,
                           notas=notas_ordenadas,
                           observaciones=observaciones_ordenadas
                          )


@bp.route('/nuevo', methods=['GET', 'POST'])
@login_required
def crear_ticket():
    form = TicketForm()
    if form.validate_on_submit():
        try:
            # Crear el ticket
            ticket = Ticket(
                titulo=form.titulo.data,
                descripcion=form.descripcion.data,
                mes_realizacion=form.mes_realizacion.data,
                prioridad=form.prioridad.data,
                estado=form.estado.data,
                url=form.url.data,
                creador=current_user,
                asignado=form.asignado.data
            )
            
            if ticket.estado == 'Finalizado':
                ticket.fecha_finalizado = datetime.utcnow()
            
            db.session.add(ticket)
            db.session.flush()  # Para obtener el ID del ticket

            # Agregar notas y observaciones iniciales si existen
            if form.notas.data and form.notas.data.strip():
                nota_inicial = Nota(contenido=form.notas.data.strip(), ticket_id=ticket.id)
                db.session.add(nota_inicial)
            
            if form.observaciones.data and form.observaciones.data.strip():
                observacion_inicial = Observacion(contenido=form.observaciones.data.strip(), ticket_id=ticket.id)
                db.session.add(observacion_inicial)

            # Procesar archivos subidos
            archivos_guardados = 0
            fotos_guardadas = 0
            
            # Procesar fotos
            if 'fotos' in request.files:
                fotos = request.files.getlist('fotos')
                for foto in fotos:
                    if foto and foto.filename and foto.filename != '' and allowed_file(foto.filename, 'image'):
                        filename = save_uploaded_file(foto, 'foto')
                        if filename:
                            nueva_foto = Foto(nombre_archivo=filename, ticket_id=ticket.id)
                            db.session.add(nueva_foto)
                            fotos_guardadas += 1
            
            # Procesar archivos
            if 'archivos' in request.files:
                archivos = request.files.getlist('archivos')
                for archivo in archivos:
                    if archivo and archivo.filename and archivo.filename != '' and allowed_file(archivo.filename):
                        filename = save_uploaded_file(archivo, 'arch')
                        if filename:
                            nuevo_archivo = Archivo(nombre_archivo=filename, ticket_id=ticket.id)
                            db.session.add(nuevo_archivo)
                            archivos_guardados += 1

            db.session.commit()
            
            mensaje = f'🎉 ¡Ticket #{ticket.id} creado con éxito!'
            if fotos_guardadas > 0:
                mensaje += f' 📸 {fotos_guardadas} foto(s) guardada(s).'
            if archivos_guardados > 0:
                mensaje += f' 📎 {archivos_guardados} archivo(s) guardado(s).'
            
            flash(mensaje, 'success')
            return redirect(url_for('main.detalle_ticket', ticket_id=ticket.id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'❌ Error al crear el ticket: {str(e)}', 'danger')
            print(f"Error creando ticket: {e}")
    
    return render_template('crear_ticket.html', form=form, titulo_pagina='Crear Nuevo Ticket')




@bp.route('/ticket/<int:ticket_id>/editar', methods=['GET', 'POST'])
@login_required
def editar_ticket(ticket_id):
    ticket = Ticket.query.get_or_404(ticket_id)
    form = TicketForm(obj=ticket)
    
    if form.validate_on_submit():
        try:
            # Actualizar campos básicos del ticket
            ticket.titulo = form.titulo.data
            ticket.mes_realizacion = form.mes_realizacion.data
            ticket.asignado = form.asignado.data
            ticket.prioridad = form.prioridad.data
            ticket.descripcion = form.descripcion.data
            ticket.estado = form.estado.data
            ticket.url = form.url.data

            # Manejar fecha de finalización
            if ticket.estado == 'Finalizado' and not ticket.fecha_finalizado:
                ticket.fecha_finalizado = datetime.utcnow()
            elif ticket.estado != 'Finalizado':
                ticket.fecha_finalizado = None
            
            # CORRECCIÓN: Verificar que los datos sean strings antes de usar strip()
            # Agregar nuevas notas si existen
            notas_data = form.notas.data
            if notas_data and isinstance(notas_data, str) and notas_data.strip():
                nueva_nota = Nota(contenido=notas_data.strip(), ticket_id=ticket.id)
                db.session.add(nueva_nota)
            
            # Agregar nuevas observaciones si existen  
            observaciones_data = form.observaciones.data
            if observaciones_data and isinstance(observaciones_data, str) and observaciones_data.strip():
                nueva_observacion = Observacion(contenido=observaciones_data.strip(), ticket_id=ticket.id)
                db.session.add(nueva_observacion)

            # Procesar nuevos archivos
            archivos_guardados = 0
            fotos_guardadas = 0
            
            # Procesar nuevas fotos
            if 'fotos' in request.files:
                fotos = request.files.getlist('fotos')
                for foto in fotos:
                    if foto and foto.filename and foto.filename != '' and allowed_file(foto.filename, 'image'):
                        filename = save_uploaded_file(foto, 'foto')
                        if filename:
                            nueva_foto = Foto(nombre_archivo=filename, ticket_id=ticket.id)
                            db.session.add(nueva_foto)
                            fotos_guardadas += 1
            
            # Procesar nuevos archivos
            if 'archivos' in request.files:
                archivos = request.files.getlist('archivos')
                for archivo in archivos:
                    if archivo and archivo.filename and archivo.filename != '' and allowed_file(archivo.filename):
                        filename = save_uploaded_file(archivo, 'arch')
                        if filename:
                            nuevo_archivo = Archivo(nombre_archivo=filename, ticket_id=ticket.id)
                            db.session.add(nuevo_archivo)
                            archivos_guardados += 1
            
            db.session.commit()
            
            mensaje = f'✅ ¡Ticket #{ticket.id} actualizado con éxito!'
            if fotos_guardadas > 0:
                mensaje += f' 📸 {fotos_guardadas} foto(s) nueva(s) agregada(s).'
            if archivos_guardados > 0:
                mensaje += f' 📎 {archivos_guardados} archivo(s) nuevo(s) agregado(s).'
            
            flash(mensaje, 'success')
            return redirect(url_for('main.detalle_ticket', ticket_id=ticket.id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'❌ Error al actualizar el ticket: {str(e)}', 'danger')
            print(f"Error actualizando ticket: {e}")
            # DEBUG: Agregar más información del error
            import traceback
            print(f"Traceback completo: {traceback.format_exc()}")
    
    # Limpiar los campos de notas y observaciones para que aparezcan vacíos
    form.notas.data = ""
    form.observaciones.data = ""
    
    return render_template('editar_ticket.html', form=form, titulo_pagina='Editar Ticket', ticket=ticket)





@bp.route('/ticket/<int:ticket_id>/cambiar-estado', methods=['POST'])
@login_required
def cambiar_estado_ticket(ticket_id):
    ticket = Ticket.query.get_or_404(ticket_id)
    nuevo_estado = request.form.get('nuevo_estado')
    
    if nuevo_estado in ['Iniciado', 'En Proceso', 'Finalizado']:
        ticket.estado = nuevo_estado
        if nuevo_estado == 'Finalizado':
            ticket.fecha_finalizado = datetime.utcnow()
        else:
            ticket.fecha_finalizado = None
        
        db.session.commit()
        flash(f'🔄 Estado cambiado a: {nuevo_estado}', 'success')
    else:
        flash('❌ Estado inválido', 'danger')
    
    return redirect(url_for('main.detalle_ticket', ticket_id=ticket_id))




@bp.route('/ticket/<int:ticket_id>/borrar', methods=['POST'])
@login_required
def borrar_ticket(ticket_id):
    ticket = Ticket.query.get_or_404(ticket_id)
    
    try:
        # Borrar archivos físicos
        for foto in ticket.fotos:
            try:
                os.remove(os.path.join(current_app.config['UPLOAD_FOLDER'], foto.nombre_archivo))
            except OSError:
                pass
        
        for archivo in ticket.archivos:
            try:
                os.remove(os.path.join(current_app.config['UPLOAD_FOLDER'], archivo.nombre_archivo))
            except OSError:
                pass
        
        db.session.delete(ticket)
        db.session.commit()
        flash('🗑️ El ticket ha sido eliminado exitosamente', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash('❌ Error al eliminar el ticket', 'danger')
        print(f"Error borrando ticket: {e}")
    
    return redirect(url_for('main.dashboard'))




@bp.route('/foto/<int:foto_id>/borrar', methods=['POST'])
@login_required
def borrar_foto(foto_id):
    foto = Foto.query.get_or_404(foto_id)
    ticket_id = foto.ticket_id
    
    try:
        # Borrar archivo físico
        try:
            os.remove(os.path.join(current_app.config['UPLOAD_FOLDER'], foto.nombre_archivo))
        except OSError:
            pass
        
        db.session.delete(foto)
        db.session.commit()
        flash('🗑️ Foto eliminada exitosamente', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash('❌ Error al eliminar la foto', 'danger')
        print(f"Error borrando foto: {e}")
    
    return redirect(url_for('main.editar_ticket', ticket_id=ticket_id))




@bp.route('/archivo/<int:archivo_id>/borrar', methods=['POST'])
@login_required
def borrar_archivo(archivo_id):
    archivo = Archivo.query.get_or_404(archivo_id)
    ticket_id = archivo.ticket_id
    
    try:
        # Borrar archivo físico
        try:
            os.remove(os.path.join(current_app.config['UPLOAD_FOLDER'], archivo.nombre_archivo))
        except OSError:
            pass
        
        db.session.delete(archivo)
        db.session.commit()
        flash('🗑️ Archivo eliminado exitosamente', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash('❌ Error al eliminar el archivo', 'danger')
        print(f"Error borrando archivo: {e}")
    
    return redirect(url_for('main.editar_ticket', ticket_id=ticket_id))



# Servir archivos subidos
@bp.route('/uploads/<filename>')
@login_required
def uploaded_file(filename):
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)

# API para subir fotos desde móvil
@bp.route('/api/subir-foto/<int:ticket_id>', methods=['POST'])
@login_required
def api_subir_foto(ticket_id):
    ticket = Ticket.query.get_or_404(ticket_id)
    
    if 'foto' not in request.files:
        return jsonify({'error': 'No se envió archivo'}), 400
    
    file = request.files['foto']
    if file.filename == '':
        return jsonify({'error': 'Archivo vacío'}), 400
    
    if file and allowed_file(file.filename, 'image'):
        filename = save_uploaded_file(file, 'foto')
        if filename:
            nueva_foto = Foto(nombre_archivo=filename, ticket_id=ticket.id)
            db.session.add(nueva_foto)
            db.session.commit()
            return jsonify({
                'success': True, 
                'filename': filename,
                'url': url_for('main.uploaded_file', filename=filename)
            })
    
    return jsonify({'error': 'Error al guardar archivo'}), 500
