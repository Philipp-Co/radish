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
- **Anfragen ans Backend haben höchstens 25 MB**, größere lehnt Caddy mit 413 ab (`max_size`
  in der `Caddyfile`). Das Backend begrenzt darunter selbst: Anhänge im Forum auf 5 MB,
  Bilder der Admins auf 16 MB (`SPRITE_IMAGE_BYTES_MAX`). Sollen die größer werden, muss
  zuerst diese Grenze steigen.
- **Gehärtete Container.** Keiner kann sich mehr Rechte verschaffen
  (`no-new-privileges`), keiner hat Linux-Capabilities außer den paar, die Caddy und
  Postgres zum Start brauchen, und alle rotieren ihre Logs (`x-gehaertet` in der
  Compose-Datei).
- Das Frontend kennt keine Keycloak-Adresse aus dem Build. Es lädt sie beim Start unter
  `/config.json` vom Backend, das sie aus `RADISH_KEYCLOAK_BASE_URL` nimmt.
- Die Images kommen fertig aus ghcr.io. Die CI baut sie bei jedem grünen Push auf `main`:
  `radish-backend`, `radish-backend-migrate`, `radish-game-server`, `radish-keycloak`
  (Produktionsmodus, gehärteter Realm ohne Testkonten, siehe `docker/keycloak/Dockerfile`)
  und `radish-keycloak-config` (gleicht den Realm bei jedem Start ab, siehe
  „Keycloak-Realm“).

| Datei | Was |
|---|---|
| `docker-compose.yaml` | Alle Dienste für den Server |
| `Caddyfile` | TLS und Weiterleitung an Keycloak und Backend |
| `keycloak/` | Skripte für den laufenden Keycloak: Benutzer und Rollen anzeigen, Rolle zuweisen, Mailserver einrichten, `kcadm.sh` mit Anmeldung |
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

Beim ersten Start legt Keycloak den Realm an, `keycloak-config` gleicht ihn ab, und der
game-server wartet, bis Keycloak und Backend bereit sind. `sudo docker compose ps` zeigt
alle Dienste als `running` bzw. `healthy`, `backend-migrate` und `keycloak-config` als
beendet. Ob Caddy das Zertifikat bekommen hat, steht in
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

Zuletzt das Backend neu starten. Es hält selten geänderte Seiten im Speicher, und was `psql` schreibt, sieht es
nicht: Hat vorher jemand das leere Forum geöffnet, bliebe es sonst bis zu 30 Tage leer.

```bash
sudo docker compose restart backend
```

Das ist ein Schritt für die leere Datenbank. Später pflegst du die Kataloge auf dem
Server im Admin-Bereich (Rolle `Radish-Admin`), den Armeekatalog mit der Rolle `Admin-Armee`, die Topics und die
Regelseite des Forums im Forum selbst (Rolle `Admin-Forum`), Banner, Bilder und Texte der Fraktionen mit der Rolle
`Admin-Fluff`; was sich lokal ändert, kommt nicht von selbst hinüber. `Admin-Armee` und `Admin-Fluff` hat anfangs
niemand, auch `radish-admin` nicht: siehe „Benutzer und Rollen im Terminal“.

### Anmelden

Unter `https://<RADISH_HOST>/` mit `radish-admin` und dem `RADISH_ADMIN_PASSWORD` aus
`.env` (`sudo grep RADISH_ADMIN_PASSWORD /opt/radish/deploy/.env`) – das ist der
Adminbereich, spielen kann dieses Konto nicht (keine Rolle „Player“). Spieler
registrieren sich auf der Login-Seite selbst. Testkonten gibt es auf dem Server nicht.

### Impressum, Datenschutz und Lizenzen ausfüllen

Als `radish-admin` angemeldet lassen sich die Seiten direkt ändern (Links in der Fußzeile).
Das ist einmal nötig, auch nach dem Aktualisieren eines Servers, der diese Seiten noch mit
festem Inhalt hatte:

- **`/impressum`:** Alle Werte sind anfangs leer.
- **`/datenschutz`:** Name und E-Mail des Datenschutzbeauftragten sind anfangs leer. Die übrigen
  Texte stehen im Frontend.
