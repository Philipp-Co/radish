import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter, Router } from '@angular/router';

import { AppComponent } from './app.component';

@Component({ template: '<p class="stub-page">Seite</p>' })
class StubPage {}

describe('AppComponent', () => {
  it('zeigt die Fusszeile unter der Seite der aktuellen Route', async () => {
    TestBed.configureTestingModule({ providers: [provideRouter([{ path: '', component: StubPage }])] });
    const fixture = TestBed.createComponent(AppComponent);
    await TestBed.inject(Router).navigateByUrl('/');
    await fixture.whenStable();
    const app: HTMLElement = fixture.nativeElement;

    const page = app.querySelector('.stub-page')!;
    const footer = app.querySelector('app-site-footer footer')!;

    expect(footer.textContent).toContain('Impressum');
    expect(page.compareDocumentPosition(footer) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });
});
