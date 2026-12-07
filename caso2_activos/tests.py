from rest_framework.test import APITestCase

from .models import (ActivoBase, EquipoFisico, LicenciaDigital, SoftDeleteMixin,
                     TimeStampedModel)

EQUIPO = {'codigo_inventario': 'EQ-001', 'responsable': 'Ana Gómez',
          'serial_hardware': 'SN123', 'ubicacion': 'Bodega 2'}
LICENCIA = {'codigo_inventario': 'LI-001', 'responsable': 'Luis Pérez',
            'clave_licencia': 'AAAA-BBBB', 'fecha_expiracion': '2027-06-30'}


class ActivosAPITests(APITestCase):
    def test_auditoria_temporal_automatica(self):
        r = self.client.post('/api/caso2/equipos/', EQUIPO)
        self.assertEqual(r.status_code, 201, r.data)
        self.assertIsNotNone(r.data['creado_en'])
        self.assertIsNotNone(r.data['actualizado_en'])
        antes = r.data['actualizado_en']
        r2 = self.client.patch(f"/api/caso2/equipos/{r.data['id']}/", {'ubicacion': 'Oficina 5'})
        self.assertGreaterEqual(r2.data['actualizado_en'], antes)
        self.assertEqual(r2.data['creado_en'], r.data['creado_en'])

    def test_crear_y_listar_licencias(self):
        r = self.client.post('/api/caso2/licencias/', LICENCIA)
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(len(self.client.get('/api/caso2/licencias/').data), 1)

    def test_delete_es_borrado_logico(self):
        r = self.client.post('/api/caso2/equipos/', EQUIPO)
        pk = r.data['id']
        self.assertEqual(self.client.delete(f'/api/caso2/equipos/{pk}/').status_code, 204)
        # excluido de listado y detalle...
        self.assertEqual(self.client.get('/api/caso2/equipos/').data, [])
        self.assertEqual(self.client.get(f'/api/caso2/equipos/{pk}/').status_code, 404)
        # ...pero la fila sigue en la base de datos
        self.assertEqual(EquipoFisico.objects.count(), 0)
        self.assertEqual(EquipoFisico.all_objects.count(), 1)
        self.assertTrue(EquipoFisico.all_objects.get(pk=pk).eliminado)

    def test_endpoint_de_eliminados_para_auditoria(self):
        pk = self.client.post('/api/caso2/equipos/', EQUIPO).data['id']
        self.assertEqual(self.client.get('/api/caso2/equipos/eliminados/').data, [])
        self.client.delete(f'/api/caso2/equipos/{pk}/')
        eliminados = self.client.get('/api/caso2/equipos/eliminados/').data
        self.assertEqual([e['id'] for e in eliminados], [pk])

    def test_codigo_de_activo_eliminado_no_se_puede_reutilizar(self):
        pk = self.client.post('/api/caso2/equipos/', EQUIPO).data['id']
        self.client.delete(f'/api/caso2/equipos/{pk}/')
        r = self.client.post('/api/caso2/equipos/', EQUIPO)
        self.assertEqual(r.status_code, 400)
        self.assertIn('codigo_inventario', r.data)

    def test_codigo_duplicado_activo_es_rechazado(self):
        self.client.post('/api/caso2/equipos/', EQUIPO)
        r = self.client.post('/api/caso2/equipos/', EQUIPO)
        self.assertEqual(r.status_code, 400)

    def test_borrado_en_un_tipo_no_afecta_al_otro(self):
        e = self.client.post('/api/caso2/equipos/', EQUIPO).data['id']
        self.client.post('/api/caso2/licencias/', LICENCIA)
        self.client.delete(f'/api/caso2/equipos/{e}/')
        self.assertEqual(len(self.client.get('/api/caso2/licencias/').data), 1)


class JerarquiaTests(APITestCase):
    def test_modelos_base_son_abstractos(self):
        for m in (TimeStampedModel, SoftDeleteMixin, ActivoBase):
            self.assertTrue(m._meta.abstract)

    def test_mro_herencia_multiple(self):
        nombres = [c.__name__ for c in ActivoBase.__mro__]
        self.assertLess(nombres.index('TimeStampedModel'), nombres.index('SoftDeleteMixin'))

    def test_concretos_heredan_auditoria_y_borrado_logico(self):
        for m in (EquipoFisico, LicenciaDigital):
            campos = {f.name for f in m._meta.get_fields()}
            self.assertTrue({'creado_en', 'actualizado_en', 'eliminado'} <= campos)

    def test_manager_por_defecto_filtra_eliminados(self):
        e = EquipoFisico.objects.create(codigo_inventario='X', responsable='r', serial_hardware='s', ubicacion='u')
        e.eliminar_logicamente()
        self.assertEqual(EquipoFisico.objects.count(), 0)
        self.assertEqual(EquipoFisico.all_objects.count(), 1)
