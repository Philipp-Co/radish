#include <radish/view/rendering/iso_decor.h>
#include <stddef.h>


void RAD_IsoDecorPlace(RAD_IsoDecor_t *decor, const RAD_IsoObject_t *tile)
{
    if(decor->image == NULL)
    {
        return;
    }

    decor->tile = tile;
}

void RAD_RenderIsoDecor(SDL_Renderer *renderer, const RAD_IsoDecor_t *decor, const RAD_Camera_t *camera)
{
    if((decor->image == NULL) || (decor->tile == NULL))
    {
        return;
    }

    const int32_t screen_x = decor->tile->screen_x + (int32_t)decor->offset_x - camera->x;
    const int32_t screen_y = decor->tile->screen_y + (int32_t)decor->offset_y - camera->y;
    RAD_RenderIsoImage(renderer, decor->image, decor->tile->focus, decor->tile->victory, decor->tile->light,
                       screen_x, screen_y);
}
