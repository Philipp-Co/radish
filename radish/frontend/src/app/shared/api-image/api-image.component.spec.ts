import { ComponentFixture, TestBed } from '@angular/core/testing';
import { NEVER, Subject } from 'rxjs';

import { ApiImageComponent } from './api-image.component';

describe('ApiImageComponent', () => {
  it('laedt genau das Bild mit dieser Id und bricht ab, wenn die Anzeige vorher verschwindet', async () => {
    const image = new Subject<Blob>();
    const load = vi.fn((id: string) => (id === 'b1' ? image : NEVER));
    const fixture: ComponentFixture<ApiImageComponent> = TestBed.createComponent(ApiImageComponent);
    fixture.componentRef.setInput('imageId', 'b1');
    fixture.componentRef.setInput('load', load);
    fixture.componentRef.setInput('label', 'Banner der Menschen');
    await fixture.whenStable();

    expect(load.mock.calls).toEqual([['b1']]);
    expect(image.observed).toBe(true);

    fixture.destroy();
    expect(image.observed).toBe(false);
  });
});
