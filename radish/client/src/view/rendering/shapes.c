#include <radish/view/rendering/shapes.h>
#include <radish/view/rendering/iso_definitions.h>
#include <math.h>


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

void RAD_RenderFillBand(SDL_Renderer *renderer, float x1, float y1, float x2, float y2, float width, SDL_Color color)
{
    const float length = sqrtf((x2 - x1) * (x2 - x1) + (y2 - y1) * (y2 - y1));
    if(length <= 0.0f)
    {
        return;
    }

    // Quer zur Strecke, so lang, wie das Band breit ist. Die y-Achse zeigt nach
    // unten: (-dy, dx) liegt auf dem Bildschirm rechts der Strecke.
    const float nx = -(y2 - y1) / length * width;
    const float ny = (x2 - x1) / length * width;
    const SDL_Vertex vertices[4] = {
        { .position = { .x = x1, .y = y1 }, .color = color, .tex_coord = { .x = 0.0f, .y = 0.0f } },
        { .position = { .x = x2, .y = y2 }, .color = color, .tex_coord = { .x = 0.0f, .y = 0.0f } },
        { .position = { .x = x2 + nx, .y = y2 + ny }, .color = color, .tex_coord = { .x = 0.0f, .y = 0.0f } },
        { .position = { .x = x1 + nx, .y = y1 + ny }, .color = color, .tex_coord = { .x = 0.0f, .y = 0.0f } }
    };
    const int indices[6] = { 0, 1, 2, 0, 2, 3 };

    SDL_RenderGeometry(renderer, NULL, vertices, 4, indices, 6);
}
