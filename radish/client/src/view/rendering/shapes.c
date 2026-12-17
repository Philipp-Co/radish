#include <radish/view/rendering/shapes.h>
#include <radish/view/rendering/iso_definitions.h>
#include <math.h>

///
/// @brief In wie viele Stuecke Kreis und Ring zerlegt werden.
///
#define RAD_RENDER_CIRCLE_SEGMENTS 32


void RAD_RenderFillIsoTile(SDL_Renderer *renderer, float center_x, float center_y, SDL_Color color)
{
    const float half_width = 0.5f * (float)RAD_ISO_TILE_WIDTH;
    const float half_height = 0.5f * (float)RAD_ISO_TILE_HEIGHT;

    // Links, oben, rechts, unten.
    const SDL_Vertex vertices[4] = {
        { .position = { .x = center_x - half_width, .y = center_y }, .color = color, .tex_coord = { .x = 0.0f, .y = 0.0f } },
        { .position = { .x = center_x, .y = center_y - half_height }, .color = color, .tex_coord = { .x = 0.0f, .y = 0.0f } },
        { .position = { .x = center_x + half_width, .y = center_y }, .color = color, .tex_coord = { .x = 0.0f, .y = 0.0f } },
        { .position = { .x = center_x, .y = center_y + half_height }, .color = color, .tex_coord = { .x = 0.0f, .y = 0.0f } }
    };
    const int indices[6] = { 0, 1, 2, 0, 2, 3 };

    SDL_RenderGeometry(renderer, NULL, vertices, 4, indices, 6);
}

void RAD_RenderMarkIsoTile(SDL_Renderer *renderer, const RAD_IsoMap_t *map, int32_t x, int32_t y, SDL_Color color)
{
    int32_t center_x = 0, center_y = 0;
    if(RAD_IsoMapTileScreenCenter(map, x, y, &center_x, &center_y))
    {
        RAD_RenderFillIsoTile(renderer, (float)center_x, (float)center_y, color);
    }
}

void RAD_RenderFillParallelogram(SDL_Renderer *renderer, SDL_FPoint corner, SDL_FPoint edge, SDL_FPoint side,
                                 SDL_Color color)
{
    const SDL_Vertex vertices[4] = {
        { .position = corner, .color = color, .tex_coord = { .x = 0.0f, .y = 0.0f } },
        { .position = { .x = corner.x + edge.x, .y = corner.y + edge.y }, .color = color, .tex_coord = { .x = 0.0f, .y = 0.0f } },
        { .position = { .x = corner.x + edge.x + side.x, .y = corner.y + edge.y + side.y }, .color = color,
          .tex_coord = { .x = 0.0f, .y = 0.0f } },
        { .position = { .x = corner.x + side.x, .y = corner.y + side.y }, .color = color, .tex_coord = { .x = 0.0f, .y = 0.0f } }
    };
    const int indices[6] = { 0, 1, 2, 0, 2, 3 };

    SDL_RenderGeometry(renderer, NULL, vertices, 4, indices, 6);
}

///
/// @brief Der Punkt auf dem Kreis um (center_x, center_y) mit "radius" am
///        Anfang von Stueck "segment" (#RAD_RENDER_CIRCLE_SEGMENTS).
///
static SDL_FPoint RAD_RenderCirclePoint(float center_x, float center_y, float radius, int segment)
{
    const float angle = 2.0f * (float)M_PI * (float)segment / (float)RAD_RENDER_CIRCLE_SEGMENTS;
    return (SDL_FPoint){ .x = center_x + radius * cosf(angle), .y = center_y + radius * sinf(angle) };
}

