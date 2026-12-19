# Radish auf einem Server

Dieses Verzeichnis bringt Radish mit Docker Compose auf einen virtuellen Server. Für die
Entwicklung auf dem eigenen Rechner bleibt es bei der `docker-compose.yaml` in der
Wurzel.

```
Internet ──443──▶ caddy ──/auth/realms/radish/…, /auth/resources/…──▶ keycloak ──────┐ Schema keycloak
                    │                                                                ▼
                    └──── alles andere (/, /api/, /ws/, /wasm/, /config.json) ──▶ backend ──▶ db (Postgres, Datenbank radish)
                                                                                  │  ▲     ▲ Schema radish
                                                                     UDP, Instanz-API  │ Anmeldung
                                                                                  ▼  │
                                                                              game-server
```

- **Nur Caddy ist von außen erreichbar** (80 und 443). Caddy holt das Zertifikat bei
  Let's Encrypt und erneuert es selbst. HTTPS ist Pflicht: der Login im Frontend nutzt
  `crypto.subtle`, und das gibt es im Browser nur über HTTPS.
- **Eine Datenbank für alles.** In der Postgres-Datenbank `radish` liegen zwei Schemas:
  `radish` für die Anwendung (Benutzer `radish_owner` für Migrationen, `radish_app` für
  das Backend) und `keycloak` (Benutzer `keycloak`). Jeder Benutzer kommt nur an sein
  eigenes Schema. Angelegt wird das von `docker/backend-db/init/` beim ersten Start.
  Lokal hat Keycloak weiter seine eigene Datenbank.
- Die Datenbank, die Instanz-API des game-servers (ohne Anmeldung) und seine UDP-Ports
  bleiben im Docker-Netz. Browser spielen über die WebSocket-Brücke im Backend.
- Keycloak liegt unter `/auth` auf demselben Namen. Caddy reicht nur den Realm `radish`
  und die Theme-Dateien weiter, die Admin-Konsole gibt es nur über einen SSH-Tunnel.
- **Gehärtete Container.** Keiner kann sich mehr Rechte verschaffen
  (`no-new-privileges`), keiner hat Linux-Capabilities außer den paar, die Caddy und
  Postgres zum Start brauchen, und alle rotieren ihre Logs (`x-gehaertet` in der
  Compose-Datei).
- Das Frontend kennt keine Keycloak-Adresse aus dem Build. Es lädt sie beim Start unter
  `/config.json` vom Backend, das sie aus `RADISH_KEYCLOAK_BASE_URL` nimmt.
- Die Images kommen fertig aus ghcr.io. Die CI baut sie bei jedem grünen Push auf `main`:
  `radish-backend`, `radish-backend-migrate`, `radish-game-server` und `radish-keycloak`
  (Produktionsmodus, Realm ohne Testkonten, siehe `docker/keycloak/Dockerfile`).

| Datei | Was |
|---|---|
| `docker-compose.yaml` | Alle Dienste für den Server |
| `Caddyfile` | TLS und Weiterleitung an Keycloak und Backend |
| `generate-env.sh` | Schreibt `.env` mit Hostname und zufälligen Passwörtern |
| `.env` | Hostname, Image-Tag, Passwörter und Secrets; nur auf dem Server, nicht im Repo |

## Voraussetzungen

- Ein Linux-Server, die Befehle unten sind für **Ubuntu 24.04 LTS** geschrieben (Debian 12
  geht genauso). Richtwert: 2 GB RAM, besser 4 GB. Keycloak allein braucht rund ein
  halbes Gigabyte.
- In der Firewall des Anbieters offen: 22/tcp (SSH), 80/tcp, 443/tcp und 443/udp
  (HTTP/3). Sonst nichts.
