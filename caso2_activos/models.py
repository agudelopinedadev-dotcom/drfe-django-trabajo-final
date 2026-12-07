"""Caso 2 - Herencia múltiple, clases abstractas, Mixins y Custom Managers."""
from django.db import models


class TimeStampedModel(models.Model):
    """Auditoría temporal automática (abstracta: no crea tabla)."""
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class SoftDeleteQuerySet(models.QuerySet):
    def active(self):
        return self.filter(eliminado=False)


class SoftDeleteManager(models.Manager):
    """Manager que oculta automáticamente los registros eliminados lógicamente."""

    def get_queryset(self):
        return SoftDeleteQuerySet(self.model, using=self._db).active()


class SoftDeleteMixin(models.Model):
    """Borrado lógico: el registro se marca, no se destruye."""
    eliminado = models.BooleanField(default=False)
    objects = SoftDeleteManager()        # solo activos (el que usa la API)
    all_objects = models.Manager()       # todos, incluidos los eliminados

    def eliminar_logicamente(self) -> None:
        self.eliminado = True
        self.save(update_fields=['eliminado'])

    class Meta:
        abstract = True


class ActivoBase(TimeStampedModel, SoftDeleteMixin, models.Model):
    codigo_inventario = models.CharField(max_length=50, unique=True)
    responsable = models.CharField(max_length=100)

    class Meta:
        abstract = True
        ordering = ['id']

    def __str__(self) -> str:
        return self.codigo_inventario


class EquipoFisico(ActivoBase):
    serial_hardware = models.CharField(max_length=100)
    ubicacion = models.CharField(max_length=100)


class LicenciaDigital(ActivoBase):
    clave_licencia = models.CharField(max_length=150)
    fecha_expiracion = models.DateField()
