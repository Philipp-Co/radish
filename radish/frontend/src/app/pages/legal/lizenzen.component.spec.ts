import { TestBed } from '@angular/core/testing';

import { LizenzenComponent } from './lizenzen.component';

describe('LizenzenComponent', () => {
  it('zeigt je Eintrag Name, Lizenz und Link zum Lizenztext, Schriften mit lokalem Text', async () => {
    const fixture = TestBed.createComponent(LizenzenComponent);
    await fixture.whenStable();
    const page: HTMLElement = fixture.nativeElement;

    const entries = Array.from(page.querySelectorAll('.entry')).map((e) => ({
      name: e.querySelector('.entry-title')!.textContent,
      meta: e.querySelector('.entry-meta')!.textContent,
      link: e.querySelector('a')!,
    }));
    const href = (name: string) => entries.find((e) => e.name === name)!.link.getAttribute('href');

    expect(entries.length).toBeGreaterThan(0);
    for (const entry of entries) {
      expect(entry.meta).toMatch(/^\S.* · \S/);
      expect(entry.link.textContent).toBe('Lizenztext');
    }
    expect(href('Michroma')).toBe('/fonts/michroma/OFL.txt');
    expect(href('Exo 2')).toBe('/fonts/exo2/OFL.txt');
    expect(entries.find((e) => e.name === 'Angular')!.meta).toContain('MIT');
  });
});
