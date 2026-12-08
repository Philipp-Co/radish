import { bootstrapApplication } from '@angular/platform-browser';
import { appConfig } from './app/app.config';
import { AppComponent } from './app/app.component';
import { RUNTIME_CONFIG, loadRuntimeConfig } from './app/core/runtime-config';

// Erst die Laufzeit-Konfiguration (Keycloak-Adresse), dann die App: AuthService
// braucht sie schon beim Erzeugen.
loadRuntimeConfig()
  .then((config) =>
    bootstrapApplication(AppComponent, {
      ...appConfig,
      providers: [...appConfig.providers, { provide: RUNTIME_CONFIG, useValue: config }],
    }),
  )
  .catch((err) => console.error(err));
