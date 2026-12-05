#include <radish/view/view.h>
#include <radish/view/iso_map_view.h>
#include <radish/view/unit_info_view.h>
#include <radish/view/context_menu/context_menu_view.h>
#include <radish/view/deployment_view.h>
#include <radish/view/debug/debug_view.h>
#include <radish/view/end_turn_view.h>
#include <radish/view/camera_control.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>


///
/// Groesse der UnitInfoView (view/view.h): so breit, in Pixeln, und hoechstens
/// so hoch, in Prozent der Zeichenflaeche -- ihre Hoehe passt sich dem Inhalt an.
///
#define RAD_VIEW_INFO_WIDTH 360
#define RAD_VIEW_UNIT_INFO_MAX_HEIGHT_PERCENT 100

///
/// Sie hat eine eigene, groessere Schrift als die anderen Views.
///
#define RAD_VIEW_INFO_FONT_SIZE 32

///
/// Groesse der EndTurnView (view/view.h), in Pixeln: so breit, hoechstens so
/// breit wie die Zeichenflaeche, und so hoch.
///
#define RAD_VIEW_END_TURN_WIDTH 320
#define RAD_VIEW_END_TURN_HEIGHT 44

///
/// Platz fuer eine Zeile der UnitInfoView samt abschliessender Null
/// (RAD_ViewFillUnitInfo): eine Anzahl, "x ", ein Name aus model/unit.h.
///
#define RAD_VIEW_UNIT_INFO_LINE_MAX (16 + RAD_CLIENT_UNIT_NAME_MAX)

///
/// Breite der DebugView (view/view.h), in Pixeln, und wie lange jede Messung
/// der RootView laeuft, bevor sie ihr den Durchschnitt gibt, in Millisekunden
/// (RAD_ViewDebugMetrics_t).
///
#define RAD_VIEW_DEBUG_WIDTH 200
#define RAD_VIEW_MEASURE_INTERVAL_MS 1000

///
/// Wie lange nach RAD_CreateView "max update" noch nicht gemessen wird, in
/// Millisekunden: die ersten Frames sind langsamer -- Schrift, erste Texte,
/// der Browser uebersetzt noch -- und stuenden sonst fuer immer als Maximum da.
///
#define RAD_VIEW_MAX_UPDATE_DELAY_MS 5000

///
/// Groesse der Liste der DeploymentView (view/view.h): so breit, in Pixeln,
/// hoechstens so breit wie die Zeichenflaeche, und so hoch wie ein Drittel
/// davon.
///
#define RAD_VIEW_UNIT_DEPLOYMENT_WIDTH 200

///
/// Der Knopf der DeploymentView: Radius und Abstand zum linken und unteren
/// Rand, in Pixeln.
///
#define RAD_VIEW_DEPLOYMENT_RADIUS 48
#define RAD_VIEW_DEPLOYMENT_MARGIN 16

///
/// Id eines Elements, das es auf keiner Seite gibt: das Ziel fuer SDLs
/// Tastatur-Listener (SDL_HINT_EMSCRIPTEN_KEYBOARD_ELEMENT), damit es keines
/// findet. Ohne "#" davor -- "#window", "#canvas" usw. sind bei SDL besondere
/// Ziele.
///
#define RAD_VIEW_NO_KEYBOARD_ELEMENT "radish-no-keyboard"

///
/// Groesse der ContextMenuView (view/view.h): Radius des Rings, in Pixeln.
/// Ihre Eintraege legt sie selbst an (view/context_menu/context_menu_view.h).
///
#define RAD_VIEW_CONTEXT_MENU_RADIUS 200


///
/// Was die RootView fuer die DebugView misst. Jede Messung laeuft fuer sich,
/// mit eigenem Intervall: nach RAD_VIEW_MEASURE_INTERVAL_MS gibt sie der
/// DebugView ihren Durchschnitt und beginnt neu.
///
/// "avg fps" (RAD_ViewMeasureFps): seit wann gezaehlt wird, in SDL-Ticks, und
/// wie viele Frames seitdem gezeichnet wurden.
///
typedef struct
{
    uint64_t interval_start;
    uint32_t frames;
} RAD_ViewFpsMetric_t;

///
/// "avg update" und "max update" (RAD_ViewStartUpdateTimeMeasurement,
/// RAD_ViewEndUpdateTimeMeasurement): seit wann gemessen wird, in SDL-Ticks;
/// wann die laufende Messung begonnen hat und wie lange alle seitdem beendeten
/// zusammen gedauert haben -- in Schritten von SDL_GetPerformanceCounter --
/// und wie viele das waren. Dazu ab wann, in SDL-Ticks, die laengste Messung
/// mitzaehlt, und die laengste seitdem: sie gehoert zu keinem Intervall und
/// wird nie zurueckgesetzt.
///
typedef struct
{
    uint64_t interval_start;
    uint64_t start;
    uint64_t total;
    uint32_t count;
    uint64_t max_start;
    uint64_t max;
} RAD_ViewUpdateTimeMetric_t;

