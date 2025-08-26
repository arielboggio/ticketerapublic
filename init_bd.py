#!/usr/bin/env python3
"""
Script para inicializar la base de datos y crear un usuario administrador
"""

import os
import sys
from flask import Flask
from app import create_app, db
from app.models import User, Ticket

def init_database():
    """Inicializa la base de datos y crea las tablas"""
    print("🚀 Inicializando base de datos...")
    
    app = create_app()
    
    with app.app_context():
        # Crear todas las tablas
        try:
            db.create_all()
            print("✅ Tablas de base de datos creadas exitosamente")
        except Exception as e:
            print(f"❌ Error creando tablas: {e}")
            return False
        
        # Verificar si ya existe un usuario administrador
        admin_user = User.query.filter_by(email='admin@tickets.com').first()
        
        if not admin_user:
            # Crear usuario administrador por defecto
            admin_user = User(
                email='admin@tickets.com',
                nombre_completo='Administrador del Sistema',
                is_admin=True
            )
            admin_user.set_password('admin123')  # Cambiar en producción
            
            try:
                db.session.add(admin_user)
                db.session.commit()
                print("✅ Usuario administrador creado:")
                print("   📧 Email: admin@tickets.com")
                print("   🔑 Password: admin123")
                print("   ⚠️  IMPORTANTE: Cambiar la contraseña en producción")
            except Exception as e:
                print(f"❌ Error creando usuario administrador: {e}")
                db.session.rollback()
                return False
        else:
            print("ℹ️  Usuario administrador ya existe")
        
        # Crear usuario de ejemplo si no existe
        example_user = User.query.filter_by(email='usuario@ejemplo.com').first()
        if not example_user:
            example_user = User(
                email='usuario@ejemplo.com',
                nombre_completo='Usuario de Ejemplo',
                is_admin=False
            )
            example_user.set_password('usuario123')
            
            try:
                db.session.add(example_user)
                db.session.commit()
                print("✅ Usuario de ejemplo creado:")
                print("   📧 Email: usuario@ejemplo.com")
                print("   🔑 Password: usuario123")
            except Exception as e:
                print(f"❌ Error creando usuario de ejemplo: {e}")
                db.session.rollback()
        else:
            print("ℹ️  Usuario de ejemplo ya existe")
        
        # Verificar estructura de la base de datos
        try:
            user_count = User.query.count()
            ticket_count = Ticket.query.count()
            print(f"📊 Estado actual de la base de datos:")
            print(f"   👥 Usuarios: {user_count}")
            print(f"   🎫 Tickets: {ticket_count}")
        except Exception as e:
            print(f"❌ Error verificando base de datos: {e}")
            return False
    
    print("🎉 Inicialización completada exitosamente!")
    return True

def create_upload_directory():
    """Crea el directorio de uploads si no existe"""
    from config import Config
    upload_dir = Config.UPLOAD_FOLDER
    
    if not os.path.exists(upload_dir):
        try:
            os.makedirs(upload_dir)
            print(f"✅ Directorio de uploads creado: {upload_dir}")
        except OSError as e:
            print(f"❌ Error creando directorio de uploads: {e}")
            return False
    else:
        print(f"ℹ️  Directorio de uploads ya existe: {upload_dir}")
    
    return True

def main():
    """Función principal"""
    print("=" * 60)
    print("🎫 INICIALIZADOR DEL SISTEMA DE TICKETS")
    print("=" * 60)
    
    # Verificar que estamos en el directorio correcto
    if not os.path.exists('app') or not os.path.exists('config.py'):
        print("❌ Error: Ejecutar este script desde el directorio raíz del proyecto")
        print("   Asegúrate de que existan los archivos 'app/' y 'config.py'")
        sys.exit(1)
    
    # Crear directorio de uploads
    if not create_upload_directory():
        print("❌ Falló la creación del directorio de uploads")
        sys.exit(1)
    
    # Inicializar base de datos
    if not init_database():
        print("❌ Falló la inicialización de la base de datos")
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("🚀 SISTEMA LISTO PARA USAR")
    print("=" * 60)
    print("Para iniciar la aplicación, ejecuta:")
    print("   python run.py")
    print("\nLuego abre tu navegador en:")
    print("   http://127.0.0.1:5000")
    print("=" * 60)

if __name__ == '__main__':
    main()