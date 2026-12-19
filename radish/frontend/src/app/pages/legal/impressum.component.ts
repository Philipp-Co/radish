import { Component } from '@angular/core';

/**
 * @brief Seite "Impressum" unter "/impressum", ohne Anmeldung erreichbar.
 *
 * Gliederung wie fuer ein Unternehmen, gefuellt mit erkennbar unechten Beispielwerten und
 * einem Hinweis darauf; die echten Angaben liefern die Zustaendigen.
 */
@Component({
  selector: 'app-impressum',
  template: `
    <h1>Impressum</h1>
    <p class="muted">Beispielinhalt – noch keine gültigen Angaben.</p>

    <article class="card text-card">
      <h2>Angaben gemäß § 5 DDG</h2>
      <address>
        Max Mustermann<br />
        Musterstraße 1<br />
        12345 Musterstadt
      </address>
    </article>

    <article class="card text-card">
      <h2>Vertreten durch</h2>
      <p>Max Mustermann</p>
    </article>

    <article class="card text-card">
      <h2>Kontakt</h2>
      <p>
        Telefon: +49 000 0000000<br />
        E-Mail: <a href="mailto:kontakt@example.com">kontakt&#64;example.com</a>
      </p>
    </article>

    <article class="card text-card">
      <h2>Registereintrag</h2>
      <p>
        Registergericht: Amtsgericht Musterstadt<br />
        Registernummer: HRB 00000
      </p>
    </article>

    <article class="card text-card">
      <h2>Umsatzsteuer-ID</h2>
      <p>Umsatzsteuer-Identifikationsnummer gemäß § 27a UStG: DE000000000</p>
    </article>

    <article class="card text-card">
      <h2>Verantwortlich für den Inhalt nach § 18 Abs. 2 MStV</h2>
      <address>
        Max Mustermann<br />
        Musterstraße 1<br />
        12345 Musterstadt
      </address>
    </article>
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
export class ImpressumComponent {}