typedef struct
{
    RAD_ViewFpsMetric_t fps;
    RAD_ViewUpdateTimeMetric_t update_time;
} RAD_ViewDebugMetrics_t;


///
/// Die Struktur steht hier und nicht im Header: an Fenster, Renderer und Schrift
/// soll niemand vorbei an RAD_CreateView/RAD_DestroyView herankommen.
///
struct RAD_RootView
{
    SDL_Window *window;
    SDL_Renderer *renderer;
    RAD_Font_t *font;
    RAD_Font_t *info_font;
    RAD_IsoMapView_t *iso_map_view;
    RAD_UnitInfoView_t *unit_info_view;
    RAD_ContextMenuView_t *context_menu_view;
    RAD_DeploymentView_t *deployment_view;
    RAD_DebugView_t *debug_view;
    RAD_EndTurnView_t *end_turn_view;

    ///
    /// Was sie fuer die DebugView misst.
    ///
    RAD_ViewDebugMetrics_t debug_metrics;

    bool unit_info_visible;

    ///
    /// Haelt keine eigenen Ressourcen (view/camera_control.h) -- abzuraeumen ist
    /// sie mit der RootView selbst.
    ///
    RAD_CameraControl_t camera_control;

    ///
    /// Gehoeren dem Aufrufer (view/view.h, RAD_CreateView).
    ///
    RAD_IsoMap_t *map;

    ///
    /// Die Verbindung zum Backend: die RootView liest daraus die eigene
    /// Spieler-Id (RAD_ViewHandleLeftClick), die ContextMenuView schickt
    /// darueber Kommandos. Gehoert dem Aufrufer.
    ///
    RAD_IoNetSession_t *session;

    ///
    /// Woher die Reserve des eigenen Spielers kommt (RAD_ViewHandleLeftClick).
    /// Gehoert dem Aufrufer.
    ///
    const RAD_ClientWorld_t *world;

    ///
    /// Das Feld unter dem Mauszeiger (view/focus.h); die IsoMapView schreibt
    /// es, die RootView liest daraus die Einheit fuer die UnitInfoView
    /// (RAD_ViewHoveredUnit). Gehoert dem Aufrufer.
    ///
    const RAD_ClientFocus_t *focus;

    ///
    /// Welche Einheit die UnitInfoView gerade zeigt (RAD_ViewSyncUnitInfo); NULL
    /// fuer keine. Die RootView beobachtet sie, solange sie sie zeigt: meldet sie
    /// "changed", ist die Anzeige veraltet ("unit_info_stale"), meldet sie
    /// "removed", zeigt sie keine mehr. Gehoert der Welt.
    ///
    const RAD_ClientUnit_t *shown_unit;
    bool unit_info_stale;
};


static void RAD_ViewHandleEvent(RAD_RootView_t *view, const SDL_Event *event);
static void RAD_ViewHandleMouseMotion(RAD_RootView_t *view, const SDL_MouseMotionEvent *motion);
static bool RAD_ViewHandleMouseButton(RAD_RootView_t *view, const SDL_MouseButtonEvent *button);
static bool RAD_ViewHandleDeploymentButton(RAD_RootView_t *view, const SDL_MouseButtonEvent *button);
static bool RAD_ViewCreateMenus(RAD_RootView_t *view, int32_t drawable_width, int32_t drawable_height,
                                RAD_IoNetSession_t *session, RAD_IsoMap_t *map, const RAD_ClientWorld_t *world);
static void RAD_ViewHandleLeftClick(RAD_RootView_t *view);
static bool RAD_ViewPlaceContextMenu(RAD_RootView_t *view);
static void RAD_ViewUpdateContextMenu(RAD_RootView_t *view);
static const RAD_ClientUnit_t* RAD_ViewHoveredUnit(const RAD_RootView_t *view);
static void RAD_ViewSyncUnitInfo(RAD_RootView_t *view);
static void RAD_ViewShowUnit(RAD_RootView_t *view, const RAD_ClientUnit_t *unit);
static void RAD_ViewFillUnitInfo(RAD_UnitInfoView_t *unit_info_view, const RAD_ClientUnit_t *unit);
static bool RAD_ViewSameLoadout(const RAD_ClientMember_t *a, const RAD_ClientMember_t *b);
static void RAD_ViewOnShownUnitChanged(void *user_argument, const RAD_ClientUnit_t *unit);
static void RAD_ViewOnShownUnitRemoved(void *user_argument, const RAD_ClientUnit_t *unit);
static void RAD_ViewOnAim(void *user_argument, RAD_NetEntityId_t unit, int32_t x, int32_t y);
static void RAD_ViewOnReleaseAim(void *user_argument, RAD_NetEntityId_t unit);
static void RAD_ViewMeasureFps(RAD_ViewFpsMetric_t *fps, RAD_DebugView_t *debug_view);
static void RAD_ViewStartUpdateTimeMeasurement(RAD_ViewUpdateTimeMetric_t *update_time);
static void RAD_ViewEndUpdateTimeMeasurement(RAD_ViewUpdateTimeMetric_t *update_time, RAD_DebugView_t *debug_view);
static double RAD_ViewPerformanceCounterToMs(uint64_t counter);


