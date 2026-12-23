from rest_framework import serializers


class InvitationSerializer(serializers.Serializer):
    """Eingabe fuer eine Einladung: die oeffentliche Kennung des Eingeladenen."""

    identifier = serializers.CharField()
