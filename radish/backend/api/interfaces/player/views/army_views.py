"""
Endpunkte fuer die Armeen eines Spielers unter api/client/armies/ und den
Katalog, aus dem sie zusammengestellt werden, unter api/client/catalog/.

Wie bei client_views.py ergibt sich der Spieler zwingend aus request.user
(also aus dem validierten Access-Token) -- eine Armee eines anderen Spielers
ist fuer ihn schlicht nicht vorhanden (404 statt 403), damit die API nicht
verraet, welche ids es gibt.

Den Katalog pflegen spaeter eigene Admin-Schnittstellen (Rollen per OIDC,
siehe admin/roles/has_admin_role.HasAdminRole) -- hier wird er nur gelesen.
"""

from django.db import transaction
from django.db.models import Count, QuerySet
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.armies.queries import armies_with_costs
from api.domain.armies.saving import delete_army
from api.domain.armies.usage import army_for_change
from api.interfaces.player.roles.has_player_role import HasPlayerRole
from api.interfaces.player.serializers.army_detail_serializer import ArmyDetailSerializer
from api.interfaces.player.serializers.army_list_serializer import ArmyListSerializer
from api.interfaces.player.serializers.army_write_serializer import ArmyWriteSerializer
from api.interfaces.player.serializers.species_catalog_serializer import SpeciesCatalogSerializer
from api.interfaces.player.views.request_player import request_player, request_user
from api.models import Army, Player, Species


class CatalogView(APIView):
    """
    Liefert alle Spezies mit ihren Einheitentypen (samt Profilen), Waffen
    und Ausruestung -- die Auswahl fuer den Armee-Editor.
    """

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def get(self, request: Request) -> Response:
        species: QuerySet[Species] = Species.objects.prefetch_related(
            "unit_types__profiles",
            "weapons__unit_types",
            "weapons__profiles",
            "equipment__unit_types",
            "equipment__profiles",
        )
        return Response({"species": SpeciesCatalogSerializer(species, many=True).data})


class ArmyListView(APIView):
    """
    GET listet die eigenen Armeen, POST legt eine neue an (Regeln in
    api/domain/armies/rules.py).

    GET legt dabei wie CurrentGameView KEIN Player-Objekt an -- ohne Player
    gibt es ohnehin keine Armeen.
    """

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def get(self, request: Request) -> Response:
        armies: QuerySet[Army] = (
            armies_with_costs().filter(player__user=request_user(request)).annotate(unit_count=Count("units"))
        )
        return Response({"armies": ArmyListSerializer(armies, many=True).data})

    def post(self, request: Request) -> Response:
        player: Player = request_player(request)
        serializer: ArmyWriteSerializer = ArmyWriteSerializer(data=request.data, context={"player": player})
        serializer.is_valid(raise_exception=True)
        army: Army = serializer.save()
        return Response(
            ArmyDetailSerializer(armies_with_costs().get(pk=army.pk)).data,
            status=status.HTTP_201_CREATED,
        )


class ArmyDetailView(APIView):
    """
    Eine einzelne eigene Armee: GET liefert sie vollstaendig, PUT ersetzt
    sie durch den mitgeschickten Stand, DELETE loescht sie samt Einheiten.

    Steckt die Armee in einem Spiel, sind PUT und DELETE gesperrt (409); beide
    holen sie sich dafuer gesperrt ueber armies/usage.army_for_change, das
    auch die Gegenseite (die Wahl in der Lobby) beschreibt.
    Game.host_army/second_player_army haben PROTECT als zweite Sicherung.
    """

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def get(self, request: Request, army_id: int) -> Response:
        return Response(ArmyDetailSerializer(_get_own_army(request, army_id)).data)

    def put(self, request: Request, army_id: int) -> Response:
        with transaction.atomic():
            army: Army = army_for_change(request_user(request), army_id)
            serializer: ArmyWriteSerializer = ArmyWriteSerializer(
                army, data=request.data, context={"player": army.player}
            )
            serializer.is_valid(raise_exception=True)
            serializer.save()
        return Response(ArmyDetailSerializer(_get_own_army(request, army_id)).data)

    def delete(self, request: Request, army_id: int) -> Response:
        with transaction.atomic():
            delete_army(army_for_change(request_user(request), army_id))
        return Response(status=status.HTTP_204_NO_CONTENT)


def _get_own_army(request: Request, army_id: int) -> Army:
    """Die eigene Armee samt Kosten; die eines anderen gibt es fuer ihn nicht (404)."""
    return get_object_or_404(armies_with_costs(), pk=army_id, player__user=request_user(request))
