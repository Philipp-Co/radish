import { HttpErrorResponse } from '@angular/common/http';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Observable, of, throwError } from 'rxjs';

import { wantedPost } from '../../../testing/wanted';
import { ApiService, WantedPost } from '../../core/api.service';
import { CommunitySectionComponent } from './community-section.component';

describe('CommunitySectionComponent', () => {
  let fixture: ComponentFixture<CommunitySectionComponent>;

  async function render(answer: Observable<WantedPost[]>): Promise<HTMLElement> {
    TestBed.configureTestingModule({
      providers: [{ provide: ApiService, useValue: { listWantedPosts: () => answer } }],
    });
    fixture = TestBed.createComponent(CommunitySectionComponent);
    await fixture.whenStable();
    return fixture.nativeElement;
  }

  const titles = (section: HTMLElement) =>
    Array.from(section.querySelectorAll('article h3')).map((title) => title.textContent);

  it('zeigt die drei neuesten Beitraege und auf Knopfdruck alle', async () => {
    const section = await render(of([5, 4, 3, 2, 1].map((id) => wantedPost(id))));
    expect(titles(section)).toEqual(['Titel 5', 'Titel 4', 'Titel 3']);

    section.querySelector('button')!.click();
    await fixture.whenStable();

    expect(titles(section)).toEqual(['Titel 5', 'Titel 4', 'Titel 3', 'Titel 2', 'Titel 1']);
    expect(section.querySelector('button')).toBeNull();
  });

  it('bietet bei drei Beitraegen kein Aufklappen an', async () => {
    const section = await render(of([3, 2, 1].map((id) => wantedPost(id))));

    expect(titles(section)).toHaveLength(3);
    expect(section.querySelector('button')).toBeNull();
  });

  it.each([
    ['ohne Beitraege', of([])],
    ['bei einem Ladefehler', throwError(() => new HttpErrorResponse({ status: 500 }))],
  ])('zeigt %s nichts', async (_, answer) => {
    const section = await render(answer);

    expect(section.textContent).toBe('');
  });
});
