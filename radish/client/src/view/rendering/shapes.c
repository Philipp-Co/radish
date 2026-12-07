#include <radish/view/rendering/shapes.h>
#include <radish/view/rendering/iso_definitions.h>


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
