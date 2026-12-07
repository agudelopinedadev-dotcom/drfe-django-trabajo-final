from rest_framework import serializers

from .models import EquipoFisico, LicenciaDigital


class ActivoBaseSerializer(serializers.ModelSerializer):
    """Serializador base: reúne lo común a todos los activos (herencia de serializadores)."""

    class Meta:
        fields = ['id', 'codigo_inventario', 'responsable', 'creado_en', 'actualizado_en']
        read_only_fields = ['id', 'creado_en', 'actualizado_en']

    def validate_codigo_inventario(self, value):
        # El UniqueValidator automático usa el manager filtrado y no ve los
        # eliminados lógicamente; la restricción UNIQUE de la BD sí. Se valida
        # contra all_objects para devolver 400 en lugar de un error 500.
        modelo = self.Meta.model
        qs = modelo.all_objects.filter(codigo_inventario=value)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "Ya existe un activo con ese código (incluso si fue eliminado lógicamente)."
            )
        return value


class EquipoFisicoSerializer(ActivoBaseSerializer):
    class Meta(ActivoBaseSerializer.Meta):
        model = EquipoFisico
        fields = ActivoBaseSerializer.Meta.fields + ['serial_hardware', 'ubicacion']


class LicenciaDigitalSerializer(ActivoBaseSerializer):
    class Meta(ActivoBaseSerializer.Meta):
        model = LicenciaDigital
        fields = ActivoBaseSerializer.Meta.fields + ['clave_licencia', 'fecha_expiracion']
