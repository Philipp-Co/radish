import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Observable, firstValueFrom } from 'rxjs';

import { newsEntry, newsPage } from '../../testing/news';
import { wantedPost } from '../../testing/wanted';
import { ApiService, NewsPage } from './api.service';

describe('ApiService', () => {
  let api: ApiService;
  let backend: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    api = TestBed.inject(ApiService);
    backend = TestBed.inject(HttpTestingController);
  });

  afterEach(() => backend.verify());

  it('liest die Beitraege von "Radish sucht" ueber die oeffentliche Adresse', async () => {
    const posts = firstValueFrom(api.listWantedPosts());

    backend.expectOne({ method: 'GET', url: '/api/public/wanted/' }).flush({ posts: [wantedPost(2), wantedPost(1)] });

    expect(await posts).toEqual([wantedPost(2), wantedPost(1)]);
  });

  it.each<[string, (api: ApiService) => Observable<NewsPage>]>([
    ['/api/public/news/', (service) => service.listNews(2)],
    ['/api/admin/news/', (service) => service.listAllNews(2)],
  ])('liest eine Seite der News ueber %s', async (address, call) => {
    const page = firstValueFrom(call(api));

    backend.expectOne({ method: 'GET', url: `${address}?page=2` }).flush(newsPage([newsEntry(1)], 2, 21));

    expect(await page).toEqual(newsPage([newsEntry(1)], 2, 21));
  });

  const input = { title: 'Titel 7', text: 'Text 7' };
  const newsInput = { ...input, published_at: '2026-12-31T23:00:00Z' };

  it.each<[string, string, unknown, (api: ApiService) => Observable<unknown>]>([
    ['POST', '/api/admin/wanted/', input, (service) => service.createWantedPost(input)],
    ['PUT', '/api/admin/wanted/7/', input, (service) => service.updateWantedPost(7, input)],
    ['DELETE', '/api/admin/wanted/7/', null, (service) => service.deleteWantedPost(7)],
    ['POST', '/api/admin/news/', newsInput, (service) => service.createNews(newsInput)],
    ['PUT', '/api/admin/news/7/', newsInput, (service) => service.updateNews(7, newsInput)],
    ['DELETE', '/api/admin/news/7/', null, (service) => service.deleteNews(7)],
  ])('pflegt die Beitraege mit %s %s', (method, url, body, call) => {
    call(api).subscribe();

    expect(backend.expectOne({ method, url }).request.body).toEqual(body);
  });

  const licenseInput = { name: 'RxJS', usage: 'Frontend', license: 'Apache-2.0', license_url: 'https://example.com/' };

  it.each<[string, string, unknown, (api: ApiService) => Observable<unknown>]>([
    ['GET', '/api/public/impressum/', null, (service) => service.getImpressum()],
    ['PATCH', '/api/admin/impressum/', { phone: '1' }, (service) => service.updateImpressum({ phone: '1' })],
    ['GET', '/api/public/datenschutz/', null, (service) => service.getDatenschutz()],
    ['PATCH', '/api/admin/datenschutz/', { officer_name: 'A' }, (service) => service.updateDatenschutz({ officer_name: 'A' })],
    ['GET', '/api/public/lizenzen/', null, (service) => service.listLicenses()],
    ['POST', '/api/admin/lizenzen/', licenseInput, (service) => service.addLicense(licenseInput)],
    ['DELETE', '/api/admin/lizenzen/7/', null, (service) => service.removeLicense(7)],
  ])('liest und pflegt die Rechtsseiten mit %s %s', (method, url, body, call) => {
    call(api).subscribe();

    expect(backend.expectOne({ method, url }).request.body).toEqual(body);
  });
});
