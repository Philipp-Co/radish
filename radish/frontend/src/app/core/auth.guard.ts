import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';

import { AuthService } from './auth.service';

/** Schuetzt /games und /game/:name -- ohne gueltigen Token geht's zu /login. */
export const authGuard: CanActivateFn = (_route, state) => {
  const auth = inject(AuthService);
  const router = inject(Router);

  if (auth.isAuthenticated()) {
    return true;
  }

  return router.createUrlTree(['/login'], { queryParams: { redirect: state.url } });
};

/**
 * Schuetzt die Seiten unter /games/admin ausser dem Armee-Katalog, zusaetzlich zu authGuard (das an der
 * Elternroute "games" sitzt und hier deshalb schon vorausgesetzt werden kann): nur mit
 * der Keycloak-Realm-Rolle "Radish-Admin" (siehe AuthService.isAdmin) geht
 * es weiter, sonst zurueck zum Hub (home/) -- anders als authGuard also
 * nicht zu /login, der Nutzer ist ja bereits angemeldet, ihm fehlt nur die
 * Rolle. Die eigentliche Durchsetzung passiert ohnehin serverseitig (siehe
 * radish/backend/api/interfaces/admin/roles/has_admin_role.py, HasAdminRole); das hier verhindert nur,
 * dass jemand ohne Rolle ueberhaupt die (dann ohnehin leere/fehlerhafte)
 * Adminseite aufruft.
 */
export const adminGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  const router = inject(Router);

  if (auth.isAdmin()) {
    return true;
  }

  return router.createUrlTree(['/games/home']);
};

/**
 * @brief Schuetzt den Rahmen des Adminbereichs: "Radish-Admin" oder "Admin-Armee", sonst zurueck zum Hub.
 *
 * Welche Seite darin welche Rolle braucht, pruefen adminGuard und armyAdminGuard an den Kind-Routen.
 */
export const adminAreaGuard: CanActivateFn = () => {
  const router = inject(Router);
  return inject(AuthService).canOpenAdmin() || router.createUrlTree(['/games/home']);
};

/**
 * @brief Schuetzt den Armee-Katalog: nur mit der Rolle "Admin-Armee", "Radish-Admin" genuegt nicht (ADR 8).
 *
 * Durchgesetzt wird die Rolle im Backend (radish/backend/api/interfaces/armies/roles/).
 */
export const armyAdminGuard: CanActivateFn = () => {
  const router = inject(Router);
  return inject(AuthService).isArmyAdmin() || router.createUrlTree(['/games/home']);
};

/**
 * @brief Fuehrt von /games/admin auf die erste Seite, die der Nutzer sehen darf.
 *
 * Ein Guard statt redirectTo: Weiterleitungen gelten vor authGuard, und wer abgemeldet kommt, merkte sich sonst
 * als Ziel eine Seite, die seine Rolle vielleicht nicht hergibt.
 */
export const adminStartGuard: CanActivateFn = () => {
  const start = inject(AuthService).isAdmin() ? 'servers' : 'catalog';
  return inject(Router).createUrlTree(['/games/admin', start]);
};

/**
 * @brief Schuetzt das Forum: nur mit der Rolle "Player" oder "Admin-Forum" geht es weiter, sonst zurueck zur Community.
 *
 * Setzt authGuard an der Elternroute "games" voraus. Durchgesetzt werden die Rollen im Backend
 * (radish/backend/api/interfaces/forum/roles/).
 */
export const forumGuard: CanActivateFn = () => {
  const router = inject(Router);
  return inject(AuthService).canUseForum() || router.createUrlTree(['/games/community']);
};

/**
 * @brief Schuetzt die Fraktionen: nur mit der Rolle "Player" oder "Admin-Fluff" geht es weiter, sonst zurueck zur Community.
 *
 * Setzt authGuard an der Elternroute "games" voraus. Durchgesetzt werden die Rollen im Backend
 * (radish/backend/api/interfaces/fraktionen/roles/).
 */
export const factionGuard: CanActivateFn = () => {
  const router = inject(Router);
  return inject(AuthService).canReadFactions() || router.createUrlTree(['/games/community']);
};
