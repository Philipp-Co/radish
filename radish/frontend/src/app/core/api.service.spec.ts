import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Observable, firstValueFrom } from 'rxjs';

import { wantedPost } from '../../testing/wanted';
import { ApiService, WantedPost } from './api.service';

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

  const input = { title: 'Titel 7', text: 'Text 7' };

  it.each<[string, string, unknown, (api: ApiService) => Observable<WantedPost | void>]>([
    ['POST', '/api/admin/wanted/', input, (service) => service.createWantedPost(input)],
    ['PUT', '/api/admin/wanted/7/', input, (service) => service.updateWantedPost(7, input)],
    ['DELETE', '/api/admin/wanted/7/', null, (service) => service.deleteWantedPost(7)],
  ])('pflegt die Beitraege mit %s %s', (method, url, body, call) => {
    call(api).subscribe();

    expect(backend.expectOne({ method, url }).request.body).toEqual(body);
  });
});