- **`/lizenzen`:** Die Liste kommt mit den Startdaten. Auf einem Server, der schon läuft, ist sie
  leer: Dort jeden Eintrag von Hand hinzufügen, ebenso später jede neue Bibliothek oder Schrift.

## Keycloak-Admin-Konsole

Nur über einen SSH-Tunnel, vom eigenen Rechner:

```bash
ssh -L 8081:127.0.0.1:8081 <admin>@<server>
```

Dann im Browser `http://localhost:8081/admin/`, Benutzer `admin`, Passwort
`RADISH_KEYCLOAK_ADMIN_PASSWORD` aus `.env`. Keycloak hält diesen Admin für vorläufig
und rät, in der Konsole einen dauerhaften anzulegen.

In der Konsole ändert man nur noch, was nicht im Repo steht: Spieler-Konten, das Passwort
von `radish-admin`, den Mailversand. Realm-Einstellungen, Clients und Rollen gleicht
`keycloak-config` bei jedem Start mit dem Image ab (siehe „Keycloak-Realm“); eine Änderung
an denen aus dem Repo ist beim nächsten `docker compose up` wieder weg.

### Benutzer und Rollen im Terminal

Ohne Browser geht es mit den Skripten unter `deploy/keycloak/`, aus `/opt/radish/deploy`.
Sie rufen `kcadm.sh` im Keycloak-Container auf, melden sich als `admin` mit
`RADISH_KEYCLOAK_ADMIN_PASSWORD` aus `.env` an und löschen das Token danach wieder.

Vorhandene Rollen anzeigen:

```bash
sudo ./keycloak/list-roles.sh
```

Benutzer anzeigen (Benutzername, E-Mail-Adresse, ob das Konto aktiv ist). Mit einem Teil des
Benutzernamens, der E-Mail-Adresse oder des Namens dahinter kommen nur die passenden:

```bash
sudo ./keycloak/list-users.sh
```

Rolle zuweisen; danach zeigt das Skript die Rollen der Person. Sie braucht ein Konto,
registriert sich also zuerst selbst:

```bash
sudo ./keycloak/assign-role.sh <benutzer> Admin-Forum
```

`Player` steht dort nicht einzeln, sondern steckt in `default-roles-radish`. Die neue Rolle
steht erst im nächsten Token; der Benutzer meldet sich dafür neu an. Bei Spielern und
`radish-admin` bleibt eine so vergebene Rolle erhalten, `keycloak-config` fasst Benutzer
nicht an. Die Rollen der Service-Accounts (`service-account-radish-backend`,
`service-account-radish-game-server`) gleicht es dagegen bei jedem Start ab; eine Änderung
dort gehört in `docker/keycloak/realm-radish.json`.

#### Alles andere: `kcadm.sh`

`keycloak/kcadm.sh` nimmt jeden Befehl von `kcadm.sh` und übernimmt nur die Anmeldung und
das Aufräumen. Eine Rolle wieder entziehen:

```bash
sudo ./keycloak/kcadm.sh remove-roles -r radish --uusername <benutzer> --rolename Admin-Forum
```

Wer eine Rolle hat:

```bash
sudo ./keycloak/kcadm.sh get roles/Admin-Forum/users -r radish --fields username
```

Eine neue Rolle anlegen:

```bash
sudo ./keycloak/kcadm.sh create roles -r radish -s name=<rolle> -s 'description=<beschreibung>'
```

`Role with name … already exists` heißt: Es gibt sie schon, nichts zu tun. Der Name muss
Zeichen für Zeichen stimmen, auch in Groß- und Kleinschreibung: Nach ihm prüft das Backend.
Eine von Hand angelegte Rolle und ihre Zuweisungen lässt `keycloak-config` stehen. Sie fehlt
aber auf jedem neu aufgesetzten Server. Eine Rolle, die radish braucht, gehört deshalb immer
auch in `docker/keycloak/realm-radish.json`. Was eine Rolle darf, steht in
[docs/rollen-und-berechtigungen.md](../docs/rollen-und-berechtigungen.md).

### Mailversand einrichten

