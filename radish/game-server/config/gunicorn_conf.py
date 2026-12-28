"""
Einstellungen fuer gunicorn, geladen mit --config python:config.gunicorn_conf
(docker/game-server/supervisord.conf).

gunicorn loggt ueber dasselbe Log wie Django (config/log_config.py): seine
Start- und Worker-Meldungen unter gunicorn.error, jede Anfrage unter
gunicorn.access. Die Zugriffszeile laesst die Zeit weg, die steht schon im
Kopf; sie traegt die Correlation-Id der Anfrage, weil gunicorn sie im selben
Thread schreibt, in dem django_guid die Id gesetzt hat.
"""

# gunicorn liest die Einstellungen unter ihren eigenen, kleingeschriebenen Namen.
# pylint: disable=invalid-name

from config.log_config import LOGGING

# Statt gunicorns eigener Handler und Formate; gilt auch fuer die Zugriffszeilen
# (ohne --access-logfile).
logconfig_dict: dict[str, object] = LOGGING

# Adresse, Anfrage, Status, Bytes, Dauer in Millisekunden.
access_log_format: str = '%(h)s "%(r)s" %(s)s %(b)s %(M)sms'

# Kein Socket fuer gunicorns Verwaltungswerkzeug gunicornc: niemand benutzt es
# hier, und gunicorn legte ihn im Home-Verzeichnis an, das der Benutzer radish
# im Image nicht hat (docker/game-server/Dockerfile).
control_socket_disable: bool = True