RAD_RootView_t* RAD_CreateView(
    const char *title,
    int32_t width,
    int32_t height,
    const char *font_path,
    int32_t font_size,
    RAD_IsoMap_t *map,
    RAD_IoNetSession_t *session,
    const RAD_ClientWorld_t *world,
    RAD_ClientFocus_t *focus
)
{
    RAD_RootView_t *view = malloc(sizeof(struct RAD_RootView));
    if(view == NULL)
    {
        return NULL;
    }

    *view = (struct RAD_RootView){
        .window = NULL,
        .renderer = NULL,
        .font = NULL,
        .info_font = NULL,
        .iso_map_view = NULL,
        .unit_info_view = NULL,
        .context_menu_view = NULL,
        .deployment_view = NULL,
        .debug_view = NULL,
        .end_turn_view = NULL,
        .debug_metrics = {
            .fps = { .interval_start = 0, .frames = 0 },
            .update_time = { .interval_start = 0, .start = 0, .total = 0, .count = 0, .max_start = 0, .max = 0 }
        },
        .unit_info_visible = true,
        .map = map,
        .session = session,
        .world = world,
        .focus = focus,
        .shown_unit = NULL,
        .unit_info_stale = false
    };

    // Keine Tastatur: der Client wertet keine Taste aus. Ohne den Hint haengt
    // SDLs Emscripten-Backend keydown/keyup/keypress an "window" und schluckt
    // damit Tasten auf der ganzen Seite. Ein Element mit dieser Id gibt es
    // nicht; Emscripten findet kein Ziel und registriert nichts. Muss vor
    // SDL_CreateWindow stehen, dort meldet SDL seine Handler an.
    SDL_SetHint(SDL_HINT_EMSCRIPTEN_KEYBOARD_ELEMENT, RAD_VIEW_NO_KEYBOARD_ELEMENT);

    if(SDL_Init(SDL_INIT_VIDEO) != 0)
    {
        printf("SDL_Init: %s\n", SDL_GetError());
        free(view);
        return NULL;
    }

    view->window = SDL_CreateWindow(title, SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED,
                                    width, height, SDL_WINDOW_SHOWN);
    if(view->window == NULL)
    {
        printf("SDL_CreateWindow: %s\n", SDL_GetError());
        RAD_DestroyView(&view);
        return NULL;
    }

    view->renderer = SDL_CreateRenderer(view->window, -1, SDL_RENDERER_ACCELERATED);
    if(view->renderer == NULL)
    {
        printf("SDL_CreateRenderer: %s\n", SDL_GetError());
        RAD_DestroyView(&view);
        return NULL;
    }

    // Beide Groessen aus demselben Atlas; warum es nicht klappt, meldet
    // RAD_CreateFont selbst.
    view->font = RAD_CreateFont(view->renderer, font_path, font_size);
    view->info_font = RAD_CreateFont(view->renderer, font_path, RAD_VIEW_INFO_FONT_SIZE);
    if(view->font == NULL || view->info_font == NULL)
    {
        RAD_DestroyView(&view);
        return NULL;
    }

    int drawable_width = 0, drawable_height = 0;
    SDL_GetWindowSizeInPixels(view->window, &drawable_width, &drawable_height);

    view->camera_control = RAD_CreateCameraControl(map, drawable_width, drawable_height);

    view->iso_map_view = RAD_CreateIsoMapView(0, 0, drawable_width, drawable_height, map, world, focus, session);
    if(view->iso_map_view == NULL)
    {
        printf("Keine IsoMapView\n");
        RAD_DestroyView(&view);
        return NULL;
    }

    // Am unteren rechten Rand, hoechstens halb so breit wie die Zeichenflaeche.
    const int32_t info_width = (drawable_width >= 2 * RAD_VIEW_INFO_WIDTH) ? RAD_VIEW_INFO_WIDTH : drawable_width / 2;
    const int32_t unit_info_max_height = (drawable_height * RAD_VIEW_UNIT_INFO_MAX_HEIGHT_PERCENT) / 100;
    view->unit_info_view = RAD_CreateUnitInfoView(
        drawable_width - info_width,
        drawable_height - unit_info_max_height,
        info_width,
        unit_info_max_height,
        view->info_font
    );
    if(view->unit_info_view == NULL)
    {
        printf("Keine UnitInfoView\n");
        RAD_DestroyView(&view);
        return NULL;
    }

    // Unten mittig.
    const int32_t end_turn_width = (drawable_width >= RAD_VIEW_END_TURN_WIDTH) ? RAD_VIEW_END_TURN_WIDTH : drawable_width;
    view->end_turn_view = RAD_CreateEndTurnView(
        (drawable_width - end_turn_width) / 2,
        drawable_height - RAD_VIEW_END_TURN_HEIGHT,
        end_turn_width,
        RAD_VIEW_END_TURN_HEIGHT,
        view->font,
        world,
        session
    );
    if(view->end_turn_view == NULL)
    {
        printf("Keine EndTurnView\n");
        RAD_DestroyView(&view);
        return NULL;
    }

    if(!RAD_ViewCreateMenus(view, drawable_width, drawable_height, session, map, world))
    {
        RAD_DestroyView(&view);
        return NULL;
    }

    // In der linken oberen Ecke, hoechstens so breit wie die Zeichenflaeche;
    // die Hoehe folgt ihrem Inhalt.
    const int32_t debug_width = (drawable_width >= RAD_VIEW_DEBUG_WIDTH) ? RAD_VIEW_DEBUG_WIDTH : drawable_width;
    view->debug_view = RAD_CreateDebugView(
        0,
        0,
        debug_width,
        drawable_height,
        view->font
    );
    if(view->debug_view == NULL)
    {
        printf("Keine DebugView\n");
        RAD_DestroyView(&view);
        return NULL;
    }

    const uint64_t now = SDL_GetTicks64();
    view->debug_metrics.fps.interval_start = now;
    view->debug_metrics.update_time.interval_start = now;
    view->debug_metrics.update_time.max_start = now + RAD_VIEW_MAX_UPDATE_DELAY_MS;

    return view;
}

