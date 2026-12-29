"""
Den Armeekatalog pflegen (Spezies, Einheitentypen mit ihren Profilen, Waffen,
Ausruestung), unter armies/admin/catalog/ und nur mit der Rolle "Admin-Armee"
(HasArmyAdminRole, ADR 8). Spieler lesen ihn ueber client/catalog/
(interfaces/player/views/army_views.py).
"""

from typing import TYPE_CHECKING, Any, Generic, TypeVar, cast

from django.db.models import Exists, Model, OuterRef, Prefetch, QuerySet
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer
from rest_framework.utils.serializer_helpers import ReturnDict
from rest_framework.views import APIView

from api.domain.armies.catalog import catalog_changed
from api.domain.armies.catalog_removal import CatalogEntry, removal_impact, remove_entry
from api.interfaces.armies.roles.has_army_admin_role import HasArmyAdminRole
from api.interfaces.armies.serializers.admin_entity_profile_serializer import AdminEntityProfileSerializer
from api.interfaces.armies.serializers.admin_equipment_serializer import AdminEquipmentSerializer
from api.interfaces.armies.serializers.admin_species_serializer import AdminSpeciesSerializer
from api.interfaces.armies.serializers.admin_unit_type_serializer import AdminUnitTypeSerializer
from api.interfaces.armies.serializers.admin_weapon_serializer import AdminWeaponSerializer
from api.models import (
    EntityProfile,
    Equipment,
    Species,
    Unit,
    UnitEntityEquipment,
    UnitEntityWeapon,
    UnitType,
    Weapon,
)

# Ob ein Katalogeintrag in mindestens einer Armee steckt -- als Annotation
# "in_use", die catalog_admin_serializer._CatalogAdminSerializer fuer die Sperre der
# Strukturfelder liest und die das Frontend zum Ausgrauen nutzt. Ein Profil
# gilt schon als verwendet, wenn sein Einheitentyp es ist: seine Anzahl-
# grenzen betreffen jede Einheit des Typs, auch ohne Entitaet mit dem Profil.
IN_USE: dict[type[Model], Exists] = {
    UnitType: Exists(Unit.objects.filter(unit_type=OuterRef("pk"))),
    EntityProfile: Exists(Unit.objects.filter(unit_type=OuterRef("unit_type"))),
    Weapon: Exists(UnitEntityWeapon.objects.filter(weapon=OuterRef("pk"))),
    Equipment: Exists(UnitEntityEquipment.objects.filter(equipment=OuterRef("pk"))),
}


# Das Katalog-Model einer View (Species, UnitType, ...).
_M = TypeVar("_M", Species, UnitType, EntityProfile, Weapon, Equipment)

# Der Mixin wird nur zusammen mit den generischen DRF-Views verwendet und ruft
# deren get_serializer/get_object auf -- fuer mypy deshalb als GenericAPIView,
# zur Laufzeit bleibt er ein reiner Mixin. Dort steht Generic statt object
# als Basis, damit _CatalogAdminMixin[Species] auch zur Laufzeit geht;
# Generic bringt kein eigenes Verhalten mit.
if TYPE_CHECKING:
    _Base = generics.GenericAPIView
else:
    _Base = Generic


