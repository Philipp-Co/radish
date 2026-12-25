import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

import { DataProtectionOfficerComponent } from './data-protection-officer.component';

/**
 * @brief Seite "Datenschutz" unter "/datenschutz", ohne Anmeldung erreichbar.
 *
 * Beispiel einer Datenschutzerklaerung, angelehnt an das, was radish tut (Server-Logs,
 * Anmeldung ueber Keycloak, Token im sessionStorage, selbst gehostete Schriften); offene
 * Werte stehen in eckigen Klammern. Die echte Erklaerung liefern die Zustaendigen. Nur Name und E-Mail
 * des Datenschutzbeauftragten kommen vom Backend (DataProtectionOfficerComponent).
 */
@Component({
  selector: 'app-datenschutz',
  imports: [DataProtectionOfficerComponent, RouterLink],
  template: `
    <h1>Daten&shy;schutz</h1>
    <p class="muted">Beispielinhalt – noch keine gültigen Angaben.</p>

    <article class="card text-card">
      <h2>Verantwortlicher</h2>
      <p>
        Verantwortlich für die Verarbeitung personenbezogener Daten auf dieser Website ist der
        Betreiber, siehe <a routerLink="/impressum">Impressum</a>.
      </p>
    </article>

    <app-data-protection-officer />

    <article class="card text-card">
      <h2>Aufruf der Website</h2>
      <p>
        Bei jedem Aufruf speichert der Server Zugriffsdaten in Protokolldateien: IP-Adresse, Zeitpunkt,
        aufgerufene Adresse und Antwortcode. Sie dienen dem sicheren Betrieb und der Fehlersuche und
        werden nach [Anzahl] Tagen gelöscht. Rechtsgrundlage: [Rechtsgrundlage].
      </p>
    </article>

    <article class="card text-card">
      <h2>Anmeldung</h2>
      <p>
        Die Anmeldung läuft über den Anmeldedienst Keycloak. Benutzername und Passwort gibst du nur dort
        ein; radish erhält danach ein Zugangstoken mit deiner Spielerkennung und deinen Rollen. Das Token
        liegt im Sitzungsspeicher (sessionStorage) deines Browsers und wird gelöscht, wenn du den Tab
        schließt oder dich abmeldest.
      </p>
    </article>

    <article class="card text-card">
      <h2>Spieldaten</h2>
      <p>
        Armeen, die du zusammenstellst, und Spiele, an denen du teilnimmst, speichert radish zusammen mit
        deiner Spielerkennung, damit du sie wiederfindest und spielen kannst. Speicherdauer: [Dauer].
      </p>
    </article>

    <article class="card text-card">
      <h2>Schriftarten</h2>
      <p>
        Die Schriftarten liegen auf dem Server von radish. Beim Laden der Seite baut dein Browser keine
        Verbindung zu Drittanbietern wie Google Fonts auf.
      </p>
    </article>

    <article class="card text-card">
      <h2>Cookies</h2>
      <p>
        Für die Anmeldung setzt Keycloak technisch notwendige Cookies. [Liste der Cookies mit Zweck und
        Speicherdauer]
      </p>
    </article>

    <article class="card text-card">
      <h2>Deine Rechte</h2>
      <ul>
        <li>Auskunft über die gespeicherten Daten</li>
        <li>Berichtigung unrichtiger Daten</li>
        <li>Löschung</li>
        <li>Einschränkung der Verarbeitung</li>
        <li>Widerspruch gegen die Verarbeitung</li>
        <li>Datenübertragbarkeit</li>
        <li>Beschwerde bei einer Datenschutz-Aufsichtsbehörde</li>
      </ul>
    </article>

    <p class="muted">Stand: [Datum]</p>
  `,
  styles: [
    `
      :host {
        display: flex;
        flex-direction: column;
        gap: 1rem;
      }
      h1,
      p {
        margin: 0;
      }
    `,
  ],
})
export class DatenschutzComponent {}