///
/// Baut auch eine halb angelegte Komponente ab (RAD_CreateView im Fehlerfall):
/// SDL ist dann schon initialisiert, Fenster, Renderer, Schriften
/// oder eine der Views womoeglich noch NULL.
///
void RAD_DestroyView(RAD_RootView_t **view)
{
    RAD_RootView_t *v = *view;

    if(v->debug_view != NULL)
    {
        RAD_DestroyDebugView(&v->debug_view);
    }
    if(v->context_menu_view != NULL)
    {
        RAD_DestroyContextMenuView(&v->context_menu_view);
    }
    RAD_DestroyDeploymentView(&v->deployment_view);
    if(v->end_turn_view != NULL)
    {
        RAD_DestroyEndTurnView(&v->end_turn_view);
    }
    // Die Welt lebt laenger: ohne Abmelden riefe die Einheit spaeter eine
    // RootView, die es nicht mehr gibt.
    RAD_ViewShowUnit(v, NULL);
    if(v->unit_info_view != NULL)
    {
        RAD_DestroyUnitInfoView(&v->unit_info_view);
    }
    if(v->iso_map_view != NULL)
    {
        RAD_DestroyIsoMapView(&v->iso_map_view);
    }
    // Vor dem Renderer: an ihm haengen ihre Texturen.
    if(v->font != NULL)
    {
        RAD_DestroyFont(&v->font);
    }
    if(v->info_font != NULL)
    {
        RAD_DestroyFont(&v->info_font);
    }
    if(v->renderer != NULL)
    {
        SDL_DestroyRenderer(v->renderer);
    }
    if(v->window != NULL)
    {
        SDL_DestroyWindow(v->window);
    }

    SDL_Quit();

    free(v);
    *view = NULL;
}

void RAD_UpdateView(RAD_RootView_t *view)
{
    RAD_ViewStartUpdateTimeMeasurement(&view->debug_metrics.update_time);

    SDL_Event event;
    while(SDL_PollEvent(&event))
    {
        RAD_ViewHandleEvent(view, &event);
    }

    SDL_SetRenderDrawColor(view->renderer, 0, 0, 0, 255);
    SDL_RenderClear(view->renderer);
    RAD_UpdateIsoMapView(view->iso_map_view, view->renderer);
    // Weg und Reichweite liegen auf der Karte, unter allem anderen.
    RAD_UpdateContextMenuViewOverlay(view->context_menu_view, view->renderer);
    RAD_UpdateDeploymentViewOverlay(view->deployment_view, view->renderer);
    RAD_ViewSyncUnitInfo(view);
    if(view->unit_info_visible && view->shown_unit != NULL)
    {
        RAD_UpdateUnitInfoView(view->unit_info_view, view->renderer);
    }
    RAD_UpdateEndTurnView(view->end_turn_view, view->renderer);
    RAD_UpdateDeploymentView(view->deployment_view, view->renderer);
    RAD_ViewUpdateContextMenu(view);
    RAD_UpdateDebugView(view->debug_view, view->renderer);
    SDL_RenderPresent(view->renderer);

    RAD_ViewMeasureFps(&view->debug_metrics.fps, view->debug_view);
    RAD_ViewEndUpdateTimeMeasurement(&view->debug_metrics.update_time, view->debug_view);
}

bool RAD_ViewIsBusy(const RAD_RootView_t *view)
{
    return RAD_IsoMapViewIsBusy(view->iso_map_view);
}

void RAD_ViewSetUnitInfoVisible(RAD_RootView_t *view, bool visible)
{
    view->unit_info_visible = visible;
}

SDL_Renderer* RAD_ViewRenderer(const RAD_RootView_t *view)
{
    return view->renderer;
}

const RAD_Font_t* RAD_ViewFont(const RAD_RootView_t *view)
{
    return view->font;
}


