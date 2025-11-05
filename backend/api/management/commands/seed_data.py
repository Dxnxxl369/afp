# management/commands/seed_data.py
import uuid
from django.core.management.base import BaseCommand
from django.db import transaction
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from api.models import (
    Empresa, Empleado, Departamento, Cargo, Roles, Permisos,
    CategoriaActivo, Estado, Ubicacion, Proveedor, ActivoFijo, Presupuesto,
    Suscripcion, Mantenimiento, Notificacion, Log  # <-- [NUEVO] Importar
)

# --- CONTRASEÑA ACTUALIZADA ---
PASSWORD = "empresa123"

class Command(BaseCommand):
    help = 'Limpia y puebla la base de datos con datos de ejemplo para 3 empresas y sus suscripciones'

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.WARNING('Limpiando la base de datos "default" (af_saas)...'))
        
        # Limpiar modelos en orden inverso de dependencias
        try:
            Mantenimiento.objects.all().delete()
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'  WARN: No se pudo borrar Mantenimiento: {e}'))

        try:
            ActivoFijo.objects.all().delete()
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'  WARN: No se pudo borrar ActivoFijo: {e}'))

        try:
            Presupuesto.objects.all().delete()
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'  WARN: No se pudo borrar Presupuesto: {e}'))

        try:
            Notificacion.objects.all().delete()
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'  WARN: No se pudo borrar Notificacion: {e}'))

        try:
            Suscripcion.objects.all().delete() # <-- [NUEVO]
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'  WARN: No se pudo borrar Suscripcion: {e}'))

        try:
            Empleado.objects.all().delete()
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'  WARN: No se pudo borrar Empleado: {e}'))

        try:
            # Tomamos los IDs de los usuarios a borrar para primero limpiar
            # explícitamente la tabla de logs en la BD `log_saas` y luego
            # borrar los usuarios en la BD `default`.
            users_qs = User.objects.all().exclude(is_superuser=True)
            user_ids = list(users_qs.values_list('id', flat=True))
            if user_ids:
                try:
                    # Actualizar explícitamente en la BD de logs para evitar
                    # que Django intente ejecutar un UPDATE sobre la BD por
                    # defecto cuando haga la eliminación masiva.
                    Log.objects.using('log_saas').filter(usuario_id__in=user_ids).update(usuario=None)
                except Exception as e_update:
                    self.stdout.write(self.style.WARNING(f'  WARN: No se pudo limpiar Log en log_saas antes de borrar users: {e_update}'))
            # Finalmente borrar los usuarios en la BD por defecto.
            # Hacemos borrado por instancia (no masivo) para que se
            # disparen las señales `pre_delete` / `post_delete` y nuestro
            # receptor pueda limpiar la BD de logs en `log_saas`.
            for u in users_qs:
                try:
                    u.delete()
                except Exception as e_del:
                    self.stdout.write(self.style.WARNING(f'  WARN: No se pudo borrar user {u.username}: {e_del}'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'  WARN: No se pudo borrar Users (non-superuser): {e}'))

        try:
            Roles.objects.all().delete()
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'  WARN: No se pudo borrar Roles: {e}'))
        # Permisos NO se borra, se gestiona con 'create_permissions'
        Proveedor.objects.all().delete()
        Ubicacion.objects.all().delete()
        Estado.objects.all().delete()
        CategoriaActivo.objects.all().delete()
        Cargo.objects.all().delete()
        Departamento.objects.all().delete()
        Empresa.objects.all().delete()
        
        self.stdout.write(self.style.SUCCESS('Base de datos "default" limpia.'))
        self.stdout.write(self.style.WARNING('Creando nuevos datos...'))

        # --- Obtener todos los permisos relevantes ---
        # (Asegúrate de haber corrido 'create_permissions' primero)
        all_view_permissions = Permisos.objects.filter(nombre__startswith='view_')
        all_manage_permissions = Permisos.objects.filter(nombre__startswith='manage_')
        all_export_permissions = Permisos.objects.filter(nombre__startswith='export_')
        all_assign_permissions = Permisos.objects.filter(nombre__startswith='assign_')

        # --- EMPRESA 1: Innovatech Solutions (Plan Básico) ---
        empresa1 = Empresa.objects.create(nombre='Innovatech Solutions', nit='123456001')
        self.stdout.write(f'Creada Empresa: {empresa1.nombre}')
        
        # [NUEVO] Crear Suscripción Básica
        Suscripcion.objects.create(
            empresa=empresa1, plan='basico', estado='activa',
            fecha_fin=timezone.now() + timedelta(days=365),
            max_usuarios=5, max_activos=50
        )
        
        admin1_user = self.crear_usuario('admin_innovatech', 'Ana', 'Gomez', 'ana@innovatech.com')
        admin1_emp = self.crear_empleado(admin1_user, empresa1, '1111111', 'Gomez', 'Perez', 3000)

        rol_admin1 = Roles.objects.create(empresa=empresa1, nombre='Admin')
        # Asignar todos los permisos al Admin
        rol_admin1.permisos.add(*all_view_permissions, *all_manage_permissions, *all_export_permissions, *all_assign_permissions)
        admin1_emp.roles.add(rol_admin1)

        # Crear rol Finanzas y Jefe con permisos más específicos
        rol_finanzas1 = Roles.objects.create(empresa=empresa1, nombre='Finanzas')
        fin_perms = Permisos.objects.filter(nombre__in=['approve_solicitud', 'view_presupuesto', 'manage_presupuesto', 'view_facturaproveedor', 'manage_facturaproveedor', 'export_facturas'])
        rol_finanzas1.permisos.add(*fin_perms)

        rol_jefe1 = Roles.objects.create(empresa=empresa1, nombre='Jefe')
        jefe_perms = Permisos.objects.filter(nombre__in=['view_presupuesto', 'view_activofijo', 'view_departamento', 'view_empleado'])
        rol_jefe1.permisos.add(*jefe_perms)

        dep1_inno = Departamento.objects.create(empresa=empresa1, nombre='TI')
        cat1_inno = CategoriaActivo.objects.create(empresa=empresa1, nombre='Laptops')
        est1_inno = Estado.objects.create(empresa=empresa1, nombre='Nuevo')
        ubi1_inno = Ubicacion.objects.create(empresa=empresa1, nombre='Piso 3 - Oficina TI')

        ActivoFijo.objects.create(
            empresa=empresa1, nombre='Laptop Dell XPS 15', codigo_interno='INNO-LT-001',
            fecha_adquisicion='2025-01-10', valor_actual=1500, vida_util=3,
            categoria=cat1_inno, estado=est1_inno, ubicacion=ubi1_inno
        )

        # --- EMPRESA 2: Constructora Andina (Plan Profesional) ---
        empresa2 = Empresa.objects.create(nombre='Constructora Andina', nit='789012002')
        self.stdout.write(f'Creada Empresa: {empresa2.nombre}')

        # [NUEVO] Crear Suscripción Profesional
        Suscripcion.objects.create(
            empresa=empresa2, plan='profesional', estado='activa',
            fecha_fin=timezone.now() + timedelta(days=365),
            max_usuarios=20, max_activos=200
        )

        admin2_user = self.crear_usuario('admin_andina', 'Carlos', 'Vega', 'carlos@andina.com')
        admin2_emp = self.crear_empleado(admin2_user, empresa2, '2222222', 'Vega', 'Lopez', 3500)

        rol_admin2 = Roles.objects.create(empresa=empresa2, nombre='Admin')
        rol_admin2.permisos.add(*all_view_permissions, *all_manage_permissions, *all_export_permissions, *all_assign_permissions)
        admin2_emp.roles.add(rol_admin2)
        rol_finanzas2 = Roles.objects.create(empresa=empresa2, nombre='Finanzas')
        rol_finanzas2.permisos.add(*Permisos.objects.filter(nombre__in=['approve_solicitud','view_presupuesto','manage_presupuesto','view_facturaproveedor','manage_facturaproveedor','export_facturas']))
        rol_jefe2 = Roles.objects.create(empresa=empresa2, nombre='Jefe')
        rol_jefe2.permisos.add(*Permisos.objects.filter(nombre__in=['view_presupuesto','view_activofijo','view_departamento']))

        cat1_andi = CategoriaActivo.objects.create(empresa=empresa2, nombre='Maquinaria Pesada')
        est1_andi = Estado.objects.create(empresa=empresa2, nombre='En Uso')
        ubi1_andi = Ubicacion.objects.create(empresa=empresa2, nombre='Almacén Central')

        ActivoFijo.objects.create(
            empresa=empresa2, nombre='Excavadora CAT 320', codigo_interno='ANDI-MP-001',
            fecha_adquisicion='2024-05-20', valor_actual=80000, vida_util=10,
            categoria=cat1_andi, estado=est1_andi, ubicacion=ubi1_andi
        )

        # --- EMPRESA 3: Café del Valle (Plan Empresarial) ---
        empresa3 = Empresa.objects.create(nombre='Café del Valle', nit='333444003')
        self.stdout.write(f'Creada Empresa: {empresa3.nombre}')

        # [NUEVO] Crear Suscripción Empresarial
        Suscripcion.objects.create(
            empresa=empresa3, plan='empresarial', estado='activa',
            fecha_fin=timezone.now() + timedelta(days=365),
            max_usuarios=9999, max_activos=99999  # "Ilimitado"
        )

        admin3_user = self.crear_usuario('admin_cafe', 'Lucia', 'Mendez', 'lucia@cafevalle.com')
        admin3_emp = self.crear_empleado(admin3_user, empresa3, '3333333', 'Mendez', 'Rios', 2800)

        rol_admin3 = Roles.objects.create(empresa=empresa3, nombre='Admin')
        rol_admin3.permisos.add(*all_view_permissions, *all_manage_permissions, *all_export_permissions, *all_assign_permissions)
        admin3_emp.roles.add(rol_admin3)
        rol_finanzas3 = Roles.objects.create(empresa=empresa3, nombre='Finanzas')
        rol_finanzas3.permisos.add(*Permisos.objects.filter(nombre__in=['approve_solicitud','view_presupuesto','manage_presupuesto','view_facturaproveedor','manage_facturaproveedor','export_facturas']))
        rol_jefe3 = Roles.objects.create(empresa=empresa3, nombre='Jefe')
        rol_jefe3.permisos.add(*Permisos.objects.filter(nombre__in=['view_presupuesto','view_activofijo','view_departamento']))

        cat1_cafe = CategoriaActivo.objects.create(empresa=empresa3, nombre='Equipo de Tostado')
        est1_cafe = Estado.objects.create(empresa=empresa3, nombre='Mantenimiento')
        ubi1_cafe = Ubicacion.objects.create(empresa=empresa3, nombre='Planta de Procesamiento')

        ActivoFijo.objects.create(
            empresa=empresa3, nombre='Tostadora Probat 25kg', codigo_interno='CAFE-TOST-001',
            fecha_adquisicion='2023-11-01', valor_actual=25000, vida_util=15,
            categoria=cat1_cafe, estado=est1_cafe, ubicacion=ubi1_cafe
        )

        self.stdout.write(self.style.SUCCESS('¡Datos de ejemplo y suscripciones creados!'))
        self.stdout.write(self.style.NOTICE(f'--- Usuarios Admin Creados (Pass: {PASSWORD}) ---'))
        self.stdout.write(f'admin_innovatech (Plan Básico)')
        self.stdout.write(f'admin_andina (Plan Profesional)')
        self.stdout.write(f'admin_cafe (Plan Empresarial)')

    def crear_usuario(self, username, first_name, last_name, email):
        # Usar get_or_create para evitar errores por duplicados si ya existen usuarios
        user, created = User.objects.get_or_create(username=username, defaults={
            'first_name': first_name,
            'last_name': last_name,
            'email': email,
            'is_active': True,
        })
        if not created:
            # Actualizar datos mínimos y forzar contraseña conocida para testing
            user.first_name = first_name
            user.last_name = last_name
            user.email = email
            user.is_active = True
            user.set_password(PASSWORD)
            user.save()
        else:
            # Si se creó nuevo, setear contraseña
            user.set_password(PASSWORD)
            user.save()
        return user

    def crear_empleado(self, user, empresa, ci, ap_p, ap_m, sueldo):
        # Evitar duplicados de Empleado (por username) usando get_or_create
        empleado, created = Empleado.objects.get_or_create(usuario=user, defaults={
            'empresa': empresa,
            'ci': ci,
            'apellido_p': ap_p,
            'apellido_m': ap_m,
            'sueldo': sueldo
        })
        if not created:
            empleado.empresa = empresa
            empleado.ci = ci
            empleado.apellido_p = ap_p
            empleado.apellido_m = ap_m
            empleado.sueldo = sueldo
            empleado.save()
        return empleado