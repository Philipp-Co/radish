import { CatalogResource, RemovalImpact } from '../../../../core/api.service';
import { catalogModel } from './catalog-config';
import { removalQuestion } from './removal-question';

const UNUSED: RemovalImpact = { armies: 0, players: 0, games: 0, opened_entries: [] };

describe('removalQuestion', () => {
  const question = (resource: CatalogResource, impact: Partial<RemovalImpact> = {}) =>
    removalQuestion(catalogModel(resource), 'Panzer', { ...UNUSED, ...impact }).split('\n\n');

  it('fragt bei einem unbenutzten Eintrag nur, ob er weg soll', () => {
    expect(question('weapons')).toEqual([
      'Waffe „Panzer“ wirklich löschen? Das lässt sich nicht rückgängig machen.',
    ]);
  });

  it.each<[CatalogResource, string]>([
    ['unit-types', 'Aus 12 Armeen von 7 Spielern verschwinden alle Einheiten dieses Typs.'],
    ['profiles', 'Aus 12 Armeen von 7 Spielern verschwinden alle Entitäten mit diesem Profil.'],
    ['weapons', 'Aus 12 Armeen von 7 Spielern verschwindet diese Waffe.'],
    ['equipment', 'Aus 12 Armeen von 7 Spielern verschwindet diese Ausrüstung.'],
  ])('nennt fuer %s, was aus den Armeen verschwindet', (resource, effect) => {
    expect(question(resource, { armies: 12, players: 7 })[1]).toBe(effect);
  });

  it('sagt bei einer Spezies, dass ihr Katalog und ihre Armeen verschwinden', () => {
    expect(question('species').slice(1)).toEqual(['Mit ihr verschwindet alles, was im Katalog zu ihr gehört.']);
    expect(question('species', { armies: 1, players: 1 })[2]).toBe('Gelöscht werden auch 1 Armee von 1 Spieler.');
    expect(question('species', { armies: 3, players: 2 })[2]).toBe('Gelöscht werden auch 3 Armeen von 2 Spielern.');
  });

  it('raet bei laufenden Spielen zum Warten und nennt, was danach jede Einheit tragen darf', () => {
    expect(
      question('unit-types', { armies: 1, players: 1, games: 1, opened_entries: ['Kette', 'Panzerkanone'] }),
    ).toEqual([
      'Einheitentyp „Panzer“ wirklich löschen? Das lässt sich nicht rückgängig machen.',
      'Aus 1 Armee von 1 Spieler verschwinden alle Einheiten dieses Typs.',
      'Betroffene Armeen sind gerade in 1 Spiel (Lobby oder laufend). Lösche erst danach.',
      'Danach darf jede Einheit der Spezies tragen: Kette, Panzerkanone.',
    ]);
    expect(question('weapons', { armies: 2, players: 2, games: 2 })[2]).toContain('in 2 Spielen');
  });
});