///
/// Ein SDL-Ereignis aus RAD_UpdateView (view/view.h).
///
static void RAD_ViewHandleEvent(RAD_RootView_t *view, const SDL_Event *event)
{
    // Zuerst die Kamera: die rechte Maustaste gehoert ihr.
    if(RAD_CameraControlHandleEvent(&view->camera_control, event))
    {
        return;
    }

    if((event->type == SDL_MOUSEBUTTONDOWN || event->type == SDL_MOUSEBUTTONUP)
       && RAD_ViewHandleMouseButton(view, &event->button))
    {
        return;
    }

    if(event->type == SDL_MOUSEBUTTONUP && event->button.button == SDL_BUTTON_LEFT)
    {
        RAD_ViewHandleLeftClick(view);
    }
    else if(event->type == SDL_MOUSEMOTION)
    {
        RAD_ViewHandleMouseMotion(view, &event->motion);
    }
    else if(event->type == SDL_WINDOWEVENT && event->window.event == SDL_WINDOWEVENT_LEAVE)
    {
        // Ohne Maus im Fenster steht sie auch ueber keinem Knopf mehr.
        RAD_EndTurnViewHandleMouseLeave(view->end_turn_view);
    }

    // Alles andere wird vorerst verworfen.
}

///
/// Eine Mausbewegung aus RAD_ViewHandleEvent: geht zuerst an die EndTurnView,
/// fuer ihr Mouse-Over -- die nimmt sie nicht fuer sich --, dann an die
/// ContextMenuView, wenn sie zu sehen ist, und, wenn die sie nicht nimmt, an
/// die IsoMapView.
/// Ueber einem Eintrag der ContextMenuView sieht die IsoMapView sie also auch,
/// ueber ihrer UnitDeploymentView oder waehrend die gezogen wird nicht. Die
/// Kamera-Steuerung hat sie vorher gesehen, auch waehrend sie die Kamera
/// zieht.
///
static void RAD_ViewHandleMouseMotion(RAD_RootView_t *view, const SDL_MouseMotionEvent *motion)
{
    RAD_EndTurnViewHandleMouseMotion(view->end_turn_view, motion);
    if(RAD_DeploymentViewHandleMouseMotion(view->deployment_view, motion))
    {
        return;
    }
    if(RAD_ViewPlaceContextMenu(view)
       && RAD_ContextMenuViewHandleMouseMotion(view->context_menu_view, motion))
    {
        return;
    }
    RAD_IsoMapViewHandleMouseMotion(view->iso_map_view, motion);
}

///
/// Das Loslassen der linken Maustaste aus RAD_ViewHandleEvent. Meldet der
/// ContextMenuView das angeklickte Feld -- das im Fokus, die Maus steht ja
/// darauf (RAD_ViewHandleMouseMotion), NULL neben den Feldern. Ob sie sich
/// oeffnet oder schliesst, entscheidet ihre Zustandsmaschine
/// (view/context_menu/context_menu_state_machine.h), ebenso, welche Eintraege
/// sie zeigt und ueber welchem Feld sie steht. Oeffnet sie sich, gibt die
/// RootView ihr die Reserve.
///
static void RAD_ViewHandleLeftClick(RAD_RootView_t *view)
{
    if(RAD_DeploymentViewIsOpen(view->deployment_view))
    {
        RAD_DeploymentViewOnTileSelected(view->deployment_view, view->focus->tile);
        return;
    }
    RAD_ContextMenuViewOnTileSelected(view->context_menu_view, view->focus->tile);
}

///
/// Ein Maustasten-Ereignis aus RAD_ViewHandleEvent: zuerst an die
/// ContextMenuView -- sie liegt ueber allem, was einen ihrer Eintraege trifft,
/// gehoert ihr --, dann an DeploymentView und EndTurnView. true, wenn eine es
/// genommen hat; dann waehlt es kein Feld aus.
///
static bool RAD_ViewHandleMouseButton(RAD_RootView_t *view, const SDL_MouseButtonEvent *button)
{
    if(RAD_ViewPlaceContextMenu(view) && RAD_ContextMenuViewHandleMouseButton(view->context_menu_view, button))
    {
        return true;
    }
    return RAD_ViewHandleDeploymentButton(view, button) || RAD_EndTurnViewHandleMouseButton(view->end_turn_view, button);
}

///
/// Gibt "button" an die DeploymentView. Oeffnet sie sich damit, schliesst sich
/// die ContextMenuView: Feldauswahl und Markierung gehoeren dann ihr.
///
static bool RAD_ViewHandleDeploymentButton(RAD_RootView_t *view, const SDL_MouseButtonEvent *button)
{
    const bool was_open = RAD_DeploymentViewIsOpen(view->deployment_view);
    if(!RAD_DeploymentViewHandleMouseButton(view->deployment_view, button))
    {
        return false;
    }
    if(!was_open && RAD_DeploymentViewIsOpen(view->deployment_view))
    {
        RAD_ContextMenuViewClose(view->context_menu_view);
    }
    return true;
}