Für „Passwort vergessen“ und die E-Mail-Bestätigung braucht Keycloak einen Mailserver. Die
Zugangsdaten kommen vom Mail-Anbieter; aus `/opt/radish/deploy`:

```bash
sudo ./keycloak/configure-smtp.sh <host> <port> <absender> <benutzer>
```

Zum Beispiel `smtp.example.de 587 radish@example.de radish@example.de`. Das Passwort fragt
das Skript ab, es landet nicht in der History. Ohne `<benutzer>` meldet sich Keycloak am
Mailserver nicht an. Verschlüsselt wird immer: Port 465 mit TLS ab dem Verbindungsaufbau,
jeder andere mit STARTTLS; bietet der Server das nicht an, geht keine Mail hinaus.

Das Skript prüft nicht, ob die Angaben stimmen. Zum Ausprobieren auf der Anmeldeseite mit
einem eigenen Konto „Passwort vergessen“ benutzen. Kommt nichts an, steht der Grund im Log:

```bash
sudo docker compose logs keycloak --since 10m
```

Bei einem Timeout sperrt oft der Anbieter des Servers ausgehende Mail-Ports; dann den
anderen Port (587 oder 465) versuchen oder dort freischalten lassen.

Einmal genügt: Die Angaben stehen in der Datenbank, `keycloak-config` lässt sie stehen. Ein
neuer Aufruf ersetzt sie. Das Mail-Passwort liegt damit auch in jeder Sicherung der
Datenbank.

## Keycloak-Realm

Der Realm `radish` entsteht beim allerersten Start aus dem Image (`--import-realm`), samt
`radish-admin` und dem Passwort aus `RADISH_ADMIN_PASSWORD`. Danach liest Keycloak ihn nie
wieder aus dem Image. Deshalb läuft bei jedem `docker compose up` der Dienst
`keycloak-config` (`keycloak-config-cli`, Image `radish-keycloak-config`) und bringt den
Realm auf den Stand des Images, bevor Backend und game-server starten
(`docs/adrs/adr_1_keycloak-realm-abgleich-beim-start.md`):

| Gleicht ab | Lässt in Ruhe |
|---|---|
| Realm-Einstellungen samt Härtung (Brute-Force-Schutz, Passwortregel, Events) | Spieler-Konten und ihre Passwörter |
| Clients `radish-web`, `radish-backend`, `radish-game-server` samt Redirect-URIs und Secrets aus `.env` | `radish-admin` und sein Passwort |
| Realm-Rollen | Sitzungen und Events |
| Rollen der Service-Accounts von Backend und game-server | im Realm `master` alles außer dem Brute-Force-Schutz, auch den Admin und sein Passwort |
| im Realm `master` den Brute-Force-Schutz (dieselben Werte wie in `radish`) | |

Was in der Konsole an der linken Spalte geändert wird, überschreibt der nächste Start. Das
gilt für Clients und Rollen, die im Repo stehen; auch ein von Hand angelegter Mapper an einem
dieser Clients verschwindet. Ganze Clients und Rollen, die jemand von Hand anlegt, lässt der
Abgleich stehen. Er löscht nur, was er selbst angelegt hat und was aus dem Repo entfernt wurde.
Dauerhaft ändert man es in `docker/keycloak/realm-radish.json` bzw.
`docker/keycloak/realm-production.jq` und mit neuen Images.

Ob der Abgleich gelaufen ist:

```bash
sudo docker compose logs keycloak-config
```

Am Ende steht `keycloak-config-cli ran in …`. Schlägt er fehl, starten Backend und
game-server nicht; `sudo docker compose ps -a` zeigt `keycloak-config` dann mit einem
Exit-Code ungleich 0. Die häufigste Ursache ist `HTTP 401 Unauthorized`: Das Passwort des
Admins im Realm `master` stimmt nicht mehr mit `RADISH_KEYCLOAK_ADMIN_PASSWORD` in `.env`
überein, etwa weil es in der Konsole geändert wurde. Dann `.env` anpassen und
`sudo docker compose up -d`.

