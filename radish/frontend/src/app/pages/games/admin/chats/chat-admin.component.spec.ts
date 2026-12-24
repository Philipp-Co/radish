import { HttpErrorResponse } from '@angular/common/http';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { of, throwError } from 'rxjs';

import { ApiService } from '../../../../core/api.service';
import { ChatAdminComponent } from './chat-admin.component';

describe('ChatAdminComponent', () => {
  let api: { deleteAllChats: ReturnType<typeof vi.fn> };
  let fixture: ComponentFixture<ChatAdminComponent>;

  async function deleteAll(confirmed: boolean): Promise<HTMLElement> {
    vi.spyOn(window, 'confirm').mockReturnValue(confirmed);
    TestBed.configureTestingModule({ providers: [{ provide: ApiService, useValue: api }] });
    fixture = TestBed.createComponent(ChatAdminComponent);
    await fixture.whenStable();
    const el = fixture.nativeElement as HTMLElement;
    el.querySelector('button')!.click();
    await fixture.whenStable();
    return el;
  }

  beforeEach(() => {
    api = { deleteAllChats: vi.fn(() => of(undefined)) };
  });

  afterEach(() => vi.restoreAllMocks());

  it('loescht nichts, wenn die Rueckfrage abgebrochen wird', async () => {
    await deleteAll(false);
    expect(api.deleteAllChats).not.toHaveBeenCalled();
  });

  it('loescht nach Rueckfrage und meldet es', async () => {
    const el = await deleteAll(true);
    expect(api.deleteAllChats).toHaveBeenCalledTimes(1);
    expect(el.querySelector('[role=status]')?.textContent).toBe('Alle Nachrichten sind gelöscht.');
  });

  it('zeigt die Fehlermeldung', async () => {
    api.deleteAllChats.mockReturnValue(throwError(() => new HttpErrorResponse({ status: 500 })));
    const el = await deleteAll(true);
    expect(el.querySelector('.error')?.textContent).toBe('Nachrichten konnten nicht gelöscht werden.');
    expect(el.querySelector('[role=status]')).toBeNull();
  });
});