///
/// Legt ContextMenuView und DeploymentView an. false, wenn eine fehlt -- was
/// schon angelegt ist, baut RAD_DestroyView ab.
///
static bool RAD_ViewCreateMenus(RAD_RootView_t *view, int32_t drawable_width, int32_t drawable_height,
                                RAD_IoNetSession_t *session, RAD_IsoMap_t *map, const RAD_ClientWorld_t *world)
{
    // Wo sie steht, setzt RAD_UpdateView jeden Frame neu (RAD_ViewUpdateContextMenu).
    view->context_menu_view = RAD_CreateContextMenuView(0, 0, RAD_VIEW_CONTEXT_MENU_RADIUS, session, map, world);

    // Unten links, die Liste darueber ein Drittel so hoch wie die Zeichenflaeche.
    const int32_t list_width = (drawable_width >= RAD_VIEW_UNIT_DEPLOYMENT_WIDTH) ? RAD_VIEW_UNIT_DEPLOYMENT_WIDTH : drawable_width;
    view->deployment_view = RAD_CreateDeploymentView(
        RAD_VIEW_DEPLOYMENT_MARGIN + RAD_VIEW_DEPLOYMENT_RADIUS,
        drawable_height - RAD_VIEW_DEPLOYMENT_MARGIN - RAD_VIEW_DEPLOYMENT_RADIUS,
        RAD_VIEW_DEPLOYMENT_RADIUS,
        list_width,
        drawable_height / 3,
        view->font,
        world,
        session,
        map
    );
    if(view->context_menu_view == NULL || view->deployment_view == NULL)
    {
        printf("Keine ContextMenuView oder DeploymentView\n");
        return false;
    }

    RAD_ContextMenuViewSetColor(view->context_menu_view, (SDL_Color){ 96, 96, 96, 160 });
    // Waehlt der Spieler ein Ziel, richtet die IsoMapView den Turm darauf.
    RAD_ContextMenuViewSetAiming(view->context_menu_view, (RAD_ContextMenuViewAiming_t){
        .user_argument = view->iso_map_view,
        .aim = RAD_ViewOnAim,
        .release = RAD_ViewOnReleaseAim
    });
    return true;
}

///
/// Setzt die ContextMenuView mittig ueber ihr Feld
/// (RAD_ContextMenuViewAnchorTile), samt Kamera -- sie wandert also mit, wenn die Kamera sich bewegt. false,
/// wenn sie nicht zu sehen ist: unsichtbar (RAD_ContextMenuViewIsVisible) und
/// nicht mehr schrumpfend,
/// oder ihr Feld wird nicht (mehr) gezeichnet; dann bleibt sie, wo sie war,
/// und bekommt weder Ereignisse noch wird sie gezeichnet. Sichtbar bleibt sie
/// dabei.
///
/// Vor jedem Ereignis und jedem Zeichnen zu rufen: die Kamera kann sich
/// dazwischen bewegt haben.
///
static bool RAD_ViewPlaceContextMenu(RAD_RootView_t *view)
{
    int32_t tile_x = 0, tile_y = 0, center_x = 0, center_y = 0;
    if(!RAD_ContextMenuViewAnchorTile(view->context_menu_view, &tile_x, &tile_y)
       || !RAD_IsoMapTileScreenCenter(view->map, tile_x, tile_y, &center_x, &center_y))
    {
        return false;
    }

    RAD_ContextMenuViewSetCenter(view->context_menu_view, center_x, center_y);
    return true;
}

///
/// Die Einheit auf dem Feld unter dem Mauszeiger (view/focus.h); NULL, wenn
/// nichts im Fokus steht oder dort keine Einheit steht.
///
static const RAD_ClientUnit_t* RAD_ViewHoveredUnit(const RAD_RootView_t *view)
{
    const RAD_ClientTile_t *tile = view->focus->tile;
    return (tile != NULL) ? tile->unit : NULL;
}

///
/// Bringt die UnitInfoView auf die Einheit auf dem Feld unter dem Mauszeiger
/// (RAD_ViewHoveredUnit). Jeden Frame vor dem Zeichnen zu rufen: zieht die
/// Einheit weg oder kommt eine an, folgt die UnitInfoView gleich. Neu gefuellt
/// wird sie nur, wenn es eine andere Einheit ist oder sich die gezeigte
/// geaendert hat.
///
static void RAD_ViewSyncUnitInfo(RAD_RootView_t *view)
{
    const RAD_ClientUnit_t *hovered = RAD_ViewHoveredUnit(view);
    if(hovered != view->shown_unit)
    {
        RAD_ViewShowUnit(view, hovered);
    }

    if(view->unit_info_stale && view->shown_unit != NULL)
    {
        RAD_ViewFillUnitInfo(view->unit_info_view, view->shown_unit);
        view->unit_info_stale = false;
    }
}

