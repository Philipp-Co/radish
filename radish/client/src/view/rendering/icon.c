#include <radish/view/rendering/icon.h>
#include <radish/view/rendering/shapes.h>
#include <radish/view/theme.h>

///
/// @brief Wie breit der Rahmen einer Scheibe ist, in Pixeln.
///
#define RAD_ICON_DISC_BORDER 2.0f

///
/// @brief Wo und wie gross ein Symbol gezeichnet wird.
///
/// Die Piktogramme sind in Bruchteilen von "radius" um den Mittelpunkt
/// beschrieben: (0, 0) ist die Mitte, (1, 1) rechts unten auf dem Rand.
///
typedef struct
{
    /// Der Renderer, auf den gezeichnet wird.
    SDL_Renderer *renderer;

    /// Der Mittelpunkt, waagerecht, in Fensterpixeln.
    float center_x;

    /// Der Mittelpunkt, senkrecht, in Fensterpixeln.
    float center_y;

    /// Der Radius, in Pixeln: das Mass fuer alle Bruchteile.
    float radius;

    /// Die Farbe des ganzen Symbols.
    SDL_Color color;
} RAD_IconFrame_t;

///
/// @brief Die Farben einer Scheibe in einem Stil.
///
typedef struct
{
    /// Die Scheibe.
    SDL_Color background;

    /// Das Symbol darin.
    SDL_Color icon;

    /// Der Rahmen innen am Rand.
    SDL_Color border;
} RAD_IconDiscColors_t;


static SDL_FPoint RAD_IconPoint(const RAD_IconFrame_t *frame, float x, float y)
{
    return (SDL_FPoint){ .x = frame->center_x + x * frame->radius, .y = frame->center_y + y * frame->radius };
}

///
/// @brief Ein Strich von (x1, y1) nach (x2, y2), "width" breit -- alles in
///        Bruchteilen des Radius (#RAD_IconFrame_t).
///
static void RAD_IconLine(const RAD_IconFrame_t *frame, float x1, float y1, float x2, float y2, float width)
{
    RAD_RenderFillLine(frame->renderer, RAD_IconPoint(frame, x1, y1), RAD_IconPoint(frame, x2, y2),
                       width * frame->radius, frame->color);
}

///
/// @brief Ein Ring um (x, y) zwischen "inner" und "outer" -- alles in
///        Bruchteilen des Radius (#RAD_IconFrame_t).
///
static void RAD_IconRing(const RAD_IconFrame_t *frame, float x, float y, float inner, float outer)
{
    const SDL_FPoint center = RAD_IconPoint(frame, x, y);
    RAD_RenderFillRing(frame->renderer, center.x, center.y, inner * frame->radius, outer * frame->radius,
                       frame->color);
}

static void RAD_IconDrawClose(const RAD_IconFrame_t *frame)
{
    RAD_IconLine(frame, -0.375f, -0.375f, 0.375f, 0.375f, 0.17f);
    RAD_IconLine(frame, 0.375f, -0.375f, -0.375f, 0.375f, 0.17f);
}

static void RAD_IconDrawDeploy(const RAD_IconFrame_t *frame)
{
    const SDL_FPoint head[3] = {
        RAD_IconPoint(frame, -0.3f, 0.0f),
        RAD_IconPoint(frame, 0.3f, 0.0f),
        RAD_IconPoint(frame, 0.0f, 0.3f)
    };
    RAD_IconLine(frame, 0.0f, -0.5f, 0.0f, 0.02f, 0.17f);
    RAD_RenderFillTriangle(frame->renderer, head, frame->color);
    RAD_IconLine(frame, -0.46f, 0.46f, 0.46f, 0.46f, 0.125f);
}

static void RAD_IconDrawMove(const RAD_IconFrame_t *frame)
{
    RAD_IconLine(frame, -0.46f, -0.33f, -0.08f, 0.0f, 0.15f);
    RAD_IconLine(frame, -0.08f, 0.0f, -0.46f, 0.33f, 0.15f);
    RAD_IconLine(frame, 0.04f, -0.33f, 0.42f, 0.0f, 0.15f);
    RAD_IconLine(frame, 0.42f, 0.0f, 0.04f, 0.33f, 0.15f);
}

