# api/serializers.py

# --- Django & DRF imports ---
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone
from datetime import timedelta

# --- Local imports ---
from .permissions import check_permission, HasPermission
from .models import (
    # Base models
    Empresa, Permisos, Roles, Log,
    # Organization models  
    Cargo, Departamento, Empleado,
    # Asset management models
    ActivoFijo, CategoriaActivo, Estado, Ubicacion,
    # Procurement models
    Proveedor, EjercicioFiscal, Presupuesto, 
    SolicitudCompra, ItemSolicitud, OrdenDeCompra, 
    ItemOrdenCompra, FacturaProveedor,
    # Additional feature models
    Suscripcion, Mantenimiento, Notificacion, RevalorizacionActivo
)

# ============================================================================
# Base Serializers (no dependencies)
# ============================================================================

# ============================================================================
# Base Serializers (no dependencies)
# ============================================================================

class EmpresaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Empresa
        fields = ['id', 'nombre', 'nit']

class PermisosSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permisos
        fields = '__all__'

class UsuarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'email']

# ============================================================================
# Authentication Serializers
# ============================================================================

class MyTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        try:
            empleado = user.empleado
            token['username'] = user.username
            token['email'] = user.email
            token['nombre_completo'] = f"{user.first_name} {empleado.apellido_p}"
            token['empresa_id'] = str(empleado.empresa.id)
            token['empresa_nombre'] = empleado.empresa.nombre
            token['roles'] = [rol.nombre for rol in empleado.roles.all()]             
            token['is_admin'] = user.is_staff 
            token['empleado_id'] = str(empleado.id) # <-- ID del Empleado
            token['theme_preference'] = empleado.theme_preference
            token['theme_custom_color'] = empleado.theme_custom_color
            token['theme_glow_enabled'] = empleado.theme_glow_enabled
        except Empleado.DoesNotExist:
            token['username'] = user.username
            token['email'] = user.email
            token['nombre_completo'] = user.username
            token['empresa_id'] = None
            token['empresa_nombre'] = None
            token['roles'] = []
            token['is_admin'] = user.is_staff
            token['empleado_id'] = None
            token['theme_preference'] = None
            token['theme_custom_color'] = None
            token['theme_glow_enabled'] = None
        return token

class UsuarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'email']

# ============================================================================
# Organization Serializers
# ============================================================================

class CargoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cargo
        fields = '__all__'
        read_only_fields = ('empresa',)

class DepartamentoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Departamento
        fields = '__all__'
        read_only_fields = ('empresa',)

class RolesSerializer(serializers.ModelSerializer):
    class Meta:
        model = Roles
        fields = '__all__'
        read_only_fields = ('empresa',)
        
