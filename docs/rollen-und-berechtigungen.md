# Rollen und Berechtigungen

Welche Rollen es gibt, wofür ihre Inhaber verantwortlich sind und wer sie vergibt. Beschrieben ist nur das
Fachliche. Bisher sind das Forum und der Armeekatalog erfasst; weitere Bereiche kommen dazu, wenn sie bearbeitet werden.

## Forum

### Rollen

| Rolle | Wer das ist | Verantwortung |
|---|---|---|
| `Player` | jede Person mit einem Benutzerkonto | nimmt am Forum teil und ist für die eigenen Beiträge verantwortlich |
| `Admin-Forum` | eine Person, die das Forum betreut | pflegt die Topics und die Regelseite und moderiert die Beiträge aller |

- `Admin-Forum` allein genügt: Wer die Rolle hat, darf im Forum alles, was `Player` dürfen, und dazu verwalten.
- `Admin-Forum` gilt nur im Forum. Die Rolle berechtigt weder zum Spielen noch zu anderen Verwaltungsaufgaben.
- `Radish-Admin` verwaltet das Spiel, nicht das Forum, und hat dort ohne eine der beiden Rollen keinen Zugang.
- Ohne Anmeldung ist das Forum nicht zugänglich, auch nicht zum Lesen.

### Berechtigungen

„Eigene“ sind Threads und Posts, die die Person selbst verfasst hat.

| Was | `Player` | `Admin-Forum` |
|---|---|---|
| Topics, Threads und Posts samt Bildern lesen, auch geschlossene Threads | ja | ja |
| Topic anlegen, bearbeiten, löschen | nein | ja |
| Regelseite lesen: Text, Regeln und Konsequenzen | ja | ja |
| Regel oder Konsequenz anlegen, nummerieren, bearbeiten, löschen | nein | ja |
| Text der Regelseite schreiben, bearbeiten, leeren | nein | ja |
| Thread anlegen | ja | ja |
| Thread bearbeiten | eigene, solange er offen ist | eigene, solange er offen ist |
| Thread schließen und wieder öffnen | nein, auch eigene nicht | alle |
| Thread in ein anderes Topic verschieben | nein, auch eigene nicht | alle, auch geschlossene |
| Thread löschen | eigene, solange er offen ist | alle |
| Post in einem offenen Thread schreiben | ja | ja |
| Post bearbeiten | eigene, solange der Thread offen ist | eigene, solange der Thread offen ist |
| Post löschen | eigene, solange der Thread offen ist | alle |
| Bilder an einen Post hängen, höchstens 5 | eigene, solange der Thread offen ist | eigene, solange der Thread offen ist |
| Einzelnes Bild entfernen | eigene, solange der Thread offen ist | eigene, solange der Thread offen ist |

- Fremde Texte ändert niemand, auch `Admin-Forum` nicht. Moderiert wird durch Schließen, Verschieben und Löschen.
- Gegen ein unzulässiges Bild löscht `Admin-Forum` den ganzen Post; ein einzelnes fremdes Bild lässt sich nicht entfernen.
- Niemand lädt mehr als 10 Bilder in der Minute und 100 am Tag hoch, auch `Admin-Forum` nicht.
- Ein geschlossener Thread ist eingefroren: Niemand schreibt oder ändert darin noch etwas, auch die Autoren nicht. Nur
  `Admin-Forum` kann dort noch löschen, den Thread verschieben oder ihn wieder öffnen.
- Löschen ist endgültig. Mit einem Topic verschwinden alle seine Threads und Posts, mit einem Thread alle seine Posts,
  auch die anderer Personen, und mit einem Post alle seine Bilder.

### Zuweisung

| Rolle | Wer vergibt und entzieht sie |
|---|---|
| `Player` | erhält jede Person mit der Registrierung |
| `Admin-Forum` | vergibt und entzieht die Person, die die Benutzerkonten verwaltet; niemand erhält sie von selbst |

Wer `Admin-Forum` hat, kann die Rolle nicht weitergeben.

## Armeekatalog

Der Katalog enthält Spezies, Einheitentypen mit ihren Profilen, Waffen und Ausrüstung. Aus ihm stellen Spieler ihre
Armeen zusammen.

### Rollen

| Rolle | Wer das ist | Verantwortung |
|---|---|---|
| `Player` | jede Person mit einem Benutzerkonto | stellt eigene Armeen zusammen |
| `Admin-Armee` | eine Person, die den Armeekatalog betreut | pflegt, was es im Spiel an Einheiten, Waffen und Ausrüstung gibt |

- `Admin-Armee` gilt nur für den Armeekatalog. Die Rolle berechtigt weder zum Spielen noch zu anderen Verwaltungsaufgaben.
- `Radish-Admin` verwaltet das Spiel, nicht den Armeekatalog, und kann ihn ohne `Admin-Armee` auch nicht einsehen. Wer
  beides tun soll, bekommt beide Rollen.
- Bilder der Einheiten lädt `Radish-Admin` hoch. `Admin-Armee` wählt für einen Einheitentyp unter den vorhandenen.

### Berechtigungen

| Was | `Player` | `Admin-Armee` | `Radish-Admin` |
|---|---|---|---|
| Katalog im Armee-Editor lesen | ja | nein | nein |
| Einträge ansehen, anlegen, bearbeiten | nein | ja | nein |
| Einträge löschen | nein | ja, auch wenn Armeen sie benutzen | nein |
| Bilder der Einheiten hochladen und bearbeiten | nein | nein | ja |

- Löschen ist endgültig und wirkt auf die Armeen aller Spieler: Eine Waffe oder Ausrüstung verschwindet aus ihnen, mit einem
  Profil verschwinden seine Entitäten, mit einem Einheitentyp seine Einheiten.
- Mit einer Spezies verschwinden alle ihre Armeen und alles, was im Katalog zu ihr gehört.
- Wer den Katalog pflegt, löscht nichts, was in einer Armee steckt, mit der gerade gespielt wird. Eine Spezies lässt sich
  so lange auch technisch nicht löschen.
- Eine Armee, der dadurch etwas fehlt, darf weiter antreten, solange sie noch eine Einheit hat.

### Zuweisung

| Rolle | Wer vergibt und entzieht sie |
|---|---|
| `Admin-Armee` | vergibt und entzieht die Person, die die Benutzerkonten verwaltet; niemand erhält sie von selbst |

Wer `Admin-Armee` hat, kann die Rolle nicht weitergeben.
