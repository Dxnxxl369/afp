import qrcode
from io import BytesIO
from django.core.files.base import ContentFile
from django.db.models.signals import post_save, post_delete
import django.db.models as models
from django.dispatch import receiver
from django.db.models import F
from .models import ActivoFijo, ItemSolicitud, SolicitudCompra, ItemOrdenCompra

@receiver(post_save, sender=ActivoFijo)
def generar_qr_code_activo(sender, instance, created, **kwargs):
    if not created:
        return
    try:
        # Generar QR con el ID del activo
        qr = qrcode.QRCode(version=1, box_size=10, border=4)
        qr.add_data(str(instance.id))
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        file_name = f'{instance.id}.png'
        instance.qr_code.save(file_name, ContentFile(buffer.getvalue()), save=False)
        # Guardar solo el campo qr_code
        instance.save(update_fields=['qr_code'])
    except Exception as e:
        # No bloquear por errores en señales
        print(f"Error generar_qr_code_activo: {e}")


@receiver([post_save, post_delete], sender=ItemSolicitud)
def actualizar_total_solicitud(sender, instance, **kwargs):
    try:
        solicitud = instance.solicitud_compra
        total = solicitud.items.aggregate(
            total=models.Sum(models.F('cantidad') * models.F('precio_unitario_estimado'))
        )['total'] or 0
        solicitud.total_estimado = total
        solicitud.save(update_fields=['total_estimado'])
    except Exception as e:
        print(f"Error actualizar_total_solicitud: {e}")


@receiver([post_save, post_delete], sender=ItemOrdenCompra)
def actualizar_total_oc(sender, instance, **kwargs):
    try:
        orden = instance.orden_compra
        total = orden.items.aggregate(
            total=models.Sum(models.F('cantidad_pedida') * models.F('precio_unitario_real'))
        )['total'] or 0
        orden.total_real = total
        orden.save(update_fields=['total_real'])
    except Exception as e:
        print(f"Error actualizar_total_oc: {e}")


@receiver(post_save, sender=ActivoFijo)
def actualizar_presupuesto_por_capitalizacion(sender, instance, created, **kwargs):
    # Si se creó un activo y tiene item_orden_compra asociada,
    # actualizar presupuesto de forma atómica usando F expressions.
    if not created:
        return
    try:
        item_oc = instance.item_orden_compra
        if not item_oc:
            return
        # Intentamos obtener la solicitud y su presupuesto
        solicitud = getattr(item_oc, 'item_solicitud', None)
        if not solicitud:
            return
        solicitud_compra = solicitud.solicitud_compra
        presupuesto = solicitud_compra.presupuesto_afectado
        # Ajustes con F to avoid race conditions
        presupuesto.monto_comprometido = F('monto_comprometido') - solicitud.precio_unitario_estimado
        presupuesto.monto_gastado = F('monto_gastado') + item_oc.precio_unitario_real
        presupuesto.save(update_fields=['monto_comprometido', 'monto_gastado'])
    except Exception as e:
        print(f"Error actualizar_presupuesto_por_capitalizacion: {e}")
