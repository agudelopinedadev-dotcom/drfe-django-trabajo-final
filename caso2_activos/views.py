from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import EquipoFisico, LicenciaDigital
from .serializers import EquipoFisicoSerializer, LicenciaDigitalSerializer


class ActivoViewSetMixin:
    """Mixin reutilizable para los ViewSets de activos.

    - DELETE no destruye la fila: invoca ``eliminar_logicamente()``.
    - GET /eliminados/ lista los activos borrados lógicamente (auditoría).
    Las consultas normales usan ``objects`` (SoftDeleteManager), por lo que los
    eliminados no aparecen en listados ni en detalle (devuelven 404).
    """

    def perform_destroy(self, instance):
        instance.eliminar_logicamente()

    @action(detail=False, methods=['get'])
    def eliminados(self, request):
        modelo = self.serializer_class.Meta.model
        serializer = self.get_serializer(modelo.all_objects.filter(eliminado=True), many=True)
        return Response(serializer.data)


class EquipoFisicoViewSet(ActivoViewSetMixin, viewsets.ModelViewSet):
    queryset = EquipoFisico.objects.all()
    serializer_class = EquipoFisicoSerializer


class LicenciaDigitalViewSet(ActivoViewSetMixin, viewsets.ModelViewSet):
    queryset = LicenciaDigital.objects.all()
    serializer_class = LicenciaDigitalSerializer
