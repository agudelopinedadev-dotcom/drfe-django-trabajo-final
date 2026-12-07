# Plataforma de Gestión de Activos Tecnológicos

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-6.1-092E20?logo=django&logoColor=white)
![DRF](https://img.shields.io/badge/Django_REST_Framework-A30000)
![SENA](https://img.shields.io/badge/SENA-Caso_de_Estudio_2-39A900)

API REST construida con Django y Django REST Framework para administrar el inventario de activos tecnológicos de una corporación. Maneja dos tipos de activo, **equipos físicos** y **licencias digitales**, que comparten dos comportamientos transversales implementados una sola vez mediante herencia múltiple:

- **Auditoría temporal automática:** fecha de creación y de última modificación.
- **Borrado lógico (soft delete):** `DELETE` marca el registro como eliminado y lo excluye de las consultas estándar, sin borrarlo de la base de datos.

Proyecto desarrollado para el taller evaluativo grupal del SENA (Programación Orientada a Objetos con Python y DRF).

## Tabla de contenido

- [Características](#características)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Arquitectura](#arquitectura)
  - [Modelos](#modelos)
  - [Serializadores y vistas](#serializadores-y-vistas)
- [Herencia múltiple y MRO](#herencia-múltiple-y-mro)
- [Instalación y uso](#instalación-y-uso)
- [Endpoints](#endpoints)
- [Ejemplos de uso](#ejemplos-de-uso)
- [Flujo de una petición DELETE](#flujo-de-una-petición-delete)
- [Decisiones de diseño](#decisiones-de-diseño)
- [Pruebas](#pruebas)
- [Autores](#autores)

## Características

- Modelos abstractos y mixins reutilizables, sin código duplicado entre equipos y licencias.
- Custom Manager que filtra automáticamente los registros eliminados lógicamente.
- Segundo manager (`all_objects`) para auditoría y validaciones.
- Herencia de serializadores: la lista de campos y la validación común se definen una sola vez.
- Mixin de ViewSet que reemplaza el borrado físico por borrado lógico y expone un endpoint de auditoría (`/eliminados/`).
- Suite de pruebas que cubre la API y la jerarquía de clases.

## Estructura del proyecto

```text
caso2_activos/
├── migrations/
│   ├── __init__.py
│   └── 0001_initial.py     # Tablas EquipoFisico y LicenciaDigital
├── __init__.py
├── apps.py                 # Configuración de la app (Caso2ActivosConfig)
├── models.py               # Clases abstractas, mixin, manager y modelos concretos
├── serializers.py          # Serializador base y serializadores concretos
├── views.py                # Mixin de ViewSet y ViewSets concretos
├── urls.py                 # Router de la API
└── tests.py                # Pruebas de la API y de la jerarquía de clases
```

## Arquitectura

### Modelos

`TimeStampedModel` y `SoftDeleteMixin` son clases abstractas independientes. `ActivoBase` hereda de ambas y agrega los datos comunes del inventario. `EquipoFisico` y `LicenciaDigital` heredan de `ActivoBase` y declaran solo sus campos propios.

```mermaid
classDiagram
    class TimeStampedModel {
        <<abstract>>
        +DateTimeField creado_en
        +DateTimeField actualizado_en
    }
    class SoftDeleteQuerySet {
        +active() SoftDeleteQuerySet
    }
    class SoftDeleteManager {
        +get_queryset() SoftDeleteQuerySet
    }
    class SoftDeleteMixin {
        <<abstract>>
        +BooleanField eliminado
        +SoftDeleteManager objects
        +Manager all_objects
        +eliminar_logicamente() None
    }
    class ActivoBase {
        <<abstract>>
        +CharField codigo_inventario
        +CharField responsable
    }
    class EquipoFisico {
        +CharField serial_hardware
        +CharField ubicacion
    }
    class LicenciaDigital {
        +CharField clave_licencia
        +DateField fecha_expiracion
    }

    SoftDeleteManager ..> SoftDeleteQuerySet : usa
    SoftDeleteMixin --> SoftDeleteManager : objects
    TimeStampedModel <|-- ActivoBase
    SoftDeleteMixin <|-- ActivoBase
    ActivoBase <|-- EquipoFisico
    ActivoBase <|-- LicenciaDigital
```

| Clase | Tipo | Responsabilidad |
|---|---|---|
| `TimeStampedModel` | Abstracta | Campos `creado_en` (`auto_now_add`) y `actualizado_en` (`auto_now`). |
| `SoftDeleteQuerySet` | QuerySet | Método `active()`, que filtra `eliminado=False`. |
| `SoftDeleteManager` | Manager | Devuelve siempre el queryset filtrado por `active()`. |
| `SoftDeleteMixin` | Abstracta (mixin) | Campo `eliminado`, método `eliminar_logicamente()` y los managers `objects` y `all_objects`. |
| `ActivoBase` | Abstracta | Combina los dos comportamientos y agrega `codigo_inventario` (único) y `responsable`. |
| `EquipoFisico` | Concreta | Agrega `serial_hardware` y `ubicacion`. |
| `LicenciaDigital` | Concreta | Agrega `clave_licencia` y `fecha_expiracion`. |

### Serializadores y vistas

```mermaid
classDiagram
    class ModelSerializer
    class ActivoBaseSerializer {
        +Meta.fields
        +Meta.read_only_fields
        +validate_codigo_inventario(value)
    }
    class EquipoFisicoSerializer
    class LicenciaDigitalSerializer
    class ActivoViewSetMixin {
        +perform_destroy(instance)
        +eliminados(request)
    }
    class ModelViewSet
    class EquipoFisicoViewSet
    class LicenciaDigitalViewSet

    ModelSerializer <|-- ActivoBaseSerializer
    ActivoBaseSerializer <|-- EquipoFisicoSerializer
    ActivoBaseSerializer <|-- LicenciaDigitalSerializer
    ActivoViewSetMixin <|-- EquipoFisicoViewSet
    ModelViewSet <|-- EquipoFisicoViewSet
    ActivoViewSetMixin <|-- LicenciaDigitalViewSet
    ModelViewSet <|-- LicenciaDigitalViewSet
    EquipoFisicoViewSet ..> EquipoFisicoSerializer : serializer_class
    LicenciaDigitalViewSet ..> LicenciaDigitalSerializer : serializer_class
```

- **`ActivoBaseSerializer`** define los campos comunes (`id`, `codigo_inventario`, `responsable`, `creado_en`, `actualizado_en`), los de solo lectura y la validación del código de inventario. Su `Meta` no declara modelo, por lo que solo se usa como base.
- **Serializadores concretos** heredan la `Meta` del base, fijan el `model` y amplían `fields` con los campos propios de cada tipo.
- **`ActivoViewSetMixin`** sobrescribe `perform_destroy` para invocar `eliminar_logicamente()` y agrega la acción `eliminados`.
- **ViewSets concretos** solo declaran `queryset` (a partir de `objects`) y `serializer_class`.

## Herencia múltiple y MRO

`ActivoBase` se declara con herencia múltiple:

```python
class ActivoBase(TimeStampedModel, SoftDeleteMixin, models.Model):
    ...
```

Python busca atributos y métodos siguiendo el MRO (Method Resolution Order), calculado con el algoritmo C3: cada clase aparece antes que sus padres y los padres conservan el orden en que se declararon.

```text
ActivoBase -> TimeStampedModel -> SoftDeleteMixin -> Model -> ... -> object
```

- `models.Model` queda al final porque es ancestro de los otros dos padres. Si se declarara primero, Python lanzaría un `TypeError`.
- `TimeStampedModel` y `SoftDeleteMixin` no definen atributos con el mismo nombre, así que no hay conflictos entre ellos.
- Las tres clases base declaran `abstract = True`: no crean tabla y Django copia sus campos a cada modelo concreto. Por eso la migración genera solo dos tablas.
- Los managers declarados en una clase abstracta se heredan. El manager por defecto (`_default_manager`) es el primero declarado, es decir, `objects`.
- En las vistas, `ActivoViewSetMixin` se declara **antes** que `ModelViewSet` para que su `perform_destroy` tenga prioridad sobre el de DRF. Con el orden inverso, `DELETE` volvería a ser físico.

## Instalación y uso

Este repositorio contiene la app de Django `caso2_activos`. Para usarla debe agregarse a un proyecto Django existente.

**1. Instalar dependencias**

```bash
pip install django djangorestframework
```

**2. Registrar la app** en `settings.py`:

```python
INSTALLED_APPS = [
    # ...
    "rest_framework",
    "caso2_activos",
]
```

**3. Incluir las rutas** en el `urls.py` del proyecto:

```python
from django.urls import include, path

urlpatterns = [
    # ...
    path("api/caso2/", include("caso2_activos.urls")),
]
```

**4. Aplicar migraciones y levantar el servidor**

```bash
python manage.py migrate
python manage.py runserver
```

La API queda disponible en `http://127.0.0.1:8000/api/caso2/`.

## Endpoints

Los mismos endpoints existen para `equipos` y para `licencias`.

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/api/caso2/equipos/` | Lista los equipos activos. |
| `POST` | `/api/caso2/equipos/` | Crea un equipo. |
| `GET` | `/api/caso2/equipos/{id}/` | Detalle de un equipo activo (404 si está eliminado). |
| `PUT` / `PATCH` | `/api/caso2/equipos/{id}/` | Actualiza un equipo. |
| `DELETE` | `/api/caso2/equipos/{id}/` | Borrado lógico (responde 204). |
| `GET` | `/api/caso2/equipos/eliminados/` | Lista los equipos eliminados lógicamente (auditoría). |
| `GET` / `POST` | `/api/caso2/licencias/` | Lista o crea licencias. |
| `GET` / `PUT` / `PATCH` / `DELETE` | `/api/caso2/licencias/{id}/` | Detalle, actualización y borrado lógico. |
| `GET` | `/api/caso2/licencias/eliminados/` | Lista las licencias eliminadas lógicamente. |

### Campos

| Recurso | Campos de escritura | Campos de solo lectura |
|---|---|---|
| Equipo físico | `codigo_inventario`, `responsable`, `serial_hardware`, `ubicacion` | `id`, `creado_en`, `actualizado_en` |
| Licencia digital | `codigo_inventario`, `responsable`, `clave_licencia`, `fecha_expiracion` | `id`, `creado_en`, `actualizado_en` |

## Ejemplos de uso

**Crear un equipo**

```bash
curl -X POST http://127.0.0.1:8000/api/caso2/equipos/ \
  -H "Content-Type: application/json" \
  -d '{
    "codigo_inventario": "EQ-001",
    "responsable": "Ana Gómez",
    "serial_hardware": "SN123",
    "ubicacion": "Bodega 2"
  }'
```

Respuesta (`201 Created`, los valores de fecha son ilustrativos):

```json
{
  "id": 1,
  "codigo_inventario": "EQ-001",
  "responsable": "Ana Gómez",
  "creado_en": "2026-12-04T14:30:00Z",
  "actualizado_en": "2026-12-04T14:30:00Z",
  "serial_hardware": "SN123",
  "ubicacion": "Bodega 2"
}
```

**Crear una licencia**

```bash
curl -X POST http://127.0.0.1:8000/api/caso2/licencias/ \
  -H "Content-Type: application/json" \
  -d '{
    "codigo_inventario": "LI-001",
    "responsable": "Luis Pérez",
    "clave_licencia": "AAAA-BBBB",
    "fecha_expiracion": "2027-06-30"
  }'
```

**Eliminar (borrado lógico) y consultar los eliminados**

```bash
curl -X DELETE http://127.0.0.1:8000/api/caso2/equipos/1/     # 204 No Content
curl http://127.0.0.1:8000/api/caso2/equipos/1/               # 404 Not Found
curl http://127.0.0.1:8000/api/caso2/equipos/eliminados/      # incluye el equipo 1
```

## Flujo de una petición DELETE

```mermaid
sequenceDiagram
    actor C as Cliente
    participant V as EquipoFisicoViewSet
    participant M as EquipoFisico.objects
    participant I as Instancia
    participant DB as Base de datos

    C->>V: DELETE /api/caso2/equipos/7/
    V->>M: get_object()
    M->>DB: SELECT con eliminado = false e id = 7
    DB-->>M: fila
    M-->>V: instancia
    V->>I: perform_destroy(instance)
    Note over V,I: Se ejecuta ActivoViewSetMixin.perform_destroy
    I->>DB: UPDATE eliminado = true WHERE id = 7
    V-->>C: 204 No Content
```

La fila permanece en la tabla. Deja de aparecer en el listado y en el detalle porque esas consultas parten de `objects`, y pasa a aparecer en `/eliminados/`, que consulta `all_objects`.

## Decisiones de diseño

**Validación del código de inventario.** `codigo_inventario` es `unique=True`, y DRF agrega un `UniqueValidator` que consulta el manager por defecto (`objects`), el cual no incluye los registros eliminados. Si se creara un activo con el código de uno eliminado lógicamente, ese validador lo aceptaría y la restricción UNIQUE de la base de datos produciría un `IntegrityError` (error 500). Por eso `ActivoBaseSerializer.validate_codigo_inventario` consulta `all_objects`, excluye el registro actual al actualizar y responde con `400` cuando hay coincidencia. En consecuencia, el código de un activo eliminado no puede reutilizarse.

**Dos managers.** `objects` filtra los eliminados y lo usa la API en su operación normal. `all_objects` no filtra y se usa para el endpoint de auditoría, las pruebas y las validaciones de unicidad.

**Mixins pequeños.** `TimeStampedModel` y `SoftDeleteMixin` no conocen el dominio de inventarios, por lo que pueden reutilizarse en otros modelos. Agregar un nuevo tipo de activo requiere solo declarar una clase que herede de `ActivoBase` con sus campos propios.

## Pruebas

```bash
python manage.py test caso2_activos
```

El archivo `tests.py` contiene 11 pruebas en dos clases:

| Clase | Qué verifica |
|---|---|
| `ActivosAPITests` | Auditoría de fechas, creación y listado, borrado lógico, endpoint de eliminados, rechazo de códigos duplicados y de códigos de activos eliminados, e independencia entre equipos y licencias. |
| `JerarquiaTests` | Modelos base abstractos, orden del MRO, herencia de campos en los modelos concretos y filtrado del manager por defecto. |

## Autores

- Sebastian Carmona Castaño
- Haiber Andres Agudelo

SENA · Taller evaluativo grupal · Caso de Estudio 2
