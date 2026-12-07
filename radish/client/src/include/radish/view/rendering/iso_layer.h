#ifndef __RAD_VIEW_RENDERING_ISO_LAYER_H__
#define __RAD_VIEW_RENDERING_ISO_LAYER_H__

///
/// Die Ebene eines Eintrags der Zeichenliste (RAD_IsoRenderable_t.layer,
/// view/rendering/iso_map.h), von unten nach oben. Sortiert wird nach
/// (y - x) + layer * RAD_ISO_LAYER_STEP (view/rendering/iso_map.c): eine Ebene
/// hoeher zaehlt wie ein Stueck weiter vorn.
///
/// Ohne SDL: auch der Leser der tile.json (iso_tile_sprite.h) gibt einer
/// Dekoration hiermit ihre Ebene. Jede Ebene passt in ein uint8_t, den Typ
/// von RAD_IsoRenderable_t.layer.
///
#define RAD_ISO_LAYER_TILE        0
#define RAD_ISO_LAYER_EDGE        1
#define RAD_ISO_LAYER_DECOR       6
#define RAD_ISO_LAYER_ENTITY      12
#define RAD_ISO_LAYER_DECOR_FRONT 13
#define RAD_ISO_LAYER_EFFECT      18

///
/// Wie weit eine Ebene einen Eintrag nach vorn rueckt, in Reihen (y - x).
/// Ein Achtel. Feld, Dekoration, Figur und Effekt liegen je sechs Ebenen, also
/// drei Viertel Reihen auseinander: von Feld zu Figur sind das mehr als eine
/// Reihe, so liegt der Boden, ueber den eine Figur faehrt, immer unter ihr. Die
/// Kante liegt ein Achtel ueber ihrem Feld -- wie das Feld unter einer Figur,
/// die von der Reihe dahinter herueberfaehrt. Die vordere Dekoration liegt ein
/// Achtel ueber der Figur auf ihrem Feld und ein Achtel unter der Dekoration
/// der Reihe davor (6 + 8 = 14). Und bei ganzzahliger Lage hat jede der sechs
/// Ebenen einen eigenen Nachkommaanteil (.0, .125, .75, .5, .625, .25)
/// -- Eintraege verschiedener Ebenen sind nie gleich.
///
#define RAD_ISO_LAYER_STEP 0.125f

#endif