class _CatalogAdminMixin(_Base[_M]):
    """
    Gemeinsames fuer die Katalog-Endpunkte: Rolle, in_use-Annotation, fuer
    die Liste die Filter per Query-Parameter (z.B. ?species=3) und die Suche
    im Namen (?search=gew, ohne Gross-/Kleinschreibung), die Listenantwort unter
    einem eigenen Schluessel (z.B. {"weapons": [...]})
    und das Loeschen samt allem, was in Armeen darauf verweist
    (armies/catalog_removal.remove_entry).

    Nach Anlegen und Aendern wird der Eintrag neu geladen, damit die Antwort
    in_use (und bei Einheitentypen die Profile) wieder korrekt enthaelt.
    """

    permission_classes = [IsAuthenticated, HasArmyAdminRole]
    # Setzt jede konkrete View, deshalb ohne Default (None passte nicht zum Typ).
    model: type[_M]
    list_key: str | None = None
    # Query-Parameter -> Feld, z.B. {"species": "species_id"}.
    filters: dict[str, str] = {}
    # Query-Parameter -> Feld fuer Auswahlfelder, z.B. ?weapon_class=heavy.
    choice_filters: dict[str, str] = {}
    # Fuer species_name/unit_type_name in der Antwort (Kontext in der Suche).
    related: tuple[str, ...] = ()

    def get_queryset(self) -> QuerySet[_M]:
        # _default_manager statt objects: type[Model] kennt in den Stubs kein
        # objects; die Katalog-Models haben keinen eigenen Manager, beides ist
        # also derselbe.
        # _default_manager ist dokumentierte Django-API, trotz Unterstrich.
        # pylint: disable-next=protected-access
        queryset: QuerySet[_M] = self.model._default_manager.select_related(*self.related)
        if self.model in IN_USE:
            queryset = queryset.annotate(in_use=IN_USE[self.model])
        return queryset

    # Any: Signatur von ListModelMixin.list/CreateModelMixin.create/
    # UpdateModelMixin.update in den DRF-Stubs; args/kwargs sind die
    # URL-Parameter, die DRF ungeprueft durchreicht.
    def list(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        queryset: QuerySet[_M] = self.get_queryset()
        queryset = self._filter_by_ids(request, queryset)
        queryset = self._filter_by_choices(request, queryset)
        search: str = request.query_params.get("search", "").strip()
        if search:
            queryset = queryset.filter(name__icontains=search)
        serializer: BaseSerializer[_M] = self.get_serializer(queryset, many=True)
        return Response({self.list_key: serializer.data})

    def _filter_by_ids(self, request: Request, queryset: QuerySet[_M]) -> QuerySet[_M]:
        """Filter aus self.filters; der Wert muss eine id (nur Ziffern) sein."""
        param: str
        field: str
        for param, field in self.filters.items():
            value: str | None = request.query_params.get(param)
            if value is not None:
                if not value.isdigit():
                    raise ValidationError({param: "Muss eine id sein."})
                queryset = queryset.filter(**{field: int(value)})
        return queryset

    def _filter_by_choices(self, request: Request, queryset: QuerySet[_M]) -> QuerySet[_M]:
        """Filter aus self.choice_filters; leere Werte werden ignoriert."""
        param: str
        field: str
        for param, field in self.choice_filters.items():
            value: str | None = request.query_params.get(param)
            if value:
                queryset = queryset.filter(**{field: value})
        return queryset

    # Any: DRF-Signatur, siehe list oben.
    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        serializer: BaseSerializer[_M] = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        instance: _M = serializer.save()
        catalog_changed()
        return Response(self._reloaded(instance), status=status.HTTP_201_CREATED)

    # Any: DRF-Signatur, siehe list oben.
    def update(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        serializer: BaseSerializer[_M] = self.get_serializer(
            self.get_object(), data=request.data, partial=kwargs.pop("partial", False)
        )
        serializer.is_valid(raise_exception=True)
        instance: _M = serializer.save()
        catalog_changed()
        return Response(self._reloaded(instance))

    def perform_destroy(self, instance: _M) -> None:
        remove_entry(instance)

    # Ein einzelnes Objekt eines ModelSerializers: data ist zur Laufzeit ein
    # ReturnDict (die Stubs geben fuer BaseSerializer.data nur Any an).
    def _reloaded(self, instance: _M) -> ReturnDict[str, object]:
        return self.get_serializer(self.get_queryset().get(pk=instance.pk)).data


class AdminRemovalImpactView(APIView):
    """
    Was das Loeschen eines Katalogeintrags bewirken wuerde
    (armies/catalog_removal.removal_impact). Welches Model, sagt die Route.
    """

    permission_classes = [IsAuthenticated, HasArmyAdminRole]
    model: type[CatalogEntry] = Species

    def get(self, request: Request, pk: int) -> Response:
        # Aus der Vereinigung in model leiten die Stubs nur Model ab.
        entry: CatalogEntry = cast(CatalogEntry, get_object_or_404(self.model, pk=pk))
        return Response(removal_impact(entry))


class AdminSpeciesListView(_CatalogAdminMixin[Species], generics.ListCreateAPIView):
    model = Species
    list_key = "species"
    serializer_class = AdminSpeciesSerializer


class AdminSpeciesDetailView(_CatalogAdminMixin[Species], generics.RetrieveUpdateDestroyAPIView):
    model = Species
    serializer_class = AdminSpeciesSerializer


class _UnitTypeAdminMixin(_CatalogAdminMixin[UnitType]):
    model = UnitType
    serializer_class = AdminUnitTypeSerializer
    related = ("species",)

    def get_queryset(self) -> QuerySet[UnitType]:
        return super().get_queryset().prefetch_related(
            Prefetch(
                "profiles",
                queryset=EntityProfile.objects.select_related("unit_type__species").annotate(
                    in_use=IN_USE[EntityProfile]
                ),
            )
        )


class AdminUnitTypeListView(_UnitTypeAdminMixin, generics.ListCreateAPIView):
    list_key = "unit_types"
    filters = {"species": "species_id"}


class AdminUnitTypeDetailView(_UnitTypeAdminMixin, generics.RetrieveUpdateDestroyAPIView):
    pass


class AdminEntityProfileListView(_CatalogAdminMixin[EntityProfile], generics.ListCreateAPIView):
    model = EntityProfile
    list_key = "profiles"
    filters = {"unit_type": "unit_type_id", "species": "unit_type__species_id"}
    related = ("unit_type__species",)
    serializer_class = AdminEntityProfileSerializer


class AdminEntityProfileDetailView(_CatalogAdminMixin[EntityProfile], generics.RetrieveUpdateDestroyAPIView):
    model = EntityProfile
    related = ("unit_type__species",)
    serializer_class = AdminEntityProfileSerializer


class _WeaponAdminMixin(_CatalogAdminMixin[Weapon]):
    model = Weapon
    related = ("species",)
    serializer_class = AdminWeaponSerializer

    def get_queryset(self) -> QuerySet[Weapon]:
        # Fuer unit_type_ids/profile_ids, ohne je Eintrag zwei Abfragen.
        return super().get_queryset().prefetch_related("unit_types", "profiles")


class AdminWeaponListView(_WeaponAdminMixin, generics.ListCreateAPIView):
    list_key = "weapons"
    filters = {"species": "species_id"}
    choice_filters = {"weapon_class": "weapon_class"}


class AdminWeaponDetailView(_WeaponAdminMixin, generics.RetrieveUpdateDestroyAPIView):
    pass


class _EquipmentAdminMixin(_CatalogAdminMixin[Equipment]):
    model = Equipment
    related = ("species",)
    serializer_class = AdminEquipmentSerializer

    def get_queryset(self) -> QuerySet[Equipment]:
        # Fuer unit_type_ids/profile_ids, ohne je Eintrag zwei Abfragen.
        return super().get_queryset().prefetch_related("unit_types", "profiles")


class AdminEquipmentListView(_EquipmentAdminMixin, generics.ListCreateAPIView):
    list_key = "equipment"
    filters = {"species": "species_id"}


class AdminEquipmentDetailView(_EquipmentAdminMixin, generics.RetrieveUpdateDestroyAPIView):
    pass
