import { provideZonelessChangeDetection } from '@angular/core';

import { RUNTIME_CONFIG } from './app/core/runtime-config';
import { TEST_RUNTIME_CONFIG } from './testing/runtime-config';

/**
 * Provider fuer jeden TestBed-Test (angular.json, test.options.providersFile):
 * die App laeuft ohne zone.js (siehe app.config.ts), die Tests deshalb auch.
 * Die Laufzeit-Konfiguration laedt im Betrieb main.ts; hier steht eine feste.
 */
export default [provideZonelessChangeDetection(), { provide: RUNTIME_CONFIG, useValue: TEST_RUNTIME_CONFIG }];