Der Brute-Force-Schutz in `master` zählt auch die Anmeldungen von `keycloak-config`.
Startet der Stack fünfmal mit falschem Passwort in `.env`, ist der Admin danach bis zu 15
Minuten gesperrt, auch für das richtige Passwort. Dann warten oder in der Konsole unter
*Users → admin* freigeben, falls man noch angemeldet ist.

### Erstes Update auf einen Server mit Abgleich

Ein Server, der vor dem Abgleich aufgesetzt wurde, bekommt beim ersten Start mit
`keycloak-config` alles, was bisher von Hand nachgezogen wurde: Härtung, Rolle
`Technischer-User-Backend`, Service-Account und Audience für die Instanz-API, den
abgeschalteten Browser-Flow von `radish-backend`. Ein Service-Account, der dabei oder
früher in der Konsole angelegt wurde, verliert die Standardrolle (und damit `Player`).
Vorher:

1. Datenbank sichern wie unter „Sichern“.
2. Prüfen, dass `RADISH_KEYCLOAK_ADMIN_PASSWORD` in `.env` das Passwort ist, mit dem man
   sich in der Konsole als `admin` im Realm `master` anmeldet. Wenn nicht: in `.env`
   eintragen.
3. Von Hand angelegte Mapper an den Clients von radish, die bleiben sollen, gehören
   vorher in `docker/keycloak/realm-radish.json`; sonst entfernt der Abgleich sie.
   Eigene Clients und Realm-Rollen lässt er stehen; was radish braucht, gehört trotzdem
   dorthin, sonst fehlt es auf einem neuen Server.

Dann wie unter „Aktualisieren“.

#### Abgleich bricht mit HTTP 500 ab: doppelter Mapper

So geschehen beim ersten Update eines bestehenden Servers (Dezember 2026). In
`sudo docker compose logs keycloak-config` steht:

```
Cannot update client 'radish game-server instance' in realm 'radish': HTTP 500 Internal Server Error
```

Backend und game-server starten dann nicht, die Seite ist nicht erreichbar. Die Ursache
steht nur im Log von Keycloak:

```bash
sudo docker compose logs keycloak --since 30m 2>&1 | grep -A3 " ERROR "
```

Dort steht `IllegalStateException: Duplicate key Client Host`. Diesen Mapper legt Keycloak
selbst an, zusammen mit `Client ID` und `Client IP Address`, sobald ein Client
Service-Accounts hat. Am Client des Fehlers steht einer davon zweimal. Keycloak sortiert
die Mapper beim Update nach Namen und bricht bei einem doppelten ab. Woher der zweite
kommt, ist nicht geklärt; im Repo steht er nicht.

Je doppeltem Namen einen Mapper löschen, ohne Admin-Konsole, mit `kcadm.sh` im
Keycloak-Container. Erst eine Shell öffnen:

```bash
sudo docker compose exec keycloak bash
```

Darin anmelden. Ohne `--password` fragt `kcadm.sh` nach dem Passwort aus
`RADISH_KEYCLOAK_ADMIN_PASSWORD`, so landet es nicht in der History:

```bash
K=/opt/keycloak/bin/kcadm.sh; C="--config /tmp/kcadm.config"
$K config credentials $C --server http://localhost:8080 --realm master --user admin
```

Die Mapper des Clients auflisten (bei einem anderen Client dessen `clientId` einsetzen):

```bash
ID=$($K get clients $C -r radish -q clientId=radish-game-server --fields id --format csv --noquotes)
$K get clients/$ID/protocol-mappers/models $C -r radish --fields id,name,protocolMapper
```

Je Name, der doppelt vorkommt, einen der beiden mit seiner `id` löschen, die Liste noch
einmal ansehen und aufräumen:

```bash
$K delete clients/$ID/protocol-mappers/models/<id> $C -r radish
```

```bash
rm /tmp/kcadm.config; exit
```

Danach `sudo docker compose up -d`. Der Abgleich endet dann mit
`keycloak-config-cli ran in …`, und Backend und game-server starten.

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

`git pull` holt Compose-Datei und Caddyfile. Eine geänderte `Caddyfile` liest Caddy erst
nach einem Neustart, `up -d` allein genügt dafür nicht:

