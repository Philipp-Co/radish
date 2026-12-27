import { HttpErrorResponse } from '@angular/common/http';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Subject } from 'rxjs';

import { ApiService } from '../../../../core/api.service';
import { AttachmentImageComponent } from './attachment-image.component';

describe('AttachmentImageComponent', () => {
  let loading: Subject<Blob>;
  let fixture: ComponentFixture<AttachmentImageComponent>;
  let page: HTMLElement;

  beforeEach(async () => {
    URL.createObjectURL = vi.fn(() => 'blob:bild');
    URL.revokeObjectURL = vi.fn();
    loading = new Subject<Blob>();
    const api = { forumAttachmentBlob: vi.fn(() => loading) };
    TestBed.configureTestingModule({ providers: [{ provide: ApiService, useValue: api }] });
    fixture = TestBed.createComponent(AttachmentImageComponent);
    fixture.componentRef.setInput('attachmentId', 'a1');
    fixture.componentRef.setInput('label', 'Bild 1 von 1 im Post von anna');
    await fixture.whenStable();
    page = fixture.nativeElement;
    expect(api.forumAttachmentBlob).toHaveBeenCalledWith('a1');
  });

  it('zeigt das geladene Bild, auf Klick gross, und gibt es am Ende frei', async () => {
    expect(page.textContent).toContain('Lade');
    loading.next(new Blob(['png']));
    await fixture.whenStable();
    expect(page.querySelector('img')!.getAttribute('src')).toBe('blob:bild');
    expect(page.querySelector('img')!.alt).toBe('Bild 1 von 1 im Post von anna');

    page.querySelector('button')!.click();
    await fixture.whenStable();
    expect(page.querySelector('app-image-lightbox .fit')).not.toBeNull();

    fixture.destroy();
    expect(URL.revokeObjectURL).toHaveBeenCalledWith('blob:bild');
  });

  it('sagt, wenn das Bild nicht zu laden ist', async () => {
    loading.error(new HttpErrorResponse({ status: 404 }));
    await fixture.whenStable();

    expect(page.querySelector('.error')!.textContent).toContain('nicht geladen');
  });
});