class EmpleadoSerializer(serializers.ModelSerializer): # <-- [EDITADO]
    usuario = UsuarioSerializer(read_only=True)
    username = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True, style={'input_type': 'password'}, required=False) # No requerido al editar
    first_name = serializers.CharField(write_only=True)
    email = serializers.EmailField(write_only=True)
    
    roles = serializers.PrimaryKeyRelatedField(
        queryset=Roles.objects.all(), 
        many=True, 
        #write_only=True, 
        required=False
    )
    
    # --- [NUEVO] Campo de foto ---
    # DRF maneja ImageField (y FileField) automáticamente
    # Aceptará un archivo subido (multipart/form-data)
    foto_perfil = serializers.ImageField(required=False, allow_null=True)

    class Meta:
        model = Empleado
        fields = [
            'id', 'usuario', 'ci', 'apellido_p', 'apellido_m', 
            'direccion', 'telefono', 'sueldo', 'cargo', 
            'departamento', 'empresa', 'foto_perfil', # <-- Añadido
            # Campos write_only
            'theme_preference', 'theme_custom_color', 'theme_glow_enabled',
            'username', 'password', 'first_name', 'email', 'roles', 
            # Campos read_only
            'cargo_nombre', 'departamento_nombre', 'roles_asignados' 
        ]      
        read_only_fields = ('empresa', 'usuario', 'cargo_nombre', 'departamento_nombre', 'roles_asignados')
        extra_kwargs = {
            'cargo': {'required': False, 'allow_null': True}, # <-- 'write_only: True' ELIMINADO
            'departamento': {'required': False, 'allow_null': True}, # <-- 'write_only: True' ELIMINADO
        }

    cargo_nombre = serializers.CharField(source='cargo.nombre', read_only=True, allow_null=True)
    departamento_nombre = serializers.CharField(source='departamento.nombre', read_only=True, allow_null=True)
    roles_asignados = RolesSerializer(source='roles', many=True, read_only=True)

    def create(self, validated_data):
        # ... (Tu método create está bien) ...
        # (Asegúrate de que 'foto_perfil' se pase en validated_data)
        username = validated_data.pop('username')
        password = validated_data.pop('password')
        first_name = validated_data.pop('first_name')
        email = validated_data.pop('email')
        roles_data = validated_data.pop('roles', [])
        
        user = User.objects.create_user(
            username=username, password=password, first_name=first_name,
            email=email, last_name=validated_data.get('apellido_p', ''),
            is_active=True
        )
        
        # 'foto_perfil' y el resto de campos están en validated_data
        empleado = Empleado.objects.create(usuario=user, **validated_data) 
        if roles_data:
            empleado.roles.set(roles_data)
        return empleado

    def update(self, instance, validated_data):
        # Manejar la actualización de campos de User si se proporcionan
        # (Tu EmpleadoForm.jsx los deshabilita, lo cual está bien,
        # pero esto es por si quieres añadir "editar perfil" luego)
        
        # No se puede cambiar el username, pero sí otros datos
        user = instance.usuario
        user.first_name = validated_data.get('first_name', user.first_name)
        user.email = validated_data.get('email', user.email)
        user.last_name = validated_data.get('apellido_p', user.last_name)
        
        # Cambiar contraseña solo si se proporciona una nueva
        password = validated_data.pop('password', None)
        if password:
            user.set_password(password)
        user.save()
        
        # Manejar roles
        if 'roles' in validated_data:
            roles_data = validated_data.pop('roles')
            instance.roles.set(roles_data)
            
        # Actualizar el resto de campos del empleado
        return super().update(instance, validated_data)

class EmpleadoSimpleSerializer(serializers.ModelSerializer):
    # Anidamos info básica del usuario
    usuario = UsuarioSerializer(read_only=True)
    class Meta:
        model = Empleado
        fields = ['id', 'usuario', 'apellido_p', 'apellido_m']

# ============================================================================
# Asset Management Serializers
# ============================================================================

class ActivoFijoSerializer(serializers.ModelSerializer):
    foto_activo = serializers.ImageField(required=False, allow_null=True)
    qr_code = serializers.ImageField(read_only=True)
    # Escribir por id del item_oc si se necesita vincular al crear
    item_orden_compra_id = serializers.PrimaryKeyRelatedField(
        queryset=ItemOrdenCompra.objects.all(), source='item_orden_compra', write_only=True, required=False, allow_null=True
    )
    item_orden_compra = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = ActivoFijo
        fields = '__all__'
        read_only_fields = ('empresa', 'qr_code')

    def get_item_orden_compra(self, obj):
        if obj.item_orden_compra:
            return {'id': str(obj.item_orden_compra.id), 'descripcion': obj.item_orden_compra.descripcion}
        return None

class PresupuestoSerializer(serializers.ModelSerializer):
    departamento = DepartamentoSerializer(read_only=True)
    departamento_id = serializers.PrimaryKeyRelatedField(
        queryset=Departamento.objects.all(), source='departamento', write_only=True
    )
    ejercicio_fiscal = serializers.PrimaryKeyRelatedField(read_only=True)
    ejercicio_fiscal_id = serializers.PrimaryKeyRelatedField(
        queryset=EjercicioFiscal.objects.all(), source='ejercicio_fiscal', write_only=True
    )
    monto_disponible = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Presupuesto
        fields = [
            'id', 'descripcion', 'empresa', 'departamento', 'departamento_id',
            'ejercicio_fiscal', 'ejercicio_fiscal_id', 'monto_aprobado', 'monto_comprometido', 'monto_gastado', 'monto_disponible'
        ]
        read_only_fields = ('empresa', 'departamento', 'ejercicio_fiscal', 'monto_comprometido', 'monto_gastado', 'monto_disponible')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        try:
            self.fields['ejercicio_fiscal_id'].queryset = EjercicioFiscal.objects.all()
        except Exception:
            self.fields['ejercicio_fiscal_id'].queryset = EjercicioFiscal.objects.none()

    def get_monto_disponible(self, obj):
        return obj.monto_disponible