```bash
sudo docker compose restart caddy
```

Die Migrationen laufen von selbst
(`backend-migrate` vor dem Backend), der Realm ebenso (`keycloak-config`, siehe
„Keycloak-Realm“). Alle fünf Images müssen aus derselben Revision
stammen. Alte Images räumt `sudo docker image prune` weg.

Postgres und Caddy stehen mit fester Version in `docker-compose.yaml`
([ADR 10](../docs/adrs/adr_10_abhaengigkeiten-fest-anpinnen.md)). Neue Versionen, auch
Sicherheitsupdates, kommen deshalb nur mit `git pull`, nicht allein mit
`docker compose pull`. Wechselt dabei die Version, legt `up -d` den Container neu an; bei
Postgres ist die Seite so lange kurz nicht erreichbar, die Daten bleiben im Volume.

**Chatnachrichten aus der Zeit vor dem Postfach (einmalig):** Seit Dezember 2026 löscht das Backend eine
Chatnachricht, sobald ihr Empfänger sie abgeholt hat, und nimmt je Empfänger höchstens 64 wartende an. Ältere
Nachrichten stehen noch alle in der Datenbank. Sie erschienen sonst noch einmal als neu und
belegten die 64 Plätze. Deshalb nach dem ersten Update auf diesen Stand als `radish-admin` unter
`/games/admin/chats` einmal alle löschen; Ungelesenes geht dabei mit verloren.

**Rolle für den Armeekatalog (einmalig):** Seit Dezember 2026 pflegt den Armeekatalog nur noch, wer die Rolle
`Admin-Armee` hat; `Radish-Admin` genügt nicht mehr. `keycloak-config` legt die Rolle beim Update an, vergibt sie aber
nicht: Bis dahin kann niemand den Katalog ändern. Deshalb gleich nach dem Update zuweisen, mit
`sudo ./keycloak/assign-role.sh <benutzer> Admin-Armee` (siehe „Benutzer und Rollen im Terminal“). Die Person meldet
sich danach neu an.

**Rolle für die Fraktionen (einmalig):** Banner, Bilder und Texte der Fraktionen pflegt nur, wer die Rolle `Admin-Fluff`
hat. `keycloak-config` legt sie beim Update an, vergibt sie aber nicht. Zuweisen mit
`sudo ./keycloak/assign-role.sh <benutzer> Admin-Fluff`; die Person meldet sich danach neu an.

**Neue Keycloak-Version:** Steht in der neuen Revision ein anderes Keycloak
(`docker/keycloak/Dockerfile`, `ARG KEYCLOAK_IMAGE`), baut Keycloak beim ersten Start
seine Tabellen im Schema `keycloak` um. Das lässt sich nicht zurücknehmen: Ein älteres
Image startet auf der umgebauten Datenbank nicht mehr. Deshalb vorher sichern wie unter
„Sichern“; zurück geht es nur mit diesem Dump. Das gilt auch für den Sprung von 26.0 auf
26.8.3, den ersten mit festgehaltener Version. Ob Keycloak umgebaut hat und gestartet ist:

```bash
sudo docker compose logs keycloak | grep -E "Migrating|started in"
```

## Sichern

Alle Daten, die der Anwendung und die von Keycloak, stehen in der einen Datenbank. Ein
Dump enthält beide Schemas, also auch die Passwort-Hashes der Spieler und im Klartext alle
Chatnachrichten, die ihr Empfänger noch nicht abgeholt hat – deshalb nur für dich lesbar
(`umask 077`) und in dein Home-Verzeichnis. Der Dump nimmt immer die ganze Datenbank, neue
Tabellen wie die des Forums sind also ohne Zutun dabei. Er wächst mit den Bildern, die
Benutzer an ihre Posts hängen; genug freien Platz einplanen:

```bash
(umask 077; sudo docker compose exec -T db pg_dump -U radish radish > ~/radish-$(date +%F).sql)
```

Dazu `.env`: ohne die Passwörter darin passt das Volume zu nichts mehr. Nur ein Schema
sichern geht mit `-n radish` bzw. `-n keycloak`.

## Gut zu wissen

