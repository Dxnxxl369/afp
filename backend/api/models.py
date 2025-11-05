# api/models.py
import uuid
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import MinValueValidator
from django.db.models.signals import pre_delete
from django.dispatch import receiver

# --- [NUEVO] Funciones para rutas de subida de archivos (Aislamiento de Tenants) ---

def upload_path_perfil(instance, filename):
    """
    Guarda la foto de perfil en una carpeta específica del tenant.
    Ruta: /media/tenant_<empresa_id>/fotos_perfil/<filename>
    """
    return f'tenant_{instance.empresa.id}/fotos_perfil/{filename}'

def upload_path_activo(instance, filename):
    """
    Guarda la foto del activo en una carpeta específica del tenant.
    Ruta: /media/tenant_<empresa_id>/fotos_activos/<filename>
    """
    return f'tenant_{instance.empresa.id}/fotos_activos/{filename}'

def upload_path_qr_activo(instance, filename):
    """
    Ruta donde se guarda el QR del activo: tenant_<empresa_id>/qrs_activos/<filename>
    """
    return f'tenant_{instance.empresa.id}/qrs_activos/{filename}'

def upload_path_factura(instance, filename):
    """
    Ruta para facturas: tenant_<empresa_id>/facturas/<filename>
    """
    # Si instance tiene empresa como FK
    empresa_id = getattr(instance, 'empresa', None)
    if empresa_id and hasattr(empresa_id, 'id'):
        tenant_id = empresa_id.id
    else:
        tenant_id = 'unknown'
    return f'tenant_{tenant_id}/facturas/{filename}'

# --- Modelos de Negocio (Base de datos: 'af_saas') ---

class Empresa(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nombre = models.CharField(max_length=100, unique=True)
    nit = models.CharField(max_length=20, unique=True)
    direccion = models.CharField(max_length=255, blank=True)
    telefono = models.CharField(max_length=20, blank=True)
    email = models.EmailField(max_length=100, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.nombre

class Departamento(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='departamentos')
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, null=True)
    class Meta: unique_together = ('empresa', 'nombre')
    def __str__(self): return f"{self.nombre} ({self.empresa.nombre})"

class Permisos(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField()
    def __str__(self): return self.nombre

class Roles(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='roles')
    nombre = models.CharField(max_length=100)
    permisos = models.ManyToManyField(Permisos, blank=True)
    class Meta: unique_together = ('empresa', 'nombre')
    def __str__(self): return f"{self.nombre} ({self.empresa.nombre})"

class Cargo(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='cargos')
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, null=True)
    class Meta: unique_together = ('empresa', 'nombre')
    def __str__(self): return f"{self.nombre} ({self.empresa.nombre})"

class Empleado(models.Model): # <-- [EDITADO]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.OneToOneField(User, on_delete=models.CASCADE)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='empleados')
    ci = models.CharField(max_length=20)
    apellido_p = models.CharField(max_length=100)
    apellido_m = models.CharField(max_length=100)
    direccion = models.CharField(max_length=255, blank=True)
    telefono = models.CharField(max_length=20, blank=True)
    sueldo = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    cargo = models.ForeignKey(Cargo, on_delete=models.SET_NULL, null=True, blank=True)
    departamento = models.ForeignKey(Departamento, on_delete=models.SET_NULL, null=True, blank=True)
    roles = models.ManyToManyField(Roles, blank=True)
    
    # --- [NUEVO] Campo de foto de perfil opcional ---
    foto_perfil = models.ImageField(upload_to=upload_path_perfil, null=True, blank=True)

    theme_preference = models.CharField(
        max_length=10,
        blank=True,         # Puede estar vacío
        null=True,          # Puede ser nulo en la BD
        default='dark'      # Valor por defecto si no se especifica
    )
    # Guardamos el color hexadecimal si el tema es 'custom'
    theme_custom_color = models.CharField(
        max_length=7,       # Formato '#RRGGBB'
        blank=True,
        null=True,
        default='#6366F1'   # Color índigo por defecto
    )
    # Guardamos si el efecto glow está activado
    theme_glow_enabled = models.BooleanField(default=False)
    # --- [FIN DE NUEVOS CAMPOS] ---

    def __str__(self):
        return f"{self.usuario.first_name} {self.apellido_p}"

class ActivoFijo(models.Model): # <-- [EDITADO]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='activos_fijos')
    nombre = models.CharField(max_length=100)
    codigo_interno = models.CharField(max_length=50)
    fecha_adquisicion = models.DateField()
    valor_actual = models.DecimalField(max_digits=12, decimal_places=2)
    vida_util = models.IntegerField() # En años
    departamento = models.ForeignKey(
        Departamento,
        on_delete=models.SET_NULL, # Si se borra el depto, el campo queda nulo
        null=True,    # Permite valores nulos en la BD
        blank=True,   # Permite que esté vacío en formularios
        related_name='activos' # Permite buscar activos desde un depto
    )
    categoria = models.ForeignKey('CategoriaActivo', on_delete=models.PROTECT)
    estado = models.ForeignKey('Estado', on_delete=models.PROTECT) # Ej: "En Uso", "En Mantenimiento", "De Baja"
    ubicacion = models.ForeignKey('Ubicacion', on_delete=models.PROTECT)
    proveedor = models.ForeignKey('Proveedor', on_delete=models.SET_NULL, null=True, blank=True)
    
    # --- [NUEVO] Campo de foto de activo opcional ---
    foto_activo = models.ImageField(upload_to=upload_path_activo, null=True, blank=True)
    # QR del activo
    qr_code = models.ImageField(upload_to=upload_path_qr_activo, null=True, blank=True)
    # Enlace al item de orden de compra que originó este activo (opcional)
    item_orden_compra = models.ForeignKey('ItemOrdenCompra', on_delete=models.SET_NULL, null=True, blank=True, related_name='activos_generados')
    
    class Meta: unique_together = ('empresa', 'codigo_interno')
    def __str__(self): return self.nombre

class CategoriaActivo(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='categorias_activos')
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, null=True)
    def __str__(self): return self.nombre

