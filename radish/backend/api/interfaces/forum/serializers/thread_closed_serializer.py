from rest_framework import serializers


class ThreadClosedSerializer(serializers.Serializer):
    """Eingabe zum Schliessen (true) und Oeffnen (false) eines Threads."""

    closed = serializers.BooleanField()