- **Passwörter in `.env` gelten ab dem ersten Start.** Die Datenbank legt ihre
  Benutzer nur auf einem leeren Volume an, Keycloak liest das Passwort von `radish-admin`
  und das des Admins im Realm `master` nur beim ersten Start. Ein später geändertes
  Passwort muss man auch dort ändern (`ALTER ROLE` bzw. Admin-Konsole). Ausnahme: die
  Client-Secrets von Backend und game-server übernimmt `keycloak-config` bei jedem Start
  aus `.env`. `generate-env.sh` überschreibt keine vorhandene `.env`.
- **Neuer Hostname:** `RADISH_HOST` in `.env` ändern, `sudo docker compose up -d`. Die
  Redirect-URIs und Web Origins von `radish-web` zieht `keycloak-config` nach.
- **Ein neuer Server verschickt keine Mails.** „Passwort vergessen“ und E-Mail-Bestätigung
  gehen erst, wenn der Mailserver eingerichtet ist (siehe „Mailversand einrichten“).
- **Cache:** Forenregeln, Topics, News, „Radish sucht“ und Fraktionen kommen aus dem Speicher des Backends. Änderungen
  in der Anwendung sind sofort zu sehen, direkte Änderungen in der Datenbank erst nach
  `sudo docker compose restart backend`. Wie lange die Seiten höchstens gelten, lässt sich in `.env` mit
  `RADISH_CACHE_…` ändern; die Variablen und ihre Defaults stehen in
  [radish/backend/README.md](../radish/backend/README.md), Abschnitt „Cache“. Danach `sudo docker compose up -d`.
- **Geteilte Instanz:** Anwendung und Keycloak teilen sich Speicher, Verbindungen und
  die Postgres-Version. Keycloaks Verbindungspool ist deshalb auf 20 begrenzt
  (`KC_DB_POOL_MAX_SIZE`), Postgres nimmt 100 an.
- **Alles neu:** `sudo docker compose down -v` löscht die Datenbank (Spieler, Armeen und
  Keycloak-Konten zusammen) und die Zertifikate.

## Keycloak-Realm härten

Die Admin-Konsole ist von außen nicht erreichbar (Caddyfile), die Login- und
Registrierungsseite des Realms `radish` aber schon – dort greift ein Angreifer an. Die
Härtung kommt deshalb mit dem Image (`docker/keycloak/realm-production.jq`) und steht
nach jedem Start im Realm, auch auf älteren Servern (siehe „Keycloak-Realm“):

| Was | Wert |
|---|---|
| Schutz gegen Passwort-Raten | nach 5 Fehlversuchen 1 Minute gesperrt, bei weiteren länger, höchstens 15 Minuten; nach 12 Stunden ohne Fehlversuch zählt Keycloak neu. Nicht dauerhaft, sonst könnte jeder ein fremdes Konto aussperren. |
| Passwortregel | mindestens 12 Zeichen, nicht der Benutzername, nicht die E-Mail; gilt für jedes neue oder geänderte Passwort |
| Protokoll | Logins, Fehlversuche, Registrierungen und Änderungen in der Konsole, 30 Tage, ohne den ganzen geänderten Datensatz |

Ein gesperrtes Konto lässt sich unter *Users → (Benutzer)* wieder freigeben. Die
Protokolle stehen links im Menü unter *Events*; sie enthalten IP-Adressen und
Benutzer-IDs, deshalb die Frist.

Der Realm `master` mit dem Admin der Konsole bekommt denselben Schutz gegen
Passwort-Raten (`docker/keycloak/master-config.jq`), aber keine Passwortregel und kein
Protokoll.

Von Hand bleibt die **E-Mail-Bestätigung**, sobald es Mailversand gibt (unten).

### E-Mail-Bestätigung (nur mit Mailversand)

*Realm settings → Login → Verify email*: Neue Konten müssen ihre Adresse bestätigen,
bevor sie sich anmelden können. Das bremst massenhaft angelegte Konten, braucht aber
einen Mailserver (siehe „Mailversand einrichten“). Ohne Mailversand kommt dann niemand
mehr ins Spiel – also erst den Mailserver einrichten, dann diesen Schalter.
