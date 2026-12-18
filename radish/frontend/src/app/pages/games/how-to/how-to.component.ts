import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

/** Ein Eintrag im Inhaltsverzeichnis: die Id der Sprungmarke und ihr Titel. */
interface TocEntry {
  id: string;
  title: string;
  children?: TocEntry[];
}

/** Ein Wert mit seiner Erklaerung, fuer die Listen der Attribute. */
interface Attribute {
  name: string;
  text: string;
}

/**
 * Das Inhaltsverzeichnis oben auf der Seite. Die Ids muessen zu den
 * Ueberschriften im Template passen (how-to.component.spec.ts prueft das).
 */
const TOC: TocEntry[] = [
  {
    id: 'spielprinzip',
    title: 'Wie das Spiel funktioniert',
    children: [
      { id: 'ablauf', title: 'Ablauf und Sieg' },
      { id: 'armee', title: 'Aufbau einer Armee' },
      { id: 'attribute', title: 'Attribute' },
      { id: 'kampf', title: 'So wird gerechnet' },
      { id: 'sicht', title: 'Sicht, Vorbereitung und indirektes Feuer' },
    ],
  },
  {
    id: 'steuerung',
    title: 'Steuerung im Spiel',
    children: [
      { id: 'kamera', title: 'Karte verschieben' },
      { id: 'aufstellen', title: 'Einheiten aufstellen' },
      { id: 'ziehen', title: 'Ziehen' },
      { id: 'angreifen', title: 'Angreifen' },
      { id: 'zug-beenden', title: 'Zug beenden und Status' },
    ],
  },
];

/** Werte des Einheitentyps (Katalog: UnitType). */
const UNIT_ATTRIBUTES: Attribute[] = [
  { name: 'Bewegung', text: 'Wie viel die Einheit je Zug ziehen darf. Jedes Feld kostet 1, schweres Gelaende mehr.' },
  { name: 'Sichtweite', text: 'Wie viele Felder weit die Einheit sieht, waagerecht plus senkrecht gezaehlt.' },
  { name: 'Kann einnehmen', text: 'Nur solche Einheiten sammeln Punkte auf Siegfeldern.' },
];

/** Werte eines Mitglieds (Katalog: EntityProfile, Spiel: RAD_UnitMember_t). */
const MEMBER_ATTRIBUTES: Attribute[] = [
  { name: 'Lebenspunkte', text: 'Faellt sie auf 0, scheidet das Mitglied aus.' },
  { name: 'Genauigkeit', text: 'Was der W10 beim Schiessen mindestens zeigen muss -- kleiner ist besser.' },
  { name: 'Ruestung', text: 'Haelt Schuesse ab; die Waffe muss sie mit ihrem Durchschlag ueberwinden.' },
  { name: 'Widerstand', text: 'Was ein durchgeschlagener Schuss mit seiner Staerke ueberwinden muss.' },
  { name: 'Staerke', text: 'Eigene Kraft des Mitglieds; im Kampf zaehlt derzeit nur die Staerke der Waffe.' },
];

/** Werte einer Waffe (Katalog: Weapon, Spiel: RAD_Weapon_t). */
const WEAPON_ATTRIBUTES: Attribute[] = [
  { name: 'Klasse', text: 'Standard, schwer oder super-schwer -- bestimmt, welchen Slot sie belegt.' },
  { name: 'Schuesse', text: 'Wie oft die Waffe je Angriff feuert.' },
  { name: 'Reichweite', text: 'Von Mindest- bis Maximalreichweite in Feldern, waagerecht plus senkrecht.' },
  { name: 'Durchschlag', text: 'Hilft gegen die Ruestung des Ziels.' },
  { name: 'Staerke', text: 'Hilft gegen den Widerstand des Ziels.' },
  { name: 'Braucht Vorbereitung', text: 'Feuert nur, wenn die Einheit vorbereitet ist (siehe unten).' },
  { name: 'Indirektes Feuer', text: 'Feuert auch ohne eigene Sichtlinie, wenn eine andere eigene Einheit das Ziel sieht.' },
];