///
/// Wechselt die gezeigte Einheit: meldet die RootView an der alten ab und an
/// der neuen an; NULL fuer keine. Die Anzeige gilt danach als veraltet.
///
/// Findet die Einheit keinen Platz fuer einen weiteren Beobachter, wird sie
/// trotzdem gezeigt -- dann eben so, wie sie beim Wechsel war.
///
static void RAD_ViewShowUnit(RAD_RootView_t *view, const RAD_ClientUnit_t *unit)
{
    if(view->shown_unit != NULL)
    {
        RAD_ClientUnitUnsubscribe(view->shown_unit, view);
    }

    view->shown_unit = unit;
    view->unit_info_stale = true;

    if(unit != NULL)
    {
        RAD_ClientUnitSubscribe(unit, (RAD_ClientUnitObserver_t){
            .user_argument = view,
            .changed = RAD_ViewOnShownUnitChanged,
            .removed = RAD_ViewOnShownUnitRemoved
        });
    }
}

//
// Zielen aus der ContextMenuView (RAD_ContextMenuViewAiming_t). "user_argument"
// ist die IsoMapView.
//

static void RAD_ViewOnAim(void *user_argument, RAD_NetEntityId_t unit, int32_t x, int32_t y)
{
    RAD_IsoMapViewAim((RAD_IsoMapView_t*)user_argument, unit, x, y);
}

static void RAD_ViewOnReleaseAim(void *user_argument, RAD_NetEntityId_t unit)
{
    RAD_IsoMapViewReleaseAim((RAD_IsoMapView_t*)user_argument, unit);
}

static void RAD_ViewOnShownUnitChanged(void *user_argument, const RAD_ClientUnit_t *unit)
{
    (void)unit;
    RAD_RootView_t *view = (RAD_RootView_t*)user_argument;
    view->unit_info_stale = true;
}

///
/// Die gezeigte Einheit ist aus der Welt; abgemeldet ist die RootView damit
/// schon (model/unit.h).
///
static void RAD_ViewOnShownUnitRemoved(void *user_argument, const RAD_ClientUnit_t *unit)
{
    (void)unit;
    RAD_RootView_t *view = (RAD_RootView_t*)user_argument;
    view->shown_unit = NULL;
    view->unit_info_stale = true;
}

///
/// Fuellt "unit_info_view" mit "unit": Name, die Lebenspunkte der ganzen
/// Einheit (RAD_ClientUnitHitPoints), ihre Bewegungsreichweite und darunter
/// ihre Mitglieder samt Waffen. Was vorher dort stand, faellt weg.
///
/// **Gleich ausgeruestete Mitglieder stehen zusammen**: eine buendige Zeile je
/// Profil und Waffen (RAD_ViewSameLoadout), in der Reihenfolge, in der die
/// Kombination zuerst vorkommt, mit der Zahl der Mitglieder -- "3x Soldat".
/// Darunter eingerueckt je Waffe eine Zeile, eine mehrfach getragene einmal mit
/// ihrer Zahl -- "2x Granate". Was die UnitInfoView nicht mehr fasst, faellt weg.
///
static void RAD_ViewFillUnitInfo(RAD_UnitInfoView_t *unit_info_view, const RAD_ClientUnit_t *unit)
{
    RAD_UnitInfoViewSetName(unit_info_view, unit->name);

    int32_t current = 0, maximum = 0;
    RAD_ClientUnitHitPoints(unit, &current, &maximum);
    RAD_UnitInfoViewSetHitPoints(unit_info_view, current, maximum);
    RAD_UnitInfoViewSetMovementRange(unit_info_view, unit->movement);

    RAD_UnitInfoViewClearLines(unit_info_view);

    // Zustaende vor den Mitgliedern: sie gelten fuer die ganze Einheit.
    if(unit->prepared && !RAD_UnitInfoViewAddLine(unit_info_view, "Vorbereitet", false))
    {
        return;
    }

    char text[RAD_VIEW_UNIT_INFO_LINE_MAX];

    // Eine Kombination zaehlt nur beim ersten Mitglied, das sie traegt.
    for(uint32_t i = 0; i < unit->number_of_members; ++i)
    {
        const RAD_ClientMember_t *member = &unit->members[i];

        bool seen = false;
        for(uint32_t k = 0; k < i && !seen; ++k)
        {
            seen = RAD_ViewSameLoadout(&unit->members[k], member);
        }
        if(seen)
        {
            continue;
        }

        uint32_t count = 0;
        for(uint32_t k = i; k < unit->number_of_members; ++k)
        {
            count += RAD_ViewSameLoadout(&unit->members[k], member) ? 1 : 0;
        }

        snprintf(text, sizeof(text), "%ux %s", (unsigned)count, member->profile);
        if(!RAD_UnitInfoViewAddLine(unit_info_view, text, false))
        {
            return;
        }

        // Ebenso eine Waffe nur beim ersten Mal.
        for(uint32_t w = 0; w < member->number_of_weapons; ++w)
        {
            const char *name = member->weapons[w].name;

            bool weapon_seen = false;
            for(uint32_t k = 0; k < w && !weapon_seen; ++k)
            {
                weapon_seen = (strcmp(member->weapons[k].name, name) == 0);
            }
            if(weapon_seen)
            {
                continue;
            }

            uint32_t weapon_count = 0;
            for(uint32_t k = w; k < member->number_of_weapons; ++k)
            {
                weapon_count += (strcmp(member->weapons[k].name, name) == 0) ? 1 : 0;
            }

            if(weapon_count > 1)
            {
                snprintf(text, sizeof(text), "%ux %s", (unsigned)weapon_count, name);
            }
            else
            {
                snprintf(text, sizeof(text), "%s", name);
            }
            if(!RAD_UnitInfoViewAddLine(unit_info_view, text, true))
            {
                return;
            }
        }
    }
}

