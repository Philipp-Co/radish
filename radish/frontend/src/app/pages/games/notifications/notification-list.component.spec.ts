import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';

import { Notification, NotificationService } from '../../../core/notification.service';
import { NotificationListComponent } from './notification-list.component';

function notification(id: number, payload = `Text ${id}`): Notification {
  return { id, sender: `Absender ${id}`, created_at: '2026-12-25T10:15:00+00:00', payload };
}

describe('NotificationListComponent', () => {
  const notifications = signal<Notification[]>([]);
  const service = {
    notifications,
    start: vi.fn(),
    stop: vi.fn(),
    dismiss: vi.fn((id: number) => notifications.update((all) => all.filter((entry) => entry.id !== id))),
    dismissAll: vi.fn(() => notifications.set([])),
  };
  let fixture: ComponentFixture<NotificationListComponent>;
  let element: HTMLElement;

  const cards = () => Array.from(element.querySelectorAll('article'));
  const titles = () => cards().map((card) => card.querySelector('h2')!.textContent);

  async function show(shown: Notification[]): Promise<void> {
    notifications.set(shown);
    await fixture.whenStable();
  }

  async function click(button: Element): Promise<void> {
    (button as HTMLButtonElement).click();
    await fixture.whenStable();
  }

  beforeEach(async () => {
    vi.clearAllMocks();
    notifications.set([]);
    TestBed.configureTestingModule({ providers: [{ provide: NotificationService, useValue: service }] });
    fixture = TestBed.createComponent(NotificationListComponent);
    element = fixture.nativeElement;
    await fixture.whenStable();
  });

  it('verbindet, solange sie lebt, und steht auch leer fuer Screenreader bereit', () => {
    expect(service.start).toHaveBeenCalledTimes(1);
    expect(element.querySelector('[aria-live="polite"]')!.textContent!.trim()).toBe('');

    fixture.destroy();
    expect(service.stop).toHaveBeenCalledTimes(1);
  });

  it('zeigt Absender und Inhalt als reinen Text', async () => {
    await show([notification(1, '<b>Hallo</b>')]);

    expect(titles()).toEqual(['Absender 1']);
    expect(cards()[0].querySelector('.payload')!.textContent).toBe('<b>Hallo</b>');
    expect(element.querySelector('b')).toBeNull();
    expect(element.textContent).not.toContain('Alle schließen');
  });

  it('zeigt statt des technischen Absenders eine Ueberschrift', async () => {
    await show([{ ...notification(1), sender: 'social.chat' }]);

    expect(titles()).toEqual(['Nachricht']);
    expect(element.textContent).not.toContain('social.chat');
  });

  it('zeigt die neuesten drei und rueckt beim Schliessen nach', async () => {
    await show([5, 4, 3, 2, 1].map((id) => notification(id)));
    expect(titles()).toEqual(['Absender 5', 'Absender 4', 'Absender 3']);
    expect(element.textContent).toContain('Noch 2 weitere');

    await click(element.querySelector('[aria-label="Hinweis schließen: Text 4"]')!);
    expect(titles()).toEqual(['Absender 5', 'Absender 3', 'Absender 2']);
    expect(element.textContent).toContain('Noch 1 weitere');

    await click(element.querySelector('.summary button')!);
    expect(cards()).toEqual([]);
  });
});