/**
 * Das How-To: oben ein Inhaltsverzeichnis mit Sprungmarken, darunter zwei
 * Teile -- wie das Spiel funktioniert (Ablauf, Aufbau einer Armee, Attribute,
 * Kampfformel) und wie man es steuert (Kamera, Aufstellen, Ziehen, Angreifen,
 * Zug beenden). Reine Anzeige, ohne Aufrufe ans Backend; erreichbar ueber die
 * Kachel "How To" auf der Startseite (HomeComponent).
 *
 * Die Regeln stehen hier in Worten nach, was radish/game rechnet
 * (control/attack_unit.c, control/victory.c, control/move_unit.c,
 * game_definitions.h); die Steuerung folgt radish/client/src/view/view.h.
 * Aendert sich dort etwas, gehoert diese Seite dazu. Die Sprungmarken setzt der
 * Router (anchorScrolling in app.config.ts).
 */
@Component({
  selector: 'app-how-to',
  imports: [RouterLink],
  template: `
    <section class="intro">
      <h2>How To</h2>
      <p class="muted">
        Wie radish funktioniert und wie du deine Einheiten im Spiel steuerst.
      </p>
    </section>

    <nav class="card toc" aria-labelledby="how-to-toc">
      <h3 id="how-to-toc">Inhalt</h3>
      <ol>
        @for (entry of toc; track entry.id) {
          <li>
            <a routerLink="/games/how-to" [fragment]="entry.id">{{ entry.title }}</a>
            @if (entry.children) {
              <ol>
                @for (child of entry.children; track child.id) {
                  <li><a routerLink="/games/how-to" [fragment]="child.id">{{ child.title }}</a></li>
                }
              </ol>
            }
          </li>
        }
      </ol>
    </nav>

    <!-- Teil 1: wie das Spiel funktioniert -->
    <section class="part" aria-labelledby="spielprinzip">
      <h2 id="spielprinzip" class="anchor">1. Wie das Spiel funktioniert</h2>

      <article class="card" aria-labelledby="ablauf">
        <h3 id="ablauf" class="anchor">Ablauf und Sieg</h3>
        <ul>
          <li>Es spielen zwei Spieler gegeneinander, jeder mit einer Armee, die er vorher zusammengestellt hat.</li>
          <li>
            Jeder beginnt an seiner Kante der Karte. Seine Einheiten stehen zuerst in der Reserve und werden
            in der eigenen Aufstellzone aufgestellt -- den {{ deployZoneDepth }} Spalten an seiner Kante.
          </li>
          <li>
            Gespielt wird abwechselnd in Zuegen. In seinem Zug darf jede eigene Einheit einmal ziehen und
            einmal angreifen. Eine Einheit, die gerade erst aufgestellt wurde, wartet bis zum naechsten Zug.
          </li>
          <li>
            Nach {{ rounds }} Runden wird gewertet: Jede Einheit, die einnehmen kann, bringt
            <strong>{{ victoryTilePoints }} Punkte</strong>, wenn sie auf einem Siegfeld steht, und
            <strong>{{ neighbourPoints }} Punkte</strong>, wenn sie direkt daneben steht. Wer mehr Punkte hat,
            gewinnt; bei Gleichstand niemand.
          </li>
          <li>Wer keine Einheit mehr hat -- weder auf dem Feld noch in der Reserve --, verliert sofort.</li>
        </ul>
      </article>

      <article class="card" aria-labelledby="armee">
        <h3 id="armee" class="anchor">Aufbau einer Armee</h3>
        <ul>
          <li>Eine <strong>Armee</strong> gehoert zu einer Spezies und besteht aus mehreren Einheiten.</li>
          <li>
            Eine <strong>Einheit</strong> hat einen Einheitentyp (etwa Infanterie oder Panzer) und
            1 bis 10 <strong>Mitglieder</strong>. Sie zieht als Ganzes und greift als Ganzes an.
          </li>
          <li>
            Jedes Mitglied hat ein <strong>Profil</strong> mit eigenen Werten -- so kann ein Anfuehrer
            neben seinen Soldaten stehen.
          </li>
          <li>
            Mitglieder tragen <strong>Waffen</strong> in Slots: Standardwaffen, schwere und super-schwere
            Waffen haben je eigene Slots.
          </li>
          <li>
            <strong>Ausruestung</strong> veraendert die Werte ihres Traegers und seiner Waffen um feste
            Betraege, zum Beispiel +1 Ruestung oder +1 Reichweite.
          </li>
          <li>
            Profile, Waffen und Ausruestung kosten Punkte. Ein Spiel hat ein Punktelimit, und die Armee darf
            hoechstens so viel kosten.
          </li>
        </ul>
        <div class="actions">
          <p>Stell dir deine eigene Armee zusammen.</p>
          <a class="button" routerLink="/games/armies/new">Armee erstellen</a>
        </div>
      </article>

      <article class="card" aria-labelledby="attribute">
        <h3 id="attribute" class="anchor">Attribute</h3>
        <h4>Einheit</h4>
        <dl class="attributes">
          @for (attribute of unitAttributes; track attribute.name) {
            <dt>{{ attribute.name }}</dt>
            <dd>{{ attribute.text }}</dd>
          }
        </dl>
        <h4>Mitglied</h4>
        <dl class="attributes">
          @for (attribute of memberAttributes; track attribute.name) {
            <dt>{{ attribute.name }}</dt>
            <dd>{{ attribute.text }}</dd>
          }
        </dl>
        <h4>Waffe</h4>
        <dl class="attributes">
          @for (attribute of weaponAttributes; track attribute.name) {
            <dt>{{ attribute.name }}</dt>
            <dd>{{ attribute.text }}</dd>
          }
        </dl>
        <p class="muted">
          Gelaende kann Bewegung kosten, unbegehbar sein oder die Sicht versperren.
        </p>
      </article>

      <article class="card" aria-labelledby="kampf">
        <h3 id="kampf" class="anchor">So wird gerechnet</h3>
        <p>
          Bei einem Angriff feuert jede Waffe jedes Mitglieds, die das Ziel erreicht, alle ihre Schuesse.
          Jeder Schuss geht durch vier Stufen, jede mit einem zehnseitigen Wuerfel (W10, 1 bis 10):
        </p>
        <ol class="stages">
          <li>
            <strong>Treffer</strong>: <code>W10 &ge; Genauigkeit</code> des Schuetzen. Getroffen wird ein
            zufaelliges Mitglied der Zieleinheit.
          </li>
          <li><strong>Durchschlag</strong>: <code>W10 + Durchschlag &ge; Ruestung</code> des Getroffenen.</li>
          <li><strong>Wirkung</strong>: <code>W10 + Staerke der Waffe &ge; Widerstand</code> des Getroffenen.</li>
          <li>
            <strong>Schaden</strong>: ein Lebenspunkt weniger. Bei 0 scheidet das Mitglied aus; hat die
            Einheit keins mehr, ist sie zerstoert.
          </li>
        </ol>
        <p>Scheitert eine Stufe, ist der Schuss vorbei. Grob gerechnet:</p>
        <div class="formula">
          <code>P(W10 &ge; z) = (11 &minus; z) / 10</code>, begrenzt auf 0 bis 1<br />
          <code>Schaden &asymp; Schuesse &times; P(Treffer) &times; P(Durchschlag) &times; P(Wirkung)</code>
        </div>
        <p class="muted">
          Beispiel: 3 Schuesse, Genauigkeit 4 (70&nbsp;%), Durchschlag 2 gegen Ruestung 6 (70&nbsp;%), Staerke 4
          gegen Widerstand 5 (100&nbsp;%) ergeben im Mittel 3 &times; 0,7 &times; 0,7 &times; 1 &asymp; 1,5
          Lebenspunkte Schaden.
        </p>
      </article>

      <article class="card" aria-labelledby="sicht">
        <h3 id="sicht" class="anchor">Sicht, Vorbereitung und indirektes Feuer</h3>
        <ul>
          <li>
            Ausserhalb der Sichtweite deiner Einheiten liegt Nebel. Angreifen kannst du nur Felder, die
            wenigstens eine deiner Einheiten sieht.
          </li>
          <li>
            Waffen, die direkt feuern, brauchen eine freie Sichtlinie: sichtblockierendes Gelaende und
            Einheiten dazwischen versperren sie.
          </li>
          <li>
            Waffen mit <strong>indirektem Feuer</strong> brauchen keine eigene Sichtlinie -- es reicht, wenn
            eine andere deiner Einheiten das Ziel sieht.
          </li>
          <li>
            Eine Einheit ist <strong>vorbereitet</strong>, wenn sie einen ganzen eigenen Zug auf dem Feld
            stand, ohne zu ziehen. Erst dann feuern Waffen, die Vorbereitung brauchen. Zieht sie, ist die
            Vorbereitung weg; ein Angriff nimmt sie ihr nicht.
          </li>
        </ul>
      </article>
    </section>

    <!-- Teil 2: Steuerung -->
    <section class="part" aria-labelledby="steuerung">
      <h2 id="steuerung" class="anchor">2. Steuerung im Spiel</h2>
      <p class="muted">Alles geht mit der linken Maustaste.</p>

      <article class="card" aria-labelledby="kamera">
        <h3 id="kamera" class="anchor">Karte verschieben</h3>
        <p>
          Halte die linke Maustaste gedrueckt und ziehe, um die Karte zu verschieben. Zu Beginn steht die
          Kamera ueber deiner Aufstellzone.
        </p>
      </article>

      <article class="card" aria-labelledby="aufstellen">
        <h3 id="aufstellen" class="anchor">Einheiten aufstellen</h3>
        <ol class="steps">
          <li>Klicke auf den runden Knopf unten links. Darueber oeffnet sich die Liste deiner Reserve.</li>
          <li>Waehle eine Einheit aus. Deine Aufstellzone wird markiert.</li>
          <li>Klicke auf ein markiertes, freies Feld -- die Einheit steht dort.</li>
        </ol>
        <p class="muted">Ein zweiter Klick auf den Knopf bricht ab.</p>
      </article>

      <article class="card" aria-labelledby="ziehen">
        <h3 id="ziehen" class="anchor">Ziehen</h3>
        <ol class="steps">
          <li>Klicke <strong>kurz</strong> auf eine eigene Einheit. Blau markiert sind die Felder, die sie erreicht.</li>
          <li>
            Klicke auf ein blaues Feld. Der guenstigste Weg dorthin wird gelb markiert; mit weiteren Klicks
            verlaengerst du ihn.
          </li>
          <li>Klicke auf das Ende des Weges, um den Zug abzuschicken.</li>
        </ol>
        <p class="muted">
          Abbrechen: der runde Knopf mit dem X ueber der Einheit oder ein Klick auf die Einheit selbst.
        </p>
      </article>

      <article class="card" aria-labelledby="angreifen">
        <h3 id="angreifen" class="anchor">Angreifen</h3>
        <ol class="steps">
          <li>
            Halte die linke Maustaste auf einer eigenen Einheit fuer laengere Zeit gedrueckt.
          </li>
          <li>
            Rot markiert sind die Felder, die ihre Waffen erreichen; Felder mit gegnerischen Einheiten
            kraeftiger.
          </li>
          <li>Klicke auf das Ziel, um anzugreifen.</li>
        </ol>
        <p class="muted">
          Abbrechen: der runde Knopf mit dem X ueber der Einheit oder ein Klick auf die Einheit selbst.
        </p>
      </article>

      <article class="card" aria-labelledby="zug-beenden">
        <h3 id="zug-beenden" class="anchor">Zug beenden und Status</h3>
        <ul>
          <li>
            Der runde Knopf unten rechts beendet deinen Zug. Solange du nicht dran bist, ist er gedaempft.
          </li>
          <li>
            Vorn auf dem Feld jeder eigenen Einheit stehen drei Symbole: ob sie noch ziehen darf, ob sie noch
            angreifen darf und ob sie vorbereitet ist -- golden heisst ja, gedaempft nein.
          </li>
        </ul>
      </article>

      <div class="card actions">
        <p>Bereit fuer eine Partie?</p>
        <div class="buttons">
          <a class="button" routerLink="/games/create">Spiel erstellen</a>
          <a class="button" routerLink="/games/list">Spiel suchen</a>
        </div>
      </div>
    </section>
  `,
  styles: [
    `
      :host {
        display: flex;
        flex-direction: column;
        gap: 1.5rem;
      }
      h2,
      h3,
      h4 {
        margin: 0 0 0.5rem;
      }
      h2 {
        font-size: 1.5rem;
      }
      h4 {
        margin-top: 1rem;
        font-size: 0.95rem;
      }
      p,
      ul,
      ol {
        line-height: 1.5;
      }
      .intro p,
      .part > p {
        margin: 0;
      }
      /* Sprungziele nicht direkt an die Oberkante. */
      .anchor {
        scroll-margin-top: 1rem;
      }
      .toc ol {
        margin: 0;
        padding-left: 1.25rem;
      }
      .toc li {
        margin: 0.2rem 0;
      }
      .toc ol ol {
        margin-top: 0.2rem;
      }
      .part {
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
      }
      .card > :last-child {
        margin-bottom: 0;
      }
      .card ul,
      .card ol {
        padding-left: 1.25rem;
      }
      .card li + li {
        margin-top: 0.35rem;
      }
      /* Name links, Erklaerung rechts; auf schmalen Displays untereinander. */
      .attributes {
        display: grid;
        grid-template-columns: minmax(8rem, max-content) 1fr;
        gap: 0.35rem 1rem;
        margin: 0;
      }
      .attributes dt {
        color: var(--heading);
        font-weight: 600;
      }
      .attributes dd {
        margin: 0;
      }
      code {
        font-family: inherit;
        color: var(--heading);
      }
      .formula {
        padding: 0.75rem 1rem;
        border-left: 3px solid var(--heading);
        background: var(--bg);
        border-radius: 6px;
        line-height: 1.8;
      }
      .actions {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.75rem;
      }
      .actions p {
        margin: 0;
      }
      .buttons {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
      }
      /* Link im Look der globalen Buttons (siehe styles.css). */
      .button {
        flex: none;
        padding: 0.6rem 1.1rem;
        border: 1px solid var(--button-hover);
        border-radius: 6px;
        background: var(--button-bg);
        color: var(--button-text);
        font-weight: 600;
        text-decoration: none;
        transition: background 0.15s ease;
      }
      .button:hover {
        background: var(--button-hover);
      }
      @media (max-width: 480px) {
        .attributes {
          grid-template-columns: 1fr;
          gap: 0.1rem;
        }
        .attributes dd {
          margin-bottom: 0.5rem;
        }
      }
    `,
  ],
})
export class HowToComponent {
  protected readonly toc = TOC;
  protected readonly unitAttributes = UNIT_ATTRIBUTES;
  protected readonly memberAttributes = MEMBER_ATTRIBUTES;
  protected readonly weaponAttributes = WEAPON_ATTRIBUTES;

  // Wie in radish/game/src/include/radish/game/game_definitions.h.
  protected readonly deployZoneDepth = 4;
  protected readonly rounds = 10;
  protected readonly victoryTilePoints = 20;
  protected readonly neighbourPoints = 5;
}