class Estado(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='estados_activos')
    nombre = models.CharField(max_length=50) # Ej: "En Uso", "En Reparación", "Obsoleto"
    detalle = models.TextField(blank=True, null=True)
    def __str__(self): return self.nombre

class Ubicacion(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='ubicaciones')
    nombre = models.CharField(max_length=100)
    direccion = models.CharField(max_length=255, blank=True, null=True)
    detalle = models.TextField(blank=True, null=True)
    def __str__(self): return self.nombre

class Proveedor(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='proveedores')
    nombre = models.CharField(max_length=100)
    nit = models.CharField(max_length=20)
    email = models.EmailField(max_length=100, blank=True, null=True)
    telefono = models.CharField(max_length=20, blank=True, null=True)
    pais = models.CharField(max_length=50, blank=True)
    direccion = models.CharField(max_length=255, blank=True, null=True)
    estado = models.CharField(max_length=20, default='activo')
    def __str__(self): return self.nombre

# --- NUEVOS MODELOS PARA PROCESO DE ADQUISICIÓN Y EJERCICIO FISCAL ---
class EjercicioFiscal(models.Model):
    ESTADO_CHOICES = [('ABIERTO', 'Abierto'), ('CERRADO', 'Cerrado')]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='ejercicios_fiscales')
    ano = models.PositiveIntegerField(validators=[MinValueValidator(2000)])
    estado = models.CharField(max_length=10, choices=ESTADO_CHOICES, default='ABIERTO')

    class Meta:
        unique_together = ('empresa', 'ano')

    def __str__(self):
        return f"{self.ano} - {self.empresa.nombre} ({self.estado})"