- Ein Name, der auf den Server zeigt. Mit eigener Domain ein A-Eintrag. Ohne Domain geht
  [sslip.io](https://sslip.io): `203-0-113-7.sslip.io` löst auf `203.0.113.7` auf, und
  Let's Encrypt stellt dafür ein Zertifikat aus. `generate-env.sh` macht den Namen aus
  der IP.
- Die Images in ghcr.io. Sie entstehen erst, wenn die CI auf `main` grün durchläuft.
  Am einfachsten stellt man die vier Pakete auf GitHub unter *Package settings*
  öffentlich, dann braucht der Server keine Zugangsdaten. Bleiben sie privat, siehe
  [Erstes Aufsetzen](#erstes-aufsetzen).

## Server vorbereiten

Einmal pro Server, bevor Radish darauf kommt, in dieser Reihenfolge. Platzhalter:
`<admin>` ist dein eigener Benutzername auf dem Server, `<server>` seine IP oder sein
Name. „Eigener Rechner“ heißt dein Laptop, alles andere läuft auf dem Server.

Am Ende gibt es auf dem Server diese Benutzer:

| Benutzer | Wofür | Rechte |
|---|---|---|
| `<admin>` | Anmelden per SSH, den Server und die Container verwalten | `sudo`; per SSH nur mit Schlüssel |
| `radish` | Besitzt den Checkout unter `/opt/radish` und darin `.env` | kein Login, kein Passwort, kein `sudo` |
| `root` | – | gesperrt: keine Anmeldung per SSH, kein Passwort |

- **Niemand kommt in die Gruppe `docker`.** Wer den Docker-Daemon bedienen darf, kann
  sich jederzeit einen Container mit dem Dateisystem des Hosts starten und ist damit
  root. Docker-Befehle laufen deshalb nur über `sudo` und werden so protokolliert
  (`/var/log/auth.log`). Den Schritt „Manage Docker as a non-root user“ aus der
  Docker-Doku also auslassen.
- **`radish` statt root für die Dateien.** `git` und `generate-env.sh` laufen als
  `radish`, nicht als root, und `.env` (Modus 600) kann außer `radish` nur root lesen.
  `<admin>` kommt in die Gruppe `radish`, um im Checkout lesen zu können, an die
  Secrets aber nur mit `sudo`.

### 1. Eigenen Benutzer anlegen

Als root, mit dem Zugang, den der Anbieter mitgibt (Passwort oder ein dort
hinterlegter Schlüssel). Diese Sitzung bis zum Ende von Schritt 3 offen lassen:

```bash
ssh root@<server>
```

```bash
adduser <admin>
```

```bash
usermod -aG sudo <admin>
```

Das Passwort, das `adduser` abfragt, brauchst du später für `sudo` und für die
Notfall-Konsole im Webportal des Anbieters, nicht für SSH. Also ein langes, eigenes.

### 2. SSH-Schlüssel hinterlegen

Auf dem eigenen Rechner; gibt es dort noch keinen Schlüssel, erst
`ssh-keygen -t ed25519`. Dann:

```bash
ssh-copy-id -i ~/.ssh/id_ed25519.pub <admin>@<server>
```

`ssh-copy-id` meldet sich einmal mit dem Passwort von `<admin>` an und hängt den
**öffentlichen** Schlüssel (`.pub`) an `~/.ssh/authorized_keys` auf dem Server an. Der
private Schlüssel verlässt deinen Rechner nicht.

Scheitert es mit `Permission denied (publickey)`, nimmt der Server schon jetzt keine
Passwörter an – so richten manche Anbieter ihn ein, wenn beim Anlegen ein Schlüssel
hinterlegt wurde. Dann den Schlüssel in der root-Sitzung von Hand eintragen: auf dem
eigenen Rechner `cat ~/.ssh/id_ed25519.pub` und die eine Zeile kopieren, auf dem Server

```bash
install -d -m 700 -o <admin> -g <admin> /home/<admin>/.ssh
```

```bash
echo '<die Zeile aus id_ed25519.pub>' >> /home/<admin>/.ssh/authorized_keys
```

```bash
chown <admin>:<admin> /home/<admin>/.ssh/authorized_keys && chmod 600 /home/<admin>/.ssh/authorized_keys
```

Die Rechte sind wichtig: ist `.ssh` oder die Datei für andere schreibbar, übergeht der
SSH-Server den Schlüssel stillschweigend.

Testen, in einem **neuen** Terminal auf dem eigenen Rechner:

```bash
ssh <admin>@<server>
```

Es darf kein Server-Passwort mehr kommen. Eine Frage nach der „passphrase“ ist das
Passwort des Schlüssels selbst und wird nur lokal geprüft; auf dem Mac merkt es sich der
Schlüsselbund mit `ssh-add --apple-use-keychain ~/.ssh/id_ed25519`. In dieser Sitzung
noch `sudo -v` – das fragt nach dem Passwort von `<admin>`. Ab hier alles als
`<admin>`.

#### Wenn doch nach dem Server-Passwort gefragt wird

Erst den Wortlaut ansehen: `Enter passphrase for key '…'` ist die Passphrase des
Schlüssels, dann ist alles in Ordnung. `<admin>@<server>'s password:` ist das
Server-Passwort, der Schlüssel wurde also nicht genommen. Den Schlüssel gibt es nur auf
dem Rechner, auf dem `ssh-keygen` lief; ein anderer Rechner braucht einen eigenen
Schlüssel und ein eigenes `ssh-copy-id`.

Auf dem eigenen Rechner zeigt

```bash
ssh -v -o PreferredAuthentications=publickey <admin>@<server> 2>&1 | grep -E 'Offering|accepts|denied'
```

welchen Schlüssel `ssh` anbietet und ob der Server ihn nimmt:

- **Keine Zeile `Offering public key` mit deinem Schlüssel:** `ssh` probiert von sich
  aus nur die Standardnamen (`~/.ssh/id_ed25519`, `id_rsa` …) und was im Agent liegt.
  Ein Schlüssel mit eigenem Namen bleibt liegen. Abhilfe: `ssh -i ~/.ssh/<name>
  <admin>@<server>`, oder dauerhaft in `~/.ssh/config`:

  ```
  Host radish
    HostName <server>
    User <admin>
    IdentityFile ~/.ssh/<name>
    IdentitiesOnly yes
  ```

  Danach reicht `ssh radish`.
- **`Offering public key: …` mit deinem Schlüssel, aber kein `Server accepts key`:** Der
  Server lehnt ihn ab. Weiter auf dem Server, mit Passwort angemeldet.

Auf dem Server liegt der Schlüssel beim Benutzer, für den `ssh-copy-id` lief – nach
`ssh-copy-id root@<server>` also bei root, nicht bei `<admin>`. Vergleichen:
`ssh-keygen -lf ~/.ssh/authorized_keys` auf dem Server gegen
`ssh-keygen -lf ~/.ssh/<name>.pub` auf dem eigenen Rechner; der `SHA256:…`-Wert muss
gleich sein. Fehlt er, `ssh-copy-id` mit dem richtigen Benutzer wiederholen. Ist er da,
sagt das Log des SSH-Servers, warum er ihn übergeht:

```bash
sudo journalctl -u ssh -n 20 --no-pager
```

- `Authentication refused: bad ownership or modes for directory /home/<admin>` (oder
  `… for file …/authorized_keys`): für andere schreibbar. `chmod o-w ~` bzw.
  `chmod 700 ~/.ssh && chmod 600 ~/.ssh/authorized_keys`.
- `Could not open user '<admin>' authorized keys …: Permission denied`: `.ssh` gehört
  root, etwa nach dem Weg von Hand ohne `chown`. `sudo chown -R <admin>:<admin> ~/.ssh`.

### 3. Root abschalten und nur Schlüssel zulassen

**SSH:** eine eigene Datei mit `sudo nano /etc/ssh/sshd_config.d/10-radish.conf`, für
`<admin>` deinen Benutzernamen eingesetzt:

```
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
AllowUsers <admin>
```

- `PermitRootLogin no`: root kommt per SSH nicht mehr hinein, auch nicht mit Schlüssel.
- `PasswordAuthentication no` und `KbdInteractiveAuthentication no`: keine Passwörter
  mehr über SSH, für niemanden – nur Schlüssel. Das zweite schließt den Weg, auf dem
  SSH ein Passwort über PAM abfragt.
- `AllowUsers <admin>`: nur dieser Benutzer darf sich überhaupt per SSH anmelden. Ein
  weiterer Admin kommt später mit Leerzeichen dahinter.
- Die `10-` im Namen: `sshd` nimmt bei jeder Einstellung den ersten Wert, den es findet,
  und liest die Dateien in `sshd_config.d/` alphabetisch. So gewinnt diese Datei gegen
  Dateien des Anbieters wie `50-cloud-init.conf`, die oft
  `PasswordAuthentication yes` setzen.

Prüfen, ob die Datei gültig ist und was am Ende wirklich gilt. `sshd -t` prüft nur und
gibt ohne Fehler nichts aus; übernommen wird erst mit dem `reload` weiter unten.

```bash
sudo sshd -t
```

```bash
sudo sshd -T | grep -Ei '^(permitrootlogin|passwordauthentication|kbdinteractiveauthentication|allowusers) '
```

Erwartet: `permitrootlogin no`, `passwordauthentication no`,
`kbdinteractiveauthentication no`, `allowusers <admin>`. Steht dort etwas anderes,
setzt eine Datei, die alphabetisch vor `10-radish.conf` kommt, den Wert – dort ändern.
Dann übernehmen; bestehende Sitzungen bleiben dabei offen:

```bash
sudo systemctl reload ssh
```

**Testen, bevor eine Sitzung zugeht** – vom eigenen Rechner, in einem weiteren
Terminal:

```bash
ssh <admin>@<server>
```

klappt wie in Schritt 2,

```bash
ssh root@<server>
```

endet mit `Permission denied`, und

```bash
ssh -o PubkeyAuthentication=no <admin>@<server>
```

endet mit `Permission denied (publickey)`, ohne nach einem Passwort zu fragen. Erst wenn
alle drei so ausgehen, die root-Sitzung aus Schritt 1 schließen. Sonst sperrt man sich
aus.

**Root-Passwort sperren:** Danach hat root gar kein brauchbares Passwort mehr, auch
nicht für die Notfall-Konsole des Anbieters. Wer root-Rechte braucht, geht über
`<admin>` und `sudo`.

```bash
sudo passwd -l root
```

`sudo passwd -S root` zeigt danach ein `L` (locked). Geht SSH einmal gar nicht, bleibt
die Notfall-Konsole im Webportal des Anbieters: dort als `<admin>` mit Passwort anmelden
und `sudo` benutzen.

### 4. Dienstbenutzer `radish` anlegen

```bash
sudo adduser --system --group --no-create-home --home /opt/radish --shell /usr/sbin/nologin radish
```

```bash
sudo install -d -o radish -g radish -m 750 /opt/radish
```

```bash
sudo usermod -aG radish <admin>
```

Die Gruppe gilt ab der nächsten Anmeldung. `radish` bekommt kein Passwort und keine
Shell; `AllowUsers` aus Schritt 3 hält ihn zusätzlich von SSH fern.

### 5. Firewall

Zusätzlich zur Firewall des Anbieters `ufw` auf dem Server: nur SSH, HTTP und HTTPS.

```bash
sudo ufw default deny incoming
```

```bash
sudo ufw default allow outgoing
```

```bash
sudo ufw allow OpenSSH
```

```bash
sudo ufw allow 80/tcp
```

```bash
sudo ufw allow 443/tcp
```

```bash
sudo ufw allow 443/udp
```

```bash
sudo ufw enable
```

Docker trägt veröffentlichte Ports an `ufw` vorbei ein, `ufw` schützt sie also nicht.
Die Compose-Datei veröffentlicht deshalb nur, was ohnehin öffentlich sein soll (80 und
443), und Keycloak nur auf `127.0.0.1`. Wer dort einen Port hinzufügt, macht ihn
öffentlich, egal was `ufw` sagt.

### 6. Updates

Ubuntu spielt Sicherheitsupdates mit `unattended-upgrades` selbst ein (ist das Paket
nicht da: `sudo apt install unattended-upgrades`). Docker kommt aus Dockers eigener
Paketquelle, die das nicht abdeckt – dafür regelmäßig:

```bash
sudo apt update && sudo apt upgrade
```

### 7. Docker installieren

Aus Dockers eigener Paketquelle nach der offiziellen Anleitung, Abschnitt „Install using
the apt repository“: <https://docs.docker.com/engine/install/ubuntu/>. Gebraucht werden
die Pakete `docker-ce`, `docker-ce-cli`, `containerd.io`, `docker-buildx-plugin` und
`docker-compose-plugin`. Nicht das Skript `get.docker.com` – die Doku rät selbst davon
ab, es auf Servern im Betrieb zu benutzen.

### 8. Docker einstellen

`/etc/docker/daemon.json` mit diesem Inhalt anlegen (zum Beispiel mit
`sudo nano /etc/docker/daemon.json`):

```json
{
  "live-restore": true,
  "no-new-privileges": true,
  "log-driver": "local",
  "log-opts": {
    "max-size": "20m",
    "max-file": "5"
  }
}
```

- `live-restore`: die Container laufen weiter, während Docker selbst neu startet, etwa
  bei einem Update.
- `no-new-privileges`: gilt dann für jeden Container auf dem Server, auch für einen, den
  man von Hand startet. Die Compose-Datei setzt es für ihre Dienste ohnehin.
- `log-driver`/`log-opts`: Logs mit Rotation, höchstens 100 MB je Container. Ohne das
  wachsen sie, bis die Platte voll ist.

Danach Docker neu starten und dafür sorgen, dass es beim Booten startet. Die Container
selbst kommen dann über ihre Restart-Policy (`unless-stopped`) von allein wieder.

```bash
sudo systemctl restart docker
```

```bash
sudo systemctl enable docker
```

`sudo docker info` zeigt danach `Logging Driver: local` und `Live Restore Enabled: true`.

**Warum nicht Docker im Rootless-Modus?** Der wäre noch strenger, weil auch der Daemon
nicht als root läuft. Er kann aber ohne Eingriff in den Kernel nicht auf die Ports 80
und 443, und mit der Standard-Portweiterleitung sieht Caddy nicht die echten Adressen
der Besucher. Hier deshalb der normale Daemon, an den nur `sudo` herankommt, und
Container ohne Rechte.

## Erstes Aufsetzen

Den Checkout als `radish`:

```bash
sudo -u radish git clone https://github.com/Philipp-Co/radish.git /opt/radish
```

```bash
cd /opt/radish/deploy
```

```bash
sudo -u radish ./generate-env.sh 203.0.113.7
```

Statt der IP geht auch eine eigene Domain (`sudo -u radish ./generate-env.sh
radish.example.de`). In `.env` lässt sich danach `RADISH_IMAGE_TAG` von `latest` auf
einen festen Stand setzen, z.B. `sha-<commit>` – dann ändert sich nichts ungefragt.
Bearbeiten mit `sudo -u radish nano .env`.

Sind die Pakete in ghcr.io privat, einmal anmelden, mit einem Token, das nur
`read:packages` darf. Docker legt es unverschlüsselt in `/root/.docker/config.json` ab.

```bash
sudo docker login ghcr.io -u <github-benutzer>
```

Dann die Images holen und starten:

```bash
sudo docker compose pull
```

```bash
sudo docker compose up -d
```

Beim ersten Start legt Keycloak den Realm an, der game-server wartet, bis Keycloak und
Backend bereit sind. `sudo docker compose ps` zeigt alle Dienste als `running` bzw.
`healthy`, `backend-migrate` als beendet. Ob Caddy das Zertifikat bekommen hat, steht in
`sudo docker compose logs caddy`.

Was von außen offen ist, zeigt:

```bash
sudo ss -tulpn
```

Auf allen Adressen nur 22, 80 und 443; 8081 nur auf `127.0.0.1`.

### Startdaten laden

Die Datenbank ist danach leer, ohne Gelände, Einheitenbilder und Karten lässt sich kein
Spiel starten. Die Startdaten stehen in `seed.sql`, einem Daten-Dump der Kataloge, den
`scripts/db-dump-seed.sh` aus der Entwicklungsdatenbank schreibt (siehe README in der
Wurzel, Abschnitt „Startdaten“). Er liegt weder im Repository noch in einem Image und
kommt von Hand auf den Server, einmal, nachdem `docker compose up` die Tabellen angelegt
hat.

Vom eigenen Rechner in dein Home-Verzeichnis auf dem Server:

```bash
scp seed.sql <admin>@<server>:
```

Auf dem Server aus `/opt/radish/deploy` mit `psql` im Datenbank-Container laden:

```bash
sudo docker compose exec -T -e PGOPTIONS='-c search_path=radish' db psql -U radish_owner -d radish -v ON_ERROR_STOP=1 --single-transaction < ~/seed.sql
```

- `-T` und `< ~/seed.sql`: Die Datei liest deine Shell und reicht sie an `psql` weiter;
  in den Container kopiert werden muss sie nicht.
- `radish_owner`: Ihm gehören die Tabellen, und der Dump setzt auch die Zähler der IDs
  (`setval`) – das darf `radish_app` nicht. Ein Passwort braucht es im Container nicht.
- `PGOPTIONS='-c search_path=radish'`: Die Tabellen stehen im Dump ohne Schema; so landen
  sie im Schema `radish`. Ohne das meldet `psql` `relation "api_effect" does not exist`.
- `ON_ERROR_STOP` und `--single-transaction`: alles oder nichts. Bricht etwas ab – etwa
  weil schon Daten da sind (`duplicate key value violates unique constraint`) –, bleibt
  die Datenbank, wie sie war.

Prüfen, dann die Datei löschen:

```bash
sudo docker compose exec db psql -U radish_owner -d radish -c 'SELECT count(*) FROM radish.api_gamemap'
```

```bash
rm ~/seed.sql
```

Das ist ein Schritt für die leere Datenbank. Später pflegst du die Kataloge auf dem
Server im Admin-Bereich (Rolle `Radish-Admin`); was sich lokal ändert, kommt nicht von
selbst hinüber.

### Anmelden

Unter `https://<RADISH_HOST>/` mit `radish-admin` und dem `RADISH_ADMIN_PASSWORD` aus
`.env` (`sudo grep RADISH_ADMIN_PASSWORD /opt/radish/deploy/.env`) – das ist der
Adminbereich, spielen kann dieses Konto nicht (keine Rolle „Player“). Spieler
registrieren sich auf der Login-Seite selbst. Testkonten gibt es auf dem Server nicht.

## Keycloak-Admin-Konsole

Nur über einen SSH-Tunnel, vom eigenen Rechner:

```bash
ssh -L 8081:127.0.0.1:8081 <admin>@<server>
```

Dann im Browser `http://localhost:8081/admin/`, Benutzer `admin`, Passwort
`RADISH_KEYCLOAK_ADMIN_PASSWORD` aus `.env`. Keycloak hält diesen Admin für vorläufig
und rät, in der Konsole einen dauerhaften anzulegen.

Den Realm liest Keycloak nur beim allerersten Start aus dem Image. Was danach geändert
werden soll – Redirect-URIs nach einem neuen Hostnamen, ein neues Passwort für
`radish-admin`, Mailversand –, geht über die Konsole.

### Token des Backends für die Instanz-API nachziehen

Die Instanz-API des game-servers nimmt nur ein Token des Backends an (Service-Account des
Clients `radish-backend`, Rolle `Technischer-User-Backend`, Audience `radish-game-server`).
Ein Realm, der vor dieser Änderung angelegt wurde, kennt das noch nicht. Ohne die
Schritte hier scheitert jeder Spielstart, das Backend meldet dann „Kein Token fuer Instanz …“
oder die Instanz antwortet mit 401. Deshalb **vor** dem Wechsel auf die neuen Images, im
Realm `radish`:

1. *Realm roles → Create role*: Name `Technischer-User-Backend`.
2. *Clients → radish-backend → Settings → Capability config*: *Service accounts roles*
   einschalten, *Save*.
3. *Clients → radish-backend → Service accounts roles → Assign role*: nach Realm-Rollen
   filtern, `Technischer-User-Backend` zuweisen.
   - Die Tabelle im Reiter zeigt nur schon zugewiesene Rollen; die neue Rolle steht dort
     erst nach dem Zuweisen.
   - Der Dialog hinter *Assign role* steht anfangs auf *Filter by clients* und zeigt nur
     Client-Rollen. Das Auswahlfeld oben links auf *Filter by realm roles* umstellen (in
     manchen Versionen ist *Assign role* ein Menü, dann *Realm roles*), Haken bei
     `Technischer-User-Backend`, *Assign*.
4. *Clients → radish-backend → Client scopes → radish-backend-dedicated → Configure a new
   mapper → By configuration → Audience*: Name `audience-radish-game-server`, *Included
   Client Audience* `radish-game-server`, *Add to access token* an, *Add to ID token* aus,
   *Save*.
   - `radish-backend-dedicated` steht nicht unter *Client scopes* im linken Menü (das
     zeigt nur die realmweiten Scopes), sondern im Reiter *Client scopes* auf der Seite des
     Clients, als erste Zeile („Dedicated scope and mappers for this client“).
   - *By configuration*, nicht *From predefined mappers*: dort gibt es nur „audience
     resolve“, und der setzt die Audience nicht fest auf `radish-game-server`.
   - *Included Client Audience* ist eine Suchauswahl. `radish-game-server` eintippen
     **und den Eintrag in der aufklappenden Liste anklicken**; nur getippt wird nichts
     gespeichert, und der Mapper fügt keine Audience hinzu.

Was die Fehlermeldung beim Spielstart über einen fehlenden Schritt sagt:

| Meldung | Fehlt |
|---|---|
| „Kein Token fuer Instanz …“ | Schritt 2 (Service-Account aus) |
| 401 `Token abgelehnt: Audience doesn't match` | Schritt 4, meist *Included Client Audience* leer |
| 403 `Erfordert die Keycloak-Rolle 'Technischer-User-Backend'.` | Schritt 3 |

Nach einem 401 verwirft das Backend sein Token und holt beim nächsten Start ein neues;
ein Neustart ist dafür nicht nötig. Nach einem 403 hält es das alte Token bis zum Ablauf
(wenige Minuten) oder bis `sudo docker compose restart backend`.

Ein neu aufgesetzter Server bringt das aus dem Image mit.

## Aktualisieren

Die CI schiebt jeden grünen Stand von `main` als `sha-<commit>` und `latest`. Aus
`/opt/radish/deploy`:

```bash
sudo -u radish git pull
```

Neuen Tag eintragen (`sudo -u radish nano .env`, `RADISH_IMAGE_TAG`), dann:

```bash
sudo docker compose pull
```

```bash
sudo docker compose up -d
```

`git pull` holt Compose-Datei und Caddyfile. Die Migrationen laufen von selbst
(`backend-migrate` vor dem Backend). Alle vier Images müssen aus derselben Revision
stammen. Alte Images räumt `sudo docker image prune` weg.

## Sichern

Alle Daten, die der Anwendung und die von Keycloak, stehen in der einen Datenbank. Ein
Dump enthält beide Schemas, also auch die Passwort-Hashes der Spieler – deshalb nur für
dich lesbar (`umask 077`) und in dein Home-Verzeichnis:

```bash
(umask 077; sudo docker compose exec -T db pg_dump -U radish radish > ~/radish-$(date +%F).sql)
```

Dazu `.env`: ohne die Passwörter darin passt das Volume zu nichts mehr. Nur ein Schema
sichern geht mit `-n radish` bzw. `-n keycloak`.

## Gut zu wissen

- **Passwörter in `.env` gelten ab dem ersten Start.** Die Datenbank legt ihre
  Benutzer nur auf einem leeren Volume an, Keycloak liest Secrets und Admin-Passwort nur
  beim ersten Import. Ein später geändertes Passwort muss man auch dort ändern
  (`ALTER ROLE` bzw. Admin-Konsole). `generate-env.sh` überschreibt deshalb keine
  vorhandene `.env`.
- **Neuer Hostname:** `RADISH_HOST` in `.env` ändern, `sudo docker compose up -d`, und
  in der Admin-Konsole bei den Clients `radish-web` und `radish-backend` die
  Redirect-URIs und Web Origins anpassen.
- **Kein Mailversand eingerichtet.** „Passwort vergessen“ und E-Mail-Bestätigung
  brauchen SMTP (Admin-Konsole, Realm `radish`, *Realm settings → Email*).
- **Geteilte Instanz:** Anwendung und Keycloak teilen sich Speicher, Verbindungen und
  die Postgres-Version. Keycloaks Verbindungspool ist deshalb auf 20 begrenzt
  (`KC_DB_POOL_MAX_SIZE`), Postgres nimmt 100 an.
- **Alles neu:** `sudo docker compose down -v` löscht die Datenbank (Spieler, Armeen und
  Keycloak-Konten zusammen) und die Zertifikate.

## Keycloak-Realm härten

Die Admin-Konsole ist von außen nicht erreichbar (Caddyfile), die Login- und
Registrierungsseite des Realms `radish` aber schon – dort greift ein Angreifer an. Der
Realm aus dem Image kommt ohne Schutz gegen Passwort-Raten, ohne Passwort-Regeln und
ohne Protokoll. Das wird einmal nach dem ersten Start in der Admin-Konsole nachgeholt
(Tunnel wie unter „Keycloak-Admin-Konsole“), danach bleibt es in der Datenbank.

Zuerst links oben im Realm-Auswahlfeld `radish` wählen – nicht `master`. Jeder Schritt
endet mit *Save*.

### 1. Schutz gegen Passwort-Raten

*Realm settings → Security defenses → Brute force detection*:

| Feld | Wert |
|---|---|
| Brute Force Mode | Lockout temporarily |
| Max login failures | 5 (vorgegeben sind 30) |
| Wait increment | 1 Minute |
| Max wait | 15 Minuten |
| Failure reset time | 12 Stunden |

Die übrigen Felder bleiben, wie sie sind. Nach 5 falschen Passwörtern ist das Konto
eine Minute gesperrt, bei weiteren Fehlversuchen länger, höchstens 15 Minuten. Nach 12
Stunden ohne Fehlversuch zählt Keycloak wieder von vorn.

Bewusst nicht *Lockout permanently*: Dann könnte jeder einen Spieler dauerhaft
aussperren, indem er für dessen Namen absichtlich falsche Passwörter eingibt. Ein
gesperrtes Konto lässt sich unter *Users → (Benutzer)* wieder freigeben.

Dasselbe lohnt sich im Realm `master` für den Admin der Konsole.

### 2. Passwort-Regeln

*Authentication → Policies → Password policy → Add policy*, nacheinander:

- *Minimum Length*: 12
- *Not Username*
- *Not Email*

Die Regeln gelten für jedes neue oder geänderte Passwort, also bei der Registrierung
und bei „Passwort ändern“. Vorhandene Konten behalten ihr Passwort, bis es das nächste
Mal geändert wird.

### 3. Protokoll

*Realm settings → Events*:

- *User events settings*: *Save events* an, *Expiration* 30 Tage. Keycloak hält dann
  Logins, Fehlversuche und Registrierungen fest.
- *Admin events settings*: *Save events* an, *Include representation* aus, *Expiration*
  30 Tage. Das hält jede Änderung fest, die jemand in der Konsole am Realm vornimmt.
  Mit *Include representation* stünde zusätzlich der ganze geänderte Datensatz im
  Protokoll – unnötig viel.

Lesen lässt sich beides links im Menü unter *Events*. Die Einträge enthalten
IP-Adressen und Benutzer-IDs, deshalb die Frist: Keycloak löscht ältere Einträge selbst.

### 4. E-Mail-Bestätigung (nur mit Mailversand)

*Realm settings → Login → Verify email*: Neue Konten müssen ihre Adresse bestätigen,
bevor sie sich anmelden können. Das bremst massenhaft angelegte Konten, braucht aber
SMTP (*Realm settings → Email*), und das ist bisher nicht eingerichtet (siehe „Gut zu
wissen“). Ohne Mailversand kommt dann niemand mehr ins Spiel – also erst SMTP, dann
dieser Schalter.