# ============================================================================
# Procurement Serializers
# ============================================================================
class EjercicioFiscalSerializer(serializers.ModelSerializer):
    class Meta:
        model = EjercicioFiscal
        fields = ['id', 'ano', 'estado', 'empresa']
        read_only_fields = ('empresa',)


class ItemSolicitudSerializer(serializers.ModelSerializer):
    class Meta:
        model = ItemSolicitud
        fields = ['id', 'descripcion', 'cantidad', 'precio_unitario_estimado']


class SolicitudCompraWriteSerializer(serializers.ModelSerializer):
    items = ItemSolicitudSerializer(many=True)

    class Meta:
        model = SolicitudCompra
        fields = ['id', 'solicitante', 'departamento', 'presupuesto_afectado', 'justificacion', 'items']

    def create(self, validated_data):
        items_data = validated_data.pop('items', [])
        solicitud = SolicitudCompra.objects.create(**validated_data)
        for item in items_data:
            ItemSolicitud.objects.create(solicitud_compra=solicitud, empresa=solicitud.empresa, **item)
        # actualizar total via signal
        return solicitud


class SolicitudCompraReadSerializer(serializers.ModelSerializer):
    items = ItemSolicitudSerializer(many=True, read_only=True)
    solicitante = EmpleadoSimpleSerializer(read_only=True)
    departamento = DepartamentoSerializer(read_only=True)

    class Meta:
        model = SolicitudCompra
        fields = ['id', 'solicitante', 'departamento', 'presupuesto_afectado', 'fecha_solicitud', 'justificacion', 'estado', 'total_estimado', 'items']


class ItemOrdenCompraSerializer(serializers.ModelSerializer):
    class Meta:
        model = ItemOrdenCompra
        fields = ['id', 'descripcion', 'cantidad_pedida', 'precio_unitario_real', 'cantidad_recibida', 'item_solicitud']


class OrdenDeCompraWriteSerializer(serializers.ModelSerializer):
    items = ItemOrdenCompraSerializer(many=True)
    solicitudes_asociadas = serializers.PrimaryKeyRelatedField(queryset=SolicitudCompra.objects.all(), many=True)

    class Meta:
        model = OrdenDeCompra
        fields = ['id', 'proveedor', 'solicitudes_asociadas', 'fecha_entrega_esperada', 'items']

    def create(self, validated_data):
        items_data = validated_data.pop('items', [])
        solicitudes = validated_data.pop('solicitudes_asociadas', [])
        orden = OrdenDeCompra.objects.create(**validated_data)
        orden.solicitudes_asociadas.set(solicitudes)
        for item in items_data:
            ItemOrdenCompra.objects.create(orden_compra=orden, empresa=orden.empresa, **item)
        return orden


class OrdenDeCompraReadSerializer(serializers.ModelSerializer):
    items = ItemOrdenCompraSerializer(many=True, read_only=True)
    # Proveedor serializer (definido aquí para evitar problemas de ordering)
    class ProveedorInlineSerializer(serializers.ModelSerializer):
        class Meta:
            model = Proveedor
            fields = ['id', 'nombre', 'nit', 'email']
            read_only_fields = ['id', 'nombre']
    proveedor = ProveedorInlineSerializer(read_only=True)
    solicitudes_asociadas = SolicitudCompraReadSerializer(many=True, read_only=True)

    class Meta:
        model = OrdenDeCompra
        fields = ['id', 'proveedor', 'solicitudes_asociadas', 'fecha_emision', 'fecha_entrega_esperada', 'estado', 'total_real', 'items']


class FacturaProveedorSerializer(serializers.ModelSerializer):
    class Meta:
        model = FacturaProveedor
        fields = ['id', 'orden_de_compra', 'proveedor', 'numero_factura', 'fecha_factura', 'fecha_vencimiento', 'monto_total', 'monto_impuestos', 'estado', 'archivo_pdf']
        read_only_fields = ('empresa',)
        


class CategoriaActivoSerializer(serializers.ModelSerializer):
    class Meta:
        model = CategoriaActivo
        fields = '__all__'
        read_only_fields = ('empresa',)

class EstadoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Estado
        fields = '__all__'
        read_only_fields = ('empresa',)

class UbicacionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ubicacion
        fields = '__all__'
        read_only_fields = ('empresa',)

class ProveedorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Proveedor
        fields = '__all__'
        read_only_fields = ('empresa',)

class PermisosSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permisos
        fields = '__all__'

# ============================================================================
# Registration Serializers
# ============================================================================

class RegisterEmpresaSerializer(serializers.Serializer):
    # (Campos existentes)
    empresa_nombre = serializers.CharField(max_length=100)
    empresa_nit = serializers.CharField(max_length=20)
    admin_username = serializers.CharField(max_length=100)
    admin_password = serializers.CharField(write_only=True, style={'input_type': 'password'})
    admin_first_name = serializers.CharField(max_length=100)
    admin_email = serializers.EmailField()
    admin_ci = serializers.CharField(max_length=20)
    admin_apellido_p = serializers.CharField(max_length=100)
    admin_apellido_m = serializers.CharField(max_length=100)
    card_number = serializers.CharField(write_only=True)
    card_expiry = serializers.CharField(write_only=True)
    card_cvc = serializers.CharField(write_only=True)
    plan = serializers.ChoiceField(choices=Suscripcion.PLAN_CHOICES, write_only=True)    

    # ... (Tus métodos validate_... están perfectos) ...
    def validate_empresa_nombre(self, value):
        if Empresa.objects.filter(nombre__iexact=value).exists():
            raise serializers.ValidationError("Ya existe una empresa con este nombre.")
        return value
        
    def validate_empresa_nit(self, value):
        if Empresa.objects.filter(nit__iexact=value).exists():
            raise serializers.ValidationError("Ya existe una empresa con este NIT.")
        return value
        
    def validate_admin_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("Este nombre de usuario ya está en uso.")
        return value

    @transaction.atomic(using='default')
    def create(self, validated_data):
        try:
            # 1. Crear la Empresa
            empresa = Empresa.objects.create(
                nombre=validated_data['empresa_nombre'],
                nit=validated_data['empresa_nit']
            )

            # 2. Crear el User (Admin)
            user = User.objects.create_user(
                username=validated_data['admin_username'],
                password=validated_data['admin_password'],
                first_name=validated_data['admin_first_name'],
                email=validated_data['admin_email'],
                last_name=validated_data['admin_apellido_p'],
                is_active=True
            )

            # 3. Crear el Empleado (Admin)
            empleado = Empleado.objects.create(
                usuario=user,
                empresa=empresa,
                ci=validated_data['admin_ci'],
                apellido_p=validated_data['admin_apellido_p'],
                apellido_m=validated_data['admin_apellido_m'],
                # Puedes añadir valores por defecto si quieres
                # cargo=Cargo.objects.get_or_create(...)[0],
            )

            # 4. Crear la Suscripción (Asegurando usar el plan validado)
            # validated_data['plan'] ya contiene el valor correcto ('basico', 'profesional', etc.)
            plan_seleccionado = validated_data['plan']
            limits = {
                'basico': {'usuarios': 5, 'activos': 50},
                'profesional': {'usuarios': 20, 'activos': 200},
                'empresarial': {'usuarios': 9999, 'activos': 99999},
            }

            # Verificamos si plan_seleccionado es una clave válida
            if plan_seleccionado not in limits:
                 # Esto no debería pasar si ChoiceField funciona, pero es una seguridad extra
                 raise serializers.ValidationError(f"Plan '{plan_seleccionado}' inválido seleccionado.")

            Suscripcion.objects.create(
                empresa=empresa,
                plan=plan_seleccionado, # Usar la variable validada
                estado='activa',
                fecha_inicio=timezone.now(),
                fecha_fin=timezone.now() + timedelta(days=30), # Suscripción de 30 días
                max_usuarios=limits[plan_seleccionado]['usuarios'],
                max_activos=limits[plan_seleccionado]['activos']
            )

            # 5. --- [NUEVO] Asignar Rol de Admin y Permisos por Defecto ---
            # Crear o obtener el rol 'Admin' para esta nueva empresa
            rol_admin, _ = Roles.objects.get_or_create(empresa=empresa, nombre='Admin')

            # Obtener todos los permisos excepto los de superadmin (si los hubiera)
            # Ajusta esto si quieres ser más específico
            permisos_para_admin = Permisos.objects.exclude(nombre__startswith='manage_permiso') # Excluir gestión global de permisos

            # Asignar todos esos permisos al rol 'Admin' de esta empresa
            rol_admin.permisos.set(permisos_para_admin)

            # Asignar el rol 'Admin' al nuevo empleado
            empleado.roles.add(rol_admin)
            # --- [FIN DE NUEVO CÓDIGO] ---

            return user # Devolvemos el usuario para generar el token

        except Exception as e:
             # Si algo falla (ej: error al crear suscripción, rol, etc.),
             # transaction.atomic deshará todo lo anterior.
             # Lanzamos un error de validación para que el frontend lo muestre.
             print(f"ERROR en RegisterEmpresaSerializer.create: {e}") # Log para el servidor
             raise serializers.ValidationError(f"Error interno durante el registro: {e}")