///
/// Ob "a" und "b" gleich ausgeruestet sind: dasselbe Profil und dieselben
/// Waffen in derselben Reihenfolge, verglichen nach Namen.
///
static bool RAD_ViewSameLoadout(const RAD_ClientMember_t *a, const RAD_ClientMember_t *b)
{
    if(strcmp(a->profile, b->profile) != 0 || a->number_of_weapons != b->number_of_weapons)
    {
        return false;
    }

    for(uint32_t w = 0; w < a->number_of_weapons; ++w)
    {
        if(strcmp(a->weapons[w].name, b->weapons[w].name) != 0)
        {
            return false;
        }
    }
    return true;
}

///
/// Zeichnet die ContextMenuView, wenn sie zu sehen ist (RAD_ViewPlaceContextMenu).
///
static void RAD_ViewUpdateContextMenu(RAD_RootView_t *view)
{
    if(RAD_ViewPlaceContextMenu(view))
    {
        RAD_UpdateContextMenuView(view->context_menu_view, view->renderer);
    }
}


///
/// Zaehlt einen gezeichneten Frame; einmal je RAD_UpdateView, an dessen Ende.
/// Sind seit Beginn der Zaehlung RAD_VIEW_MEASURE_INTERVAL_MS vergangen,
/// bekommt "debug_view" den Durchschnitt darueber als "avg fps", und die
/// Zaehlung beginnt neu.
///
static void RAD_ViewMeasureFps(RAD_ViewFpsMetric_t *fps, RAD_DebugView_t *debug_view)
{
    fps->frames++;

    const uint64_t now = SDL_GetTicks64();
    const uint64_t elapsed = now - fps->interval_start;
    if(elapsed < RAD_VIEW_MEASURE_INTERVAL_MS)
    {
        return;
    }

    RAD_DebugViewSetAvgFps(debug_view, (float)((double)fps->frames * 1000.0 / (double)elapsed));
    fps->interval_start = now;
    fps->frames = 0;
}

///
/// Beginnt eine Messung der Ausfuehrungszeit -- am Anfang von RAD_UpdateView.
/// Beendet wird sie mit RAD_ViewEndUpdateTimeMeasurement.
///
static void RAD_ViewStartUpdateTimeMeasurement(RAD_ViewUpdateTimeMetric_t *update_time)
{
    update_time->start = SDL_GetPerformanceCounter();
}

///
/// Beendet die Messung aus RAD_ViewStartUpdateTimeMeasurement -- am Ende von
/// RAD_UpdateView, nach dem Anzeigen -- und zaehlt ihre Dauer mit. Zu sehen
/// ist alles ab dem naechsten Frame.
///
/// Ist sie laenger als alle bisher, bekommt "debug_view" sie sofort als "max
/// update" -- seit dem Start, ohne Intervall; die ersten
/// RAD_VIEW_MAX_UPDATE_DELAY_MS zaehlen dabei nicht mit, bis dahin bleibt dort
/// "-". Sind seit Beginn des Intervalls
/// RAD_VIEW_MEASURE_INTERVAL_MS vergangen, bekommt sie die durchschnittliche
/// Dauer darueber als "avg update", und das Intervall beginnt neu.
///
static void RAD_ViewEndUpdateTimeMeasurement(RAD_ViewUpdateTimeMetric_t *update_time, RAD_DebugView_t *debug_view)
{
    const uint64_t duration = SDL_GetPerformanceCounter() - update_time->start;
    update_time->total += duration;
    update_time->count++;

    const uint64_t now = SDL_GetTicks64();
    if(now >= update_time->max_start && duration > update_time->max)
    {
        update_time->max = duration;
        RAD_DebugViewSetMaxUpdateMs(debug_view, (float)RAD_ViewPerformanceCounterToMs(duration));
    }

    if(now - update_time->interval_start < RAD_VIEW_MEASURE_INTERVAL_MS)
    {
        return;
    }

    RAD_DebugViewSetAvgUpdateMs(debug_view, (float)(RAD_ViewPerformanceCounterToMs(update_time->total) / (double)update_time->count));
    update_time->interval_start = now;
    update_time->total = 0;
    update_time->count = 0;
}

///
/// Rechnet Schritte von SDL_GetPerformanceCounter in Millisekunden um.
///
static double RAD_ViewPerformanceCounterToMs(uint64_t counter)
{
    return (double)counter * 1000.0 / (double)SDL_GetPerformanceFrequency();
}
