#include <radish/view/theme.h>
#include <stdint.h>


void RAD_ThemeSetDrawColor(SDL_Renderer *renderer, SDL_Color color)
{
    SDL_SetRenderDrawColor(renderer, color.r, color.g, color.b, color.a);
}

void RAD_ThemeDrawFrame(SDL_Renderer *renderer, const SDL_Rect *area, SDL_Color color)
{
    // Je Pixel Dicke ein Rechteck, eins weiter innen als das davor.
    RAD_ThemeSetDrawColor(renderer, color);
    for(int32_t i = 0; i < RAD_THEME_BORDER; ++i)
    {
        const SDL_Rect frame = { .x = area->x + i, .y = area->y + i, .w = area->w - 2 * i, .h = area->h - 2 * i };
        SDL_RenderDrawRect(renderer, &frame);
    }
}
