from rest_framework import serializers


class ThreadTopicSerializer(serializers.Serializer):
    """Eingabe zum Verschieben eines Threads: das Topic, in das er soll."""

    topic_id = serializers.IntegerField()