static void RAD_IconDrawAttack(const RAD_IconFrame_t *frame)
{
    RAD_IconRing(frame, 0.0f, 0.0f, 0.3f, 0.4f);
    RAD_IconLine(frame, 0.0f, -0.58f, 0.0f, -0.2f, 0.1f);
    RAD_IconLine(frame, 0.0f, 0.2f, 0.0f, 0.58f, 0.1f);
    RAD_IconLine(frame, -0.58f, 0.0f, -0.2f, 0.0f, 0.1f);
    RAD_IconLine(frame, 0.2f, 0.0f, 0.58f, 0.0f, 0.1f);
    RAD_RenderFillDisc(frame->renderer, frame->center_x, frame->center_y, 0.07f * frame->radius, frame->color);
}

static void RAD_IconDrawPrepared(const RAD_IconFrame_t *frame)
{
    RAD_IconRing(frame, 0.0f, -0.42f, 0.07f, 0.17f);
    RAD_IconLine(frame, 0.0f, -0.25f, 0.0f, 0.5f, 0.13f);
    RAD_IconLine(frame, -0.25f, -0.08f, 0.25f, -0.08f, 0.13f);
    RAD_IconLine(frame, 0.0f, 0.5f, -0.42f, 0.24f, 0.13f);
    RAD_IconLine(frame, 0.0f, 0.5f, 0.42f, 0.24f, 0.13f);
}

static void RAD_IconDrawEndTurn(const RAD_IconFrame_t *frame)
{
    const SDL_FPoint arrow[3] = {
        RAD_IconPoint(frame, -0.42f, -0.4f),
        RAD_IconPoint(frame, -0.42f, 0.4f),
        RAD_IconPoint(frame, 0.2f, 0.0f)
    };
    RAD_RenderFillTriangle(frame->renderer, arrow, frame->color);
    RAD_IconLine(frame, 0.33f, -0.4f, 0.33f, 0.4f, 0.15f);
}

///
/// @brief Je Symbol die Funktion, die es zeichnet, in der Reihenfolge von
///        #RAD_Icon_t.
///
typedef void (*RAD_IconDraw_t)(const RAD_IconFrame_t *frame);
static const RAD_IconDraw_t RAD_ICON_DRAW[] = {
    [RAD_ICON_CLOSE] = RAD_IconDrawClose,
    [RAD_ICON_DEPLOY] = RAD_IconDrawDeploy,
    [RAD_ICON_MOVE] = RAD_IconDrawMove,
    [RAD_ICON_ATTACK] = RAD_IconDrawAttack,
    [RAD_ICON_PREPARED] = RAD_IconDrawPrepared,
    [RAD_ICON_END_TURN] = RAD_IconDrawEndTurn
};

void RAD_RenderIcon(SDL_Renderer *renderer, RAD_Icon_t icon, float center_x, float center_y, float radius,
                    SDL_Color color)
{
    const RAD_IconFrame_t frame = {
        .renderer = renderer,
        .center_x = center_x,
        .center_y = center_y,
        .radius = radius,
        .color = color
    };
    RAD_ICON_DRAW[icon](&frame);
}

void RAD_RenderIconDisc(SDL_Renderer *renderer, RAD_Icon_t icon, float center_x, float center_y, float radius,
                        RAD_IconDiscStyle_t style)
{
    // In der Reihenfolge von RAD_IconDiscStyle_t.
    const RAD_IconDiscColors_t colors[] = {
        [RAD_ICON_DISC_NORMAL] = { RAD_THEME_BUTTON_BG, RAD_THEME_HEADING, RAD_THEME_BUTTON_HOVER },
        [RAD_ICON_DISC_HOVERED] = { RAD_THEME_BUTTON_HOVER, RAD_THEME_HEADING, RAD_THEME_BUTTON_HOVER },
        [RAD_ICON_DISC_HIGHLIGHTED] = { RAD_THEME_TILE_HOVER, RAD_THEME_BG, RAD_THEME_BUTTON_HOVER },
        [RAD_ICON_DISC_DIMMED] = { RAD_THEME_BUTTON_BG, RAD_THEME_HEADING_DIMMED, RAD_THEME_BUTTON_HOVER_DIMMED }
    };
    const RAD_IconDiscColors_t *color = &colors[style];

    RAD_RenderFillDisc(renderer, center_x, center_y, radius, color->background);
    const float inner = (radius > RAD_ICON_DISC_BORDER) ? radius - RAD_ICON_DISC_BORDER : 0.0f;
    RAD_RenderFillRing(renderer, center_x, center_y, inner, radius, color->border);
    RAD_RenderIcon(renderer, icon, center_x, center_y, radius, color->icon);
}