void RAD_RenderFillDisc(SDL_Renderer *renderer, float center_x, float center_y, float radius, SDL_Color color)
{
    // Platz 0 ist der Mittelpunkt, 1 bis SEGMENTS der Rand.
    SDL_Vertex vertices[RAD_RENDER_CIRCLE_SEGMENTS + 1];
    int indices[3 * RAD_RENDER_CIRCLE_SEGMENTS];

    vertices[0] = (SDL_Vertex){
        .position = { .x = center_x, .y = center_y },
        .color = color,
        .tex_coord = { .x = 0.0f, .y = 0.0f }
    };
    for(int i = 0; i < RAD_RENDER_CIRCLE_SEGMENTS; i++)
    {
        vertices[i + 1] = (SDL_Vertex){
            .position = RAD_RenderCirclePoint(center_x, center_y, radius, i),
            .color = color,
            .tex_coord = { .x = 0.0f, .y = 0.0f }
        };

        indices[3 * i] = 0;
        indices[3 * i + 1] = i + 1;
        indices[3 * i + 2] = (i + 1) % RAD_RENDER_CIRCLE_SEGMENTS + 1;
    }

    SDL_RenderGeometry(renderer, NULL, vertices, RAD_RENDER_CIRCLE_SEGMENTS + 1, indices, 3 * RAD_RENDER_CIRCLE_SEGMENTS);
}

void RAD_RenderFillRing(SDL_Renderer *renderer, float center_x, float center_y, float inner_radius, float outer_radius,
                        SDL_Color color)
{
    // Platz 2i ist der aeussere, 2i + 1 der innere Punkt des i-ten Strahls.
    SDL_Vertex vertices[2 * RAD_RENDER_CIRCLE_SEGMENTS];
    int indices[6 * RAD_RENDER_CIRCLE_SEGMENTS];

    for(int i = 0; i < RAD_RENDER_CIRCLE_SEGMENTS; i++)
    {
        vertices[2 * i] = (SDL_Vertex){
            .position = RAD_RenderCirclePoint(center_x, center_y, outer_radius, i),
            .color = color,
            .tex_coord = { .x = 0.0f, .y = 0.0f }
        };
        vertices[2 * i + 1] = (SDL_Vertex){
            .position = RAD_RenderCirclePoint(center_x, center_y, inner_radius, i),
            .color = color,
            .tex_coord = { .x = 0.0f, .y = 0.0f }
        };

        // Das Viereck zwischen diesem Strahl und dem naechsten.
        const int outer = 2 * i;
        const int inner = 2 * i + 1;
        const int next_outer = 2 * ((i + 1) % RAD_RENDER_CIRCLE_SEGMENTS);
        const int next_inner = next_outer + 1;
        indices[6 * i] = outer;
        indices[6 * i + 1] = next_outer;
        indices[6 * i + 2] = inner;
        indices[6 * i + 3] = inner;
        indices[6 * i + 4] = next_outer;
        indices[6 * i + 5] = next_inner;
    }

    SDL_RenderGeometry(renderer, NULL, vertices, 2 * RAD_RENDER_CIRCLE_SEGMENTS, indices, 6 * RAD_RENDER_CIRCLE_SEGMENTS);
}

void RAD_RenderFillLine(SDL_Renderer *renderer, SDL_FPoint from, SDL_FPoint to, float width, SDL_Color color)
{
    const float dx = to.x - from.x;
    const float dy = to.y - from.y;
    const float length = sqrtf(dx * dx + dy * dy);
    if(length <= 0.0f)
    {
        return;
    }

    // Senkrecht zum Strich, halb so lang wie er breit ist.
    const SDL_FPoint normal = { .x = -dy / length * 0.5f * width, .y = dx / length * 0.5f * width };
    const SDL_FPoint corner = { .x = from.x + normal.x, .y = from.y + normal.y };
    const SDL_FPoint edge = { .x = dx, .y = dy };
    const SDL_FPoint side = { .x = -2.0f * normal.x, .y = -2.0f * normal.y };
    RAD_RenderFillParallelogram(renderer, corner, edge, side, color);
}

void RAD_RenderFillTriangle(SDL_Renderer *renderer, const SDL_FPoint corners[3], SDL_Color color)
{
    SDL_Vertex vertices[3];
    for(int i = 0; i < 3; i++)
    {
        vertices[i] = (SDL_Vertex){ .position = corners[i], .color = color, .tex_coord = { .x = 0.0f, .y = 0.0f } };
    }

    SDL_RenderGeometry(renderer, NULL, vertices, 3, NULL, 0);
}

bool RAD_CircleContains(float center_x, float center_y, float radius, int32_t x, int32_t y)
{
    const float dx = (float)x - center_x;
    const float dy = (float)y - center_y;
    return dx * dx + dy * dy <= radius * radius;
}
