import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { ActivatedRouteSnapshot, RouterStateSnapshot, UrlTree, provideRouter } from '@angular/router';
import { Router } from '@angular/router';

import { adminGuard, armyAdminGuard, authGuard, factionGuard, forumGuard } from './auth.guard';
import { AuthService } from './auth.service';

describe('Guards', () => {
  const isAuthenticated = signal(false);
  const isAdmin = signal(false);
  const isArmyAdmin = signal(false);

  beforeEach(() => {
    isAuthenticated.set(false);
    isAdmin.set(false);
    isArmyAdmin.set(false);
    TestBed.configureTestingModule({
      providers: [provideRouter([]), { provide: AuthService, useValue: { isAuthenticated, isAdmin, isArmyAdmin } }],
    });
  });

  const run = (guard: typeof authGuard, url = '/games/armies') =>
    TestBed.runInInjectionContext(() =>
      guard({} as ActivatedRouteSnapshot, { url } as RouterStateSnapshot),
    );
  const serialize = (result: unknown) => TestBed.inject(Router).serializeUrl(result as UrlTree);

  describe('authGuard', () => {
    it('laesst Angemeldete durch', () => {
      isAuthenticated.set(true);
      expect(run(authGuard)).toBe(true);
    });

    it('schickt Abgemeldete zu /login und merkt sich das Ziel', () => {
      expect(serialize(run(authGuard, '/game/alpha'))).toBe('/login?redirect=%2Fgame%2Falpha');
    });
  });

  describe('adminGuard', () => {
    it('laesst Admins durch', () => {
      isAdmin.set(true);
      expect(run(adminGuard)).toBe(true);
    });

    it('schickt Angemeldete ohne Rolle zum Hub statt zu /login', () => {
      isAuthenticated.set(true);
      expect(serialize(run(adminGuard))).toBe('/games/home');
    });
  });

  it('trennt "Radish-Admin" und "Admin-Armee": keine Rolle oeffnet den Teil der anderen', () => {
    isAdmin.set(true);
    expect(run(adminGuard)).toBe(true);
    expect(serialize(run(armyAdminGuard))).toBe('/games/home');

    isAdmin.set(false);
    isArmyAdmin.set(true);
    expect(serialize(run(adminGuard))).toBe('/games/home');
    expect(run(armyAdminGuard)).toBe(true);
  });
});

describe('forumGuard', () => {
  it.each([
    [true, true],
    [false, '/games/community'],
  ])('fuehrt mit Zugang %s zu %s', (canUseForum, expected) => {
    TestBed.configureTestingModule({
      providers: [provideRouter([]), { provide: AuthService, useValue: { canUseForum: signal(canUseForum) } }],
    });

    const result = TestBed.runInInjectionContext(() =>
      forumGuard({} as ActivatedRouteSnapshot, {} as RouterStateSnapshot),
    );

    expect(result === true || TestBed.inject(Router).serializeUrl(result as UrlTree)).toBe(expected);
  });
});

describe('factionGuard', () => {
  it.each([
    [true, true],
    [false, '/games/community'],
  ])('fuehrt mit Zugang %s zu %s', (canReadFactions, expected) => {
    TestBed.configureTestingModule({
      providers: [provideRouter([]), { provide: AuthService, useValue: { canReadFactions: signal(canReadFactions) } }],
    });

    const result = TestBed.runInInjectionContext(() =>
      factionGuard({} as ActivatedRouteSnapshot, {} as RouterStateSnapshot),
    );

    expect(result === true || TestBed.inject(Router).serializeUrl(result as UrlTree)).toBe(expected);
  });
});
