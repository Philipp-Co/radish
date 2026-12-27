import { TestBed } from '@angular/core/testing';

import { ImageLightboxComponent } from './image-lightbox.component';

describe('ImageLightboxComponent', () => {
  it.each([false, true])('passt das Bild nur auf Wunsch ins Fenster ein (fit: %s)', async (fit) => {
    const fixture = TestBed.createComponent(ImageLightboxComponent);
    fixture.componentRef.setInput('src', 'blob:karte');
    fixture.componentRef.setInput('name', 'karte.png');
    if (fit) {
      fixture.componentRef.setInput('fit', true);
    }
    await fixture.whenStable();

    expect(fixture.nativeElement.querySelector('.fit') !== null).toBe(fit);
  });
});