class Presupuesto(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='presupuestos')
    departamento = models.ForeignKey(Departamento, on_delete=models.CASCADE)
    ejercicio_fiscal = models.ForeignKey(EjercicioFiscal, on_delete=models.PROTECT, null=True)
    monto_aprobado = models.DecimalField(max_digits=15, decimal_places=2)
    monto_comprometido = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    monto_gastado = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    descripcion = models.TextField(blank=True, null=True)

    class Meta:
        unique_together = ('empresa', 'departamento', 'ejercicio_fiscal')

    def __str__(self):
        ef_ano = self.ejercicio_fiscal.ano if self.ejercicio_fiscal else 'Sin ejercicio'
        return f"Presupuesto {self.departamento.nombre} - {ef_ano}"

    @property
    def monto_disponible(self):
        return self.monto_aprobado - self.monto_comprometido - self.monto_gastado

    def can_reserve(self, amount):
        """Helper para verificar si hay disponibilidad suficiente."""
        return (self.monto_disponible - amount) >= 0


# --- MODELOS DE ADQUISICIÓN (Procure-to-Pay) ---
class SolicitudCompra(models.Model):
    ESTADO_CHOICES = [
        ('PENDIENTE', 'Pendiente'),
        ('APROBADO_JEFE', 'Aprobado por Jefe'),
        ('APROBADO_FINANZAS', 'Aprobado por Finanzas'),
        ('RECHAZADO', 'Rechazado'),
        ('ORDENADO', 'Ordenado'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='solicitudes_compra')
    solicitante = models.ForeignKey(Empleado, on_delete=models.CASCADE)
    departamento = models.ForeignKey(Departamento, on_delete=models.CASCADE)
    presupuesto_afectado = models.ForeignKey(Presupuesto, on_delete=models.PROTECT)
    fecha_solicitud = models.DateTimeField(default=timezone.now)
    justificacion = models.TextField()
    estado = models.CharField(max_length=30, choices=ESTADO_CHOICES, default='PENDIENTE')
    total_estimado = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    aprobado_por_jefe = models.ForeignKey(Empleado, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    aprobado_por_finanzas = models.ForeignKey(Empleado, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    fecha_aprobacion_jefe = models.DateTimeField(null=True, blank=True)
    fecha_aprobacion_finanzas = models.DateTimeField(null=True, blank=True)
    notas_rechazo = models.TextField(null=True, blank=True)

    def __str__(self):
        return f"Solicitud {self.id} - {self.empresa.nombre} - {self.estado}"


class ItemSolicitud(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE)
    solicitud_compra = models.ForeignKey(SolicitudCompra, on_delete=models.CASCADE, related_name='items')
    descripcion = models.CharField(max_length=255)
    cantidad = models.PositiveIntegerField()
    precio_unitario_estimado = models.DecimalField(max_digits=15, decimal_places=2)

    def __str__(self):
        return f"{self.descripcion} x{self.cantidad}"


class OrdenDeCompra(models.Model):
    ESTADO_CHOICES = [
        ('BORRADOR', 'Borrador'),
        ('EMITIDA', 'Emitida'),
        ('RECIBIDA_PARCIAL', 'Recibida parcial'),
        ('RECIBIDA_TOTAL', 'Recibida total'),
        ('CANCELADA', 'Cancelada'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='ordenes_compra')
    proveedor = models.ForeignKey(Proveedor, on_delete=models.PROTECT)
    solicitudes_asociadas = models.ManyToManyField(SolicitudCompra, related_name='ordenes_asociadas', blank=True)
    fecha_emision = models.DateTimeField(default=timezone.now)
    fecha_entrega_esperada = models.DateField(null=True, blank=True)
    estado = models.CharField(max_length=30, choices=ESTADO_CHOICES, default='BORRADOR')
    total_real = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    def __str__(self):
        return f"OC {self.id} - {self.proveedor.nombre} - {self.estado}"


class ItemOrdenCompra(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE)
    orden_compra = models.ForeignKey(OrdenDeCompra, on_delete=models.CASCADE, related_name='items')
    item_solicitud = models.ForeignKey(ItemSolicitud, on_delete=models.SET_NULL, null=True, blank=True)
    descripcion = models.CharField(max_length=255)
    cantidad_pedida = models.PositiveIntegerField()
    precio_unitario_real = models.DecimalField(max_digits=15, decimal_places=2)
    cantidad_recibida = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.descripcion} x{self.cantidad_pedida}"


class FacturaProveedor(models.Model):
    ESTADO_CHOICES = [
        ('PENDIENTE', 'Pendiente'),
        ('PAGADA', 'Pagada'),
        ('RECHAZADA', 'Rechazada'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE)
    orden_de_compra = models.ForeignKey(OrdenDeCompra, on_delete=models.CASCADE, related_name='facturas')
    proveedor = models.ForeignKey(Proveedor, on_delete=models.CASCADE, related_name='facturas')
    numero_factura = models.CharField(max_length=100)
    fecha_factura = models.DateField()
    fecha_vencimiento = models.DateField(null=True, blank=True)
    monto_total = models.DecimalField(max_digits=15, decimal_places=2)
    monto_impuestos = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='PENDIENTE')
    archivo_pdf = models.FileField(upload_to=upload_path_factura, null=True, blank=True)

    def __str__(self):
        return f"Factura {self.numero_factura} - {self.proveedor.nombre}"

# --- [NUEVO] Modelo de Mantenimiento (Base de datos: 'af_saas') ---
class Mantenimiento(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='mantenimientos')
    activo = models.ForeignKey(ActivoFijo, on_delete=models.CASCADE, related_name='mantenimientos')
    empleado_asignado = models.ForeignKey(Empleado, on_delete=models.SET_NULL, null=True, blank=True, related_name='mantenimientos_asignados')
    
    TIPO_CHOICES = [('PREVENTIVO', 'Preventivo'), ('CORRECTIVO', 'Correctivo')]
    ESTADO_CHOICES = [('PENDIENTE', 'Pendiente'), ('EN_PROGRESO', 'En Progreso'), ('COMPLETADO', 'Completado')]
    
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default='CORRECTIVO')
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='PENDIENTE')
    
    fecha_inicio = models.DateTimeField(auto_now_add=True)
    fecha_fin = models.DateTimeField(null=True, blank=True)
    descripcion_problema = models.TextField()
    notas_solucion = models.TextField(blank=True, null=True)
    costo = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    def __str__(self):
        return f"{self.get_tipo_display()} - {self.activo.nombre} ({self.get_estado_display()})"

# --- [NUEVO] Modelo de Suscripción (Base de datos: 'af_saas') ---
class Suscripcion(models.Model):
    PLAN_CHOICES = [
        ('basico', 'Básico'),
        ('profesional', 'Profesional'),
        ('empresarial', 'Empresarial'),
    ]
    ESTADO_CHOICES = [
        ('activa', 'Activa'),
        ('vencida', 'Vencida'),
        ('cancelada', 'Cancelada'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.OneToOneField(Empresa, on_delete=models.CASCADE, related_name='suscripcion')
    
    plan = models.CharField(max_length=20, choices=PLAN_CHOICES, default='basico')
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='activa')
    
    fecha_inicio = models.DateField(default=timezone.now)
    fecha_fin = models.DateField() # Se calculará al crear
    
    # Límites del plan
    max_usuarios = models.PositiveIntegerField(default=5)
    max_activos = models.PositiveIntegerField(default=50)

    def __str__(self):
        return f"Suscripción {self.get_plan_display()} de {self.empresa.nombre} ({self.get_estado_display()})"

# --- [NUEVO] Modelo de Notificación (Base de datos: 'af_saas') ---
class Notificacion(models.Model):
    TIPO_CHOICES = [
        ('ADVERTENCIA', 'Advertencia'),
        ('INFO', 'Info'),
        ('ERROR', 'Error'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    destinatario = models.ForeignKey(
        User,
        on_delete=models.CASCADE, # Si se borra el usuario, se borran sus notificaciones
        related_name='notificaciones'
    )
    #empresa = model.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='notificaciones')
    
    timestamp = models.DateTimeField(auto_now_add=True)
    mensaje = models.TextField()
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default='INFO')
    leido = models.BooleanField(default=False)
    url_destino = models.CharField(max_length=255, blank=True, null=True) # Ej: '/app/suscripcion'

    class Meta:
        ordering = ['leido', '-timestamp']

    def __str__(self):
        return f"[{self.get_tipo_display()}] para {self.destinatario.username} (Leído: {self.leido})"

# --- Modelo de Log/Bitácora (Base de datos: 'log_saas') ---
class Log(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    timestamp = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(
        User,
        on_delete=models.DO_NOTHING,
        null=True,
        blank=True,
        db_constraint=False # No crea llave foránea entre bases de datos
    )
    ip_address = models.GenericIPAddressField()
    accion = models.CharField(max_length=255) # ej: "CREATE: ActivoFijo, ID: xxx"
    tenant_id = models.UUIDField(null=True, blank=True, db_index=True) # Guarda el ID de la empresa
    payload = models.JSONField(null=True, blank=True) # Guarda los datos de la petición
    
    class Meta:
        # Nombre explícito de la tabla en la base de datos 'log_saas'
        db_table = 'log_bitacora'


# Cuando se elimine un usuario en la BD `default`, Django podría intentar
# propagar cambios a la tabla de logs. Para asegurarnos de que las
# actualizaciones se hagan en la base de datos correcta (`log_saas`),
# registramos un receptor que limpie (ponga NULL) el campo `usuario`
# en la base de datos de logs antes de que Django intente cualquier
# operación que pudiera ejecutar SQL en la BD por defecto.
@receiver(pre_delete, sender=User)
def nullify_logs_on_user_delete(sender, instance, **kwargs):
    try:
        # Hacemos la actualización explícitamente en la BD 'log_saas'
        Log.objects.using('log_saas').filter(usuario=instance).update(usuario=None)
    except Exception:
        # No queremos que una excepción aquí detenga operaciones de borrado
        # en la BD principal; el seed captura y mostrará cualquier WARN.
        pass

# --- [NUEVO] Modelo de Predicción de Mantenimiento (Base de datos: 'analytics_saas') ---
class PrediccionMantenimiento(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    timestamp = models.DateTimeField(auto_now_add=True)
    tenant_id = models.UUIDField(db_index=True) # ID de la Empresa
    activo_id = models.UUIDField(db_index=True) # ID del ActivoFijo
    
    probabilidad_fallo = models.FloatField() # Probabilidad de fallo (0.0 a 1.0)
    dias_restantes_sugeridos = models.IntegerField(null=True, blank=True)
    razon = models.TextField(blank=True) # Explicación de la IA
    
    class Meta:
        ordering = ['-timestamp']
        db_table = 'prediccion_mantenimiento' # Nombre para la BD 'analytics_saas'

# --- [NUEVO] Modelo de Predicción de Presupuesto (Base de datos: 'analytics_saas') ---
class PrediccionPresupuesto(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    timestamp = models.DateTimeField(auto_now_add=True)
    tenant_id = models.UUIDField(db_index=True) # ID de la Empresa
    departamento_id = models.UUIDField(db_index=True) # ID del Departamento
    
    monto_sugerido = models.DecimalField(max_digits=15, decimal_places=2)
    monto_anterior = models.DecimalField(max_digits=15, decimal_places=2)
    porcentaje_cambio = models.FloatField()
    razon = models.TextField(blank=True) # Explicación de la IA
    
    class Meta:
        ordering = ['-timestamp']
        db_table = 'prediccion_presupuesto' # Nombre para la BD 'analytics_saas'


# --- [NUEVO] Modelo de Revalorización de Activos (Base de datos: 'af_saas') ---
class RevalorizacionActivo(models.Model):
    TIPO_CHOICES = [
        ('factor', 'Factor'),
        ('fijo', 'Fijo'),
        ('porcentual', 'Porcentual'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    activo = models.ForeignKey(ActivoFijo, on_delete=models.CASCADE, related_name='revalorizaciones')
    realizado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default='factor')
    valor_anterior = models.DecimalField(max_digits=15, decimal_places=2)
    valor_nuevo = models.DecimalField(max_digits=15, decimal_places=2)
    notas = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['-timestamp']
        db_table = 'revalorizacion_activo'

    def __str__(self):
        return f"Revalorizacion {self.activo.nombre} by {self.realizado_por or 'system'} @ {self.timestamp}"