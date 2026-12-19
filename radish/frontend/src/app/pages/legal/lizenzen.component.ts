import { Component } from '@angular/core';

/** Eine Schrift oder Bibliothek, die radish an den Browser ausliefert, mit ihrer Lizenz. */
interface LicenseEntry {
  name: string;
  usage: string;
  license: string;
  licenseUrl: string;
}

/**
 * Von Hand gepflegt: was im Frontend-Bundle (package.json "dependencies", abgeglichen mit
 * dist/.../3rdpartylicenses.txt), in den Schriften (public/fonts/) und im Wasm-Client
 * (radish/client/CMakeLists.txt, scripts/fetch-deps.sh) steckt. Kommt dort etwas dazu,
 * gehoert es hier eingetragen.
 */
const LICENSES: LicenseEntry[] = [
  {
    name: 'Michroma',
    usage: 'Schrift der Überschriften',
    license: 'SIL Open Font License 1.1',
    licenseUrl: '/fonts/michroma/OFL.txt',
  },
  {
    name: 'Exo 2',
    usage: 'Schrift des Fließtexts',
    license: 'SIL Open Font License 1.1',
    licenseUrl: '/fonts/exo2/OFL.txt',
  },
  {
    name: 'Angular',
    usage: 'Frontend',
    license: 'MIT',
    licenseUrl: 'https://github.com/angular/angular/blob/main/LICENSE',
  },
  {
    name: 'RxJS',
    usage: 'Frontend',
    license: 'Apache-2.0',
    licenseUrl: 'https://github.com/ReactiveX/rxjs/blob/7.x/LICENSE.txt',
  },
  {
    name: 'tslib',
    usage: 'Frontend',
    license: '0BSD',
    licenseUrl: 'https://github.com/microsoft/tslib/blob/main/LICENSE.txt',
  },
  {
    name: 'SDL2',
    usage: 'Spielclient',
    license: 'zlib',
    licenseUrl: 'https://github.com/libsdl-org/SDL/blob/release-2.32.10/LICENSE.txt',
  },
  {
    name: 'SDL_image',
    usage: 'Spielclient',
    license: 'zlib',
    licenseUrl: 'https://github.com/libsdl-org/SDL_image/blob/release-2.6.0/LICENSE.txt',
  },
  {
    name: 'stb_image',
    usage: 'Spielclient (in SDL_image)',
    license: 'MIT oder Public Domain',
    licenseUrl: 'https://github.com/nothings/stb/blob/master/LICENSE',
  },
  {
    name: 'protobuf-c',
    usage: 'Spielclient',
    license: 'BSD-2-Clause',
    licenseUrl: 'https://github.com/protobuf-c/protobuf-c/blob/v1.5.2/LICENSE',
  },
  {
    name: 'jsmn',
    usage: 'Spielclient',
    license: 'MIT',
    licenseUrl: 'https://github.com/zserge/jsmn/blob/master/LICENSE',
  },
  {
    name: 'Emscripten',
    usage: 'Laufzeit des Spielclients',
    license: 'MIT oder University of Illinois/NCSA',
    licenseUrl: 'https://github.com/emscripten-core/emscripten/blob/main/LICENSE',
  },
];

/**
 * @brief Seite "Lizenzen" unter "/lizenzen", ohne Anmeldung erreichbar.
 *
 * Listet die Schriften und Bibliotheken, die radish an den Browser ausliefert, je mit
 * Verwendung, Lizenz und Link zum Lizenztext.
 */
@Component({
  selector: 'app-lizenzen',
  template: `
    <main class="legal-page">
      <h1>Lizenzen</h1>
      <p class="muted">Diese Schriften und Bibliotheken liefert radish an deinen Browser aus.</p>

      <section class="card">
        <ul class="entry-list">
          @for (entry of licenses; track entry.name) {
            <li class="entry">
              <div class="entry-info">
                <span class="entry-title">{{ entry.name }}</span>
                <span class="entry-meta">{{ entry.license }} · {{ entry.usage }}</span>
              </div>
              <div class="entry-actions">
                <a [href]="entry.licenseUrl" rel="noopener noreferrer">Lizenztext</a>
              </div>
            </li>
          }
        </ul>
      </section>
    </main>
  `,
  styles: [
    `
      .legal-page {
        max-width: 640px;
        margin: 0 auto;
        padding: 1.5rem 1rem;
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
export class LizenzenComponent {
  protected readonly licenses = LICENSES;
}