# ============================================================================
# Feature Serializers
# ============================================================================

class MantenimientoSerializer(serializers.ModelSerializer):
    # Al LEER, anidamos info del activo y del empleado (read_only=True)
    activo = ActivoFijoSerializer(read_only=True)
    empleado_asignado = EmpleadoSimpleSerializer(read_only=True)

    # Al ESCRIBIR, esperamos solo los IDs (write_only=True)
    activo_id = serializers.PrimaryKeyRelatedField(
        queryset=ActivoFijo.objects.all(), source='activo', write_only=True
    )
    # Hacemos el ID del empleado opcional al escribir (required=False, allow_null=True)
    empleado_asignado_id = serializers.PrimaryKeyRelatedField(
        queryset=Empleado.objects.all(), source='empleado_asignado', write_only=True,
        required=False, allow_null=True
    )

    class Meta:
        model = Mantenimiento
        fields = [
            'id', 'tipo', 'estado', 'fecha_inicio', 'fecha_fin',
            'descripcion_problema', 'notas_solucion', 'costo',
            # Campos de lectura (anidados)
            'activo', 'empleado_asignado',
            # Campos de escritura (IDs)
            'activo_id', 'empleado_asignado_id',
        ]
        # La empresa se asigna automáticamente
        read_only_fields = ('empresa',)

class SuscripcionSerializer(serializers.ModelSerializer):
    plan_display = serializers.CharField(source='get_plan_display', read_only=True)
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    
    class Meta:
        model = Suscripcion
        fields = [
            'id', 'plan', 'estado', 'fecha_inicio', 'fecha_fin', 
            'max_usuarios', 'max_activos', 'plan_display', 'estado_display'
        ]
        read_only_fields = ('empresa',)

class NotificacionSerializer(serializers.ModelSerializer):
    tipo_display = serializers.CharField(source='get_tipo_display', read_only=True)
    
    class Meta:
        model = Notificacion
        fields = [
            'id', 'timestamp', 'mensaje', 'tipo', 'leido', 
            'url_destino', 'tipo_display'
        ]
        read_only_fields = ('empresa',)

# --- Serializer de Log (Tu versión está bien) ---
class LogSerializer(serializers.ModelSerializer):
    # Definimos el usuario anidado para que se muestre info útil al LEER logs (opcional)
    # Al escribir, el backend lo asignará automáticamente.
    usuario = UsuarioSerializer(read_only=True)

    class Meta:
        model = Log
        fields = [
            'id',             # ID del log
            'timestamp',      # Fecha y hora (automático)
            'usuario',        # Info del usuario (automático)
            'ip_address',     # IP (automático)
            'tenant_id',      # ID Empresa (automático)
            'accion',         # Acción enviada por frontend (Requerido)
            'payload',        # Datos JSON enviados por frontend (Opcional)
        ]
        # Campos que el frontend NO debe enviar, los pone el backend
        read_only_fields = ('id', 'timestamp', 'usuario', 'ip_address', 'tenant_id')
        # Hacemos payload opcional al recibir datos
        extra_kwargs = {
            'accion': {'required': True},
            'payload': {'required': False, 'allow_null': True},
        }


class RevalorizacionActivoSerializer(serializers.ModelSerializer):
    activo = serializers.PrimaryKeyRelatedField(queryset=ActivoFijo.objects.all(), source='activo', write_only=True)
    activo_read = ActivoFijoSerializer(source='activo', read_only=True)
    realizado_por = UsuarioSerializer(read_only=True)

    class Meta:
        model = RevalorizacionActivo
        fields = ['id', 'activo', 'activo_read', 'realizado_por', 'timestamp', 'tipo', 'valor_anterior', 'valor_nuevo', 'notas']
        read_only_fields = ('id', 'timestamp', 'realizado_por', 'valor_anterior', 'valor_nuevo')
