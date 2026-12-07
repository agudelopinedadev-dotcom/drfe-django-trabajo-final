from rest_framework.routers import DefaultRouter

from .views import EquipoFisicoViewSet, LicenciaDigitalViewSet

router = DefaultRouter()
router.register('equipos', EquipoFisicoViewSet, basename='equipofisico')
router.register('licencias', LicenciaDigitalViewSet, basename='licenciadigital')

urlpatterns = router.urls
