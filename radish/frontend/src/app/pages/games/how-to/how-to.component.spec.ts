import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { HowToComponent } from './how-to.component';

describe('HowToComponent', () => {
  let element: HTMLElement;

  beforeEach(async () => {
    TestBed.configureTestingModule({
      imports: [HowToComponent],
      providers: [provideRouter([])],
    });
    const fixture = TestBed.createComponent(HowToComponent);
    await fixture.whenStable();
    element = fixture.nativeElement as HTMLElement;
  });

  function hrefs(selector: string, root: Element = element): string[] {
    return Array.from(root.querySelectorAll<HTMLAnchorElement>(selector)).map(
      (link) => link.getAttribute('href') ?? '',
    );
  }

  it('test_hat_zwei_teile_spielprinzip_und_steuerung', () => {
    const parts = Array.from(element.querySelectorAll('section.part > h2')).map((h) => h.id);
    expect(parts).toEqual(['spielprinzip', 'steuerung']);
  });

  it('test_jede_sprungmarke_im_inhaltsverzeichnis_hat_ein_ziel', () => {
    const links = hrefs('nav.toc a');
    expect(links.length).toBeGreaterThan(2);
    for (const href of links) {
      const [path, fragment] = href.split('#');
      expect(path).toBe('/games/how-to');
      expect(element.querySelector(`#${fragment}`)).not.toBeNull();
    }
  });

  it('test_verlinkt_armee_erstellen_spiel_erstellen_und_spiel_suchen', () => {
    const links = hrefs('a.button');
    expect(links).toContain('/games/armies/new');
    expect(links).toContain('/games/create');
    expect(links).toContain('/games/list');
  });

  it('test_armee_link_steht_im_ersten_teil_spiellinks_im_zweiten', () => {
    const [rules, control] = Array.from(element.querySelectorAll('section.part'));
    expect(hrefs('a.button', rules)).toEqual(['/games/armies/new']);
    expect(hrefs('a.button', control)).toEqual(['/games/create', '/games/list']);
  });
});
