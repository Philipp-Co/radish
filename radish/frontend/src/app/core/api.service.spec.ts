import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Observable, firstValueFrom } from 'rxjs';

import { factionArticle, factionPage } from '../../testing/fraktionen';
import { newsEntry, newsPage } from '../../testing/news';
import { wantedPost } from '../../testing/wanted';
import { ApiService, FactionArticleInput, NewsPage } from './api.service';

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

  const topicInput = { name: 'Strategie', description: 'Wie man gewinnt.' };
  const threadInput = { title: 'Erster Zug', description: 'Kurz.', content: 'Lang.' };
  const postInput = { content: 'Ja.' };
  const ruleInput = { number: 3, name: 'Kein Spam', description: 'Einmal genuegt.' };
  const introInput = { content: 'Bitte lesen.' };

  it.each<[string, string, unknown, (api: ApiService) => Observable<unknown>]>([
    ['GET', '/api/forum/topics/7/', null, (service) => service.getForumTopic(7)],
    ['POST', '/api/forum/admin/topics/', topicInput, (service) => service.createForumTopic(topicInput)],
    ['PUT', '/api/forum/admin/topics/7/', topicInput, (service) => service.updateForumTopic(7, topicInput)],
    ['DELETE', '/api/forum/admin/topics/7/', null, (service) => service.deleteForumTopic(7)],
    ['GET', '/api/forum/rules/', null, (service) => service.listForumRules()],
    ['POST', '/api/forum/admin/rules/', ruleInput, (service) => service.createForumRule(ruleInput)],
    ['PUT', '/api/forum/admin/rules/7/', ruleInput, (service) => service.updateForumRule(7, ruleInput)],
    ['DELETE', '/api/forum/admin/rules/7/', null, (service) => service.deleteForumRule(7)],
    ['GET', '/api/forum/consequences/', null, (service) => service.listForumConsequences()],
    ['POST', '/api/forum/admin/consequences/', ruleInput, (service) => service.createForumConsequence(ruleInput)],
    ['PUT', '/api/forum/admin/consequences/7/', ruleInput, (service) => service.updateForumConsequence(7, ruleInput)],
    ['DELETE', '/api/forum/admin/consequences/7/', null, (service) => service.deleteForumConsequence(7)],
    ['GET', '/api/forum/rules/intro/', null, (service) => service.getForumRulesIntro()],
    ['PUT', '/api/forum/admin/rules/intro/', introInput, (service) => service.updateForumRulesIntro(introInput)],
    ['GET', '/api/forum/topics/7/threads/?page=2', null, (service) => service.listForumThreads(7, false, 2)],
    ['GET', '/api/forum/topics/7/threads/?page=2&closed=1', null, (service) => service.listForumThreads(7, true, 2)],
    ['POST', '/api/forum/topics/7/threads/', threadInput, (service) => service.createForumThread(7, threadInput)],
    ['GET', '/api/forum/threads/newest/', null, (service) => service.listNewestForumThreads()],
    ['GET', '/api/forum/threads/5/', null, (service) => service.getForumThread(5)],
    ['PUT', '/api/forum/threads/5/', threadInput, (service) => service.updateForumThread(5, threadInput)],
    ['DELETE', '/api/forum/threads/5/', null, (service) => service.deleteForumThread(5)],
    ['DELETE', '/api/forum/admin/threads/5/', null, (service) => service.deleteForumThreadAsAdmin(5)],
    ['PUT', '/api/forum/admin/threads/5/closed/', { closed: true }, (service) => service.setForumThreadClosed(5, true)],
    ['PUT', '/api/forum/admin/threads/5/topic/', { topic_id: 8 }, (service) => service.moveForumThread(5, 8)],
    ['GET', '/api/forum/threads/5/posts/?page=2', null, (service) => service.listForumPosts(5, 2)],
    ['POST', '/api/forum/threads/5/posts/', postInput, (service) => service.createForumPost(5, postInput)],
    ['PUT', '/api/forum/posts/3/', postInput, (service) => service.updateForumPost(3, postInput)],
    ['DELETE', '/api/forum/posts/3/', null, (service) => service.deleteForumPost(3)],
    ['DELETE', '/api/forum/admin/posts/3/', null, (service) => service.deleteForumPostAsAdmin(3)],
    ['DELETE', '/api/forum/attachments/a1/', null, (service) => service.deleteForumAttachment('a1')],
  ])('spricht das Forum mit %s %s an', (method, url, body, call) => {
    call(api).subscribe();

    expect(backend.expectOne({ method, url }).request.body).toEqual(body);
  });

  it('haengt ein Bild als Datei an einen Post', async () => {
    const file = new File(['png'], 'karte.png', { type: 'image/png' });
    const uploaded = firstValueFrom(api.uploadForumAttachment(3, file));

    const upload = backend.expectOne({ method: 'POST', url: '/api/forum/posts/3/attachments/' });
    expect((upload.request.body as FormData).get('file')).toBe(file);
    upload.flush({ id: 'a1' });

    expect(await uploaded).toEqual({ id: 'a1' });
  });

  it('laedt ein Bild eines Posts als Blob', async () => {
    const image = new Blob(['png'], { type: 'image/png' });
    const loaded = firstValueFrom(api.forumAttachmentBlob('a1'));

    backend.expectOne({ method: 'GET', url: '/api/forum/attachments/a1/' }).flush(image);

    expect(await loaded).toBe(image);
  });

  it('liest die Fraktionen und ihre Artikel, auch mit besonderen Zeichen im Namen', async () => {
    const factions = firstValueFrom(api.listFactions());
    const page = firstValueFrom(api.getFaction('Späher/Süd'));
    const articles = firstValueFrom(api.listFactionArticles());

    backend.expectOne('/api/fraktionen/factions/').flush({ factions: [{ name: 'Menschen', image_id: null }] });
    backend.expectOne('/api/fraktionen/factions/Sp%C3%A4her%2FS%C3%BCd/').flush(factionPage());
    backend.expectOne('/api/fraktionen/admin/articles/').flush({ articles: [factionArticle()] });

    expect(await factions).toEqual([{ name: 'Menschen', image_id: null }]);
    expect(await page).toEqual(factionPage());
    expect(await articles).toEqual([factionArticle()]);
  });

  const articleInput: FactionArticleInput = { kind: 'unit', faction: 'Menschen', name: 'Trupp', text: 'Zäh.' };

  it.each<[string, string, unknown, (api: ApiService) => Observable<unknown>]>([
    ['POST', '/api/fraktionen/admin/articles/', articleInput, (service) => service.createFactionArticle(articleInput)],
    ['PUT', '/api/fraktionen/admin/articles/7/', articleInput, (service) => service.updateFactionArticle(7, articleInput)],
    ['DELETE', '/api/fraktionen/admin/articles/7/', null, (service) => service.deleteFactionArticle(7)],
    ['DELETE', '/api/fraktionen/admin/articles/7/image/', null, (service) => service.deleteFactionArticleImage(7)],
    ['GET', '/api/fraktionen/images/b1/', null, (service) => service.factionImageBlob('b1')],
  ])('pflegt die Fraktionen mit %s %s', (method, url, body, call) => {
    call(api).subscribe();

    expect(backend.expectOne({ method, url }).request.body).toEqual(body);
  });

  it('setzt das Bild eines Artikels als Datei', () => {
    const file = new File(['png'], 'banner.png', { type: 'image/png' });
    api.uploadFactionArticleImage(7, file).subscribe();

    const upload = backend.expectOne({ method: 'PUT', url: '/api/fraktionen/admin/articles/7/image/' });
    expect((upload.request.body as FormData).get('file')).toBe(file);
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
