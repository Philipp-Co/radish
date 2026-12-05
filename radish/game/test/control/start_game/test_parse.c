#include <unity.h>
#include <stdlib.h>
#include <string.h>

#include <radish/game/control/start_game.h>

///
/// Die Spielstart-Datei (control/start_game.h): wer spielt, und mit welcher Armee
/// -- jede Einheit mit allen Werten.
///
/// Geladen wird meist aus einem String. Der letzte Test liest ueber
/// RAD_LoadGameStart das gueltige Beispiel der Schema-Tests
/// (game/test/schema/spielstart/valid/) -- so passen Schema und Leser zusammen.
///

/// Bausteine nach dem Schema, jeder mit allen Pflichtschluesseln.
#define WAFFE(name, klasse) \
    "{\"name\":\"" name "\",\"klasse\":\"" klasse "\",\"schuesse\":1,\"staerke\":3," \
    "\"min_reichweite\":0,\"max_reichweite\":24,\"durchschlag\":2,\"vorbereitung\":false,\"indirekt\":false}"

#define MITGLIED(profil, waffen) \
    "{\"profil\":\"" profil "\",\"leben\":1,\"ruestung\":3,\"widerstand\":3,\"staerke\":3,\"genauigkeit\":4," \
    "\"waffen\":[" waffen "],\"ausruestung\":[]}"

#define EINHEIT(typ, mitglieder) EINHEIT_BILD(typ, "", mitglieder)

#define EINHEIT_BILD(typ, bild, mitglieder) \
    "{\"typ\":\"" typ "\",\"bild\":\"" bild "\",\"bewegung\":6,\"sichtweite\":4,\"transportkapazitaet\":0,\"kann_ziele_einnehmen\":true," \
    "\"entitaeten\":[" mitglieder "]}"

#define EINHEIT_1 EINHEIT("Trupp", MITGLIED("Soldat", ""))
#define EINHEIT_2 EINHEIT("Trupp", MITGLIED("A", WAFFE("G", "heavy")) "," MITGLIED("B", ""))

#define SPIELER(name, kennung, einheiten) \
    "{\"name\":\"" name "\",\"kennung\":\"" kennung "\"," \
    "\"armee\":{\"name\":\"Armee " name "\",\"spezies\":\"Menschen\",\"einheiten\":[" einheiten "]}}"

/// Ein Eintrag in "gelaende", und alle zwoelf Typen je einmal. TERRAIN ist nicht
/// sichtblockierend, TERRAIN_SICHT sagt es selbst.
#define TERRAIN_SICHT(typ, mv, cv, unbegehbar, sichtblockierend) \
    "{\"typ\":\"" typ "\",\"bewegung\":" mv ",\"deckung\":" cv ",\"unbegehbar\":" unbegehbar \
    ",\"sichtblockierend\":" sichtblockierend "}"
#define TERRAIN(typ, mv, cv, unbegehbar) TERRAIN_SICHT(typ, mv, cv, unbegehbar, "false")

#define TERRAIN_OHNE_ROAD \
    TERRAIN("void", "0", "0", "true") "," TERRAIN("ground", "0", "1", "false") "," \
    TERRAIN("water_shallow", "-1", "0", "false") "," TERRAIN("mud", "-1", "0", "false") "," \
    TERRAIN("meadow", "0", "0", "false") "," TERRAIN_SICHT("forest", "-1", "2", "false", "true") "," \
    TERRAIN("water_deep", "0", "0", "true") "," TERRAIN("city", "0", "2", "false") "," \
    TERRAIN("fortification", "-1", "3", "false") "," TERRAIN("dragons_teeth", "0", "0", "true") "," \
    TERRAIN_SICHT("high_grass", "0", "1", "false", "true")

#define GELAENDE "[" TERRAIN_OHNE_ROAD "," TERRAIN("road", "1", "0", "false") "]"

#define ZWEI_SPIELER(erster) \
    "{\"spieldaten\":[" erster "," SPIELER("b", "bbbbbbbb", EINHEIT_1) "],\"gelaende\":" GELAENDE "}"

/// Zwei Spieler wie immer, und "gelaende" so, wie der Test es will.
#define MIT_GELAENDE(gelaende) \
    "{\"spieldaten\":[" SPIELER("a", "aaaaaaaa", EINHEIT_1) "," SPIELER("b", "bbbbbbbb", EINHEIT_1) "]," \
    "\"gelaende\":" gelaende "}"

/// Eine Welt, drei Felder breit und zwei hoch -- dieselbe wie in
/// test/schema/spielstart/valid/mit_welt.json.
#define WELT "{\"version\":1,\"rows\":[\":^~\",\"+:_\"],\"heights\":[\"020\",\"100\"]," \
    "\"victory_tiles\":[{\"x\":0,\"y\":1}]}"

/// Zwei Spieler wie immer, dazu "welt" so, wie der Test es will. VORNE_WELT ist
/// alles bis zum Wert von "welt", fuer Tests, die ihn selbst zusammensetzen.
#define VORNE_WELT \
    "{\"spieldaten\":[" SPIELER("a", "aaaaaaaa", EINHEIT_1) "," SPIELER("b", "bbbbbbbb", EINHEIT_1) "]," \
    "\"gelaende\":" GELAENDE ",\"welt\":"
#define MIT_WELT(welt) VORNE_WELT welt "}"

/// Ein Spielstart ist zu gross fuer den Stapel (start_game.h) -- einer fuer alle
/// Tests, frisch vor jedem.
static RAD_GameStart_t *start;

static RAD_GameStartResult_t lade(const char *json)
{
    RAD_DestroyGameStart(&start);
    start = RAD_CreateGameStart();
    TEST_ASSERT_NOT_NULL(start);
    return RAD_ParseGameStart(json, strlen(json), start);
}

void test_spielstart_liest_beide_spieler(void)
{
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_OK, lade(
        "{\"spieldaten\":["
        SPIELER("test-user", "aB3xK9pQ", EINHEIT_1 "," EINHEIT_2) ","
        SPIELER("test-user-2", "Zz1Yy2Xx", EINHEIT_1)
        "],\"gelaende\":" GELAENDE "}"));

    TEST_ASSERT_EQUAL_STRING("test-user", start->players[0].name);
    TEST_ASSERT_EQUAL_STRING("aB3xK9pQ", start->players[0].identifier);
    TEST_ASSERT_EQUAL_STRING("Armee test-user", start->players[0].army_name);
    TEST_ASSERT_EQUAL_INT(2, start->players[0].number_of_units);

    TEST_ASSERT_EQUAL_STRING("test-user-2", start->players[1].name);
    TEST_ASSERT_EQUAL_INT(1, start->players[1].number_of_units);

    RAD_DestroyGameStart(&start);
}

///
/// Jeder Wert landet in seinem Feld -- und die Felder, die das Spiel vergibt,
/// stehen auf "nicht vergeben".
///
void test_spielstart_liest_die_werte_der_einheiten(void)
{
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_OK, lade(ZWEI_SPIELER(
        SPIELER("a", "aaaaaaaa",
            "{\"typ\":\"Transporter\",\"bild\":\"heavy_tank\",\"bewegung\":12,\"sichtweite\":9,\"transportkapazitaet\":2,\"kann_ziele_einnehmen\":false,"
            "\"entitaeten\":["
              "{\"profil\":\"Anfuehrer\",\"leben\":2,\"ruestung\":3,\"widerstand\":6,\"staerke\":4,\"genauigkeit\":5,"
              "\"waffen\":["
                "{\"name\":\"Kanone\",\"klasse\":\"super_heavy\",\"schuesse\":7,\"staerke\":9,"
                "\"min_reichweite\":6,\"max_reichweite\":48,\"durchschlag\":3,\"vorbereitung\":true,\"indirekt\":true}"
              "],\"ausruestung\":[{\"name\":\"Medipack\"}]}"
            "]}"))));

    const RAD_Unit_t *unit = &start->players[0].units[0];
    TEST_ASSERT_EQUAL_STRING("Transporter", unit->name);
    TEST_ASSERT_EQUAL_STRING("heavy_tank", unit->sprite);
    TEST_ASSERT_EQUAL_INT(12, unit->movement);
    TEST_ASSERT_EQUAL_UINT8(9, unit->sight_range);
    TEST_ASSERT_EQUAL_INT(2, unit->transport_capacity);
    TEST_ASSERT_FALSE(unit->can_capture);
    TEST_ASSERT_EQUAL_INT(1, unit->number_of_members);

    TEST_ASSERT_EQUAL_INT(RAD_UNIT_NONE, unit->id);
    TEST_ASSERT_EQUAL_UINT64(RAD_USER_NONE, unit->owner);
    TEST_ASSERT_EQUAL_INT(-1, unit->x);
    TEST_ASSERT_EQUAL_INT(-1, unit->y);

    const RAD_UnitMember_t *member = &unit->members[0];
    TEST_ASSERT_EQUAL_STRING("Anfuehrer", member->profile);
    TEST_ASSERT_EQUAL_INT(2, member->health);
    TEST_ASSERT_EQUAL_INT(3, member->armor);
    TEST_ASSERT_EQUAL_INT(6, member->toughness);
    TEST_ASSERT_EQUAL_INT(4, member->strength);
    TEST_ASSERT_EQUAL_INT(5, member->accuracy);
    TEST_ASSERT_EQUAL_INT(1, member->number_of_weapons);

    const RAD_Weapon_t *weapon = &member->weapons[0];
    TEST_ASSERT_EQUAL_STRING("Kanone", weapon->name);
    TEST_ASSERT_EQUAL_INT(RAD_WEAPON_CLASS_SUPER_HEAVY, weapon->weapon_class);
    TEST_ASSERT_EQUAL_INT(7, weapon->shots);
    TEST_ASSERT_EQUAL_INT(9, weapon->strength);
    TEST_ASSERT_EQUAL_INT(6, weapon->min_range);
    TEST_ASSERT_EQUAL_INT(48, weapon->max_range);
    TEST_ASSERT_EQUAL_INT(3, weapon->penetration);
    TEST_ASSERT_TRUE(weapon->requires_preparation);
    TEST_ASSERT_TRUE(weapon->indirect_fire);

    RAD_DestroyGameStart(&start);
}

///
/// Unbekannte Schluessel werden uebergangen (control/start_game.h), auf jeder Ebene.
///
void test_spielstart_uebergeht_unbekannte_schluessel(void)
{
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_OK, lade(
        "{\"neu\":1,\"spieldaten\":["
        "{\"rang\":3,\"name\":\"a\",\"kennung\":\"aaaaaaaa\","
        " \"armee\":{\"farbe\":\"rot\",\"name\":\"x\",\"einheiten\":["
        "{\"rolle\":\"x\",\"typ\":\"Trupp\",\"bild\":\"\",\"bewegung\":6,\"sichtweite\":4,\"transportkapazitaet\":0,\"kann_ziele_einnehmen\":true,"
        "\"entitaeten\":[{\"rang\":1,\"profil\":\"S\",\"leben\":1,\"ruestung\":1,\"widerstand\":3,\"staerke\":1,\"genauigkeit\":1,"
        "\"waffen\":[],\"ausruestung\":[{\"name\":\"M\",\"wirkung\":2}]}]}"
        "]}},"
        SPIELER("b", "bbbbbbbb", EINHEIT_1)
        "],\"gelaende\":[" TERRAIN_OHNE_ROAD ","
        "{\"farbe\":\"grau\",\"typ\":\"road\",\"bewegung\":1,\"deckung\":0,\"unbegehbar\":false,"
        "\"sichtblockierend\":false}]}"));

    TEST_ASSERT_EQUAL_STRING("a", start->players[0].name);
    TEST_ASSERT_EQUAL_STRING("S", start->players[0].units[0].members[0].profile);

    RAD_DestroyGameStart(&start);
}

///
/// Das Gelaende landet je Typ in der Tabelle (RAD_GameStart_t.terrain), MV mit
/// Vorzeichen.
///
void test_spielstart_liest_das_gelaende(void)
{
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_OK, lade(ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT_1))));

    const RAD_Terrain_t *wald = &start->terrain[RAD_TILE_TYPE_FOREST];
    TEST_ASSERT_EQUAL_INT(-1, wald->movement_modifier);
    TEST_ASSERT_EQUAL_INT(2, wald->cover);
    TEST_ASSERT_FALSE(wald->impassable);
    TEST_ASSERT_TRUE(wald->blocks_sight);

    const RAD_Terrain_t *strasse = &start->terrain[RAD_TILE_TYPE_ROAD];
    TEST_ASSERT_EQUAL_INT(1, strasse->movement_modifier);
    TEST_ASSERT_EQUAL_INT(0, strasse->cover);
    TEST_ASSERT_FALSE(strasse->blocks_sight);

    TEST_ASSERT_TRUE(start->terrain[RAD_TILE_TYPE_WATER_DEEP].impassable);
    TEST_ASSERT_TRUE(start->terrain[RAD_TILE_TYPE_VOID].impassable);
    TEST_ASSERT_EQUAL_INT(3, start->terrain[RAD_TILE_TYPE_FORTIFICATION].cover);
    TEST_ASSERT_TRUE(start->terrain[RAD_TILE_TYPE_DRAGONS_TEETH].impassable);
    TEST_ASSERT_FALSE(start->terrain[RAD_TILE_TYPE_DRAGONS_TEETH].blocks_sight);
    TEST_ASSERT_FALSE(start->terrain[RAD_TILE_TYPE_HIGH_GRASS].impassable);
    TEST_ASSERT_TRUE(start->terrain[RAD_TILE_TYPE_HIGH_GRASS].blocks_sight);

    RAD_DestroyGameStart(&start);
}

///
/// Jeder Typ genau einmal, jeder Eintrag mit allen fuenf Schluesseln -- sonst ist
/// es kein Spielstart.
///
void test_spielstart_lehnt_fehlerhaftes_gelaende_ab(void)
{
    static const char *const fehlerhaft[] = {
        // ohne "gelaende"
        "{\"spieldaten\":[" SPIELER("a", "aaaaaaaa", EINHEIT_1) "," SPIELER("b", "bbbbbbbb", EINHEIT_1) "]}",
        // kein Array
        MIT_GELAENDE("{}"),
        // ein Typ fehlt
        MIT_GELAENDE("[" TERRAIN_OHNE_ROAD "]"),
        // ein Typ doppelt
        MIT_GELAENDE("[" TERRAIN_OHNE_ROAD "," TERRAIN("road", "1", "0", "false") "," TERRAIN("road", "1", "0", "false") "]"),
        // unbekannter Typ
        MIT_GELAENDE("[" TERRAIN_OHNE_ROAD "," TERRAIN("lava", "1", "0", "false") "]"),
        // ohne "deckung"
        MIT_GELAENDE("[" TERRAIN_OHNE_ROAD ",{\"typ\":\"road\",\"bewegung\":1,\"unbegehbar\":false,\"sichtblockierend\":false}]"),
        // ohne "sichtblockierend"
        MIT_GELAENDE("[" TERRAIN_OHNE_ROAD ",{\"typ\":\"road\",\"bewegung\":1,\"deckung\":0,\"unbegehbar\":false}]"),
        // sichtblockierend kein Wahrheitswert
        MIT_GELAENDE("[" TERRAIN_OHNE_ROAD "," TERRAIN_SICHT("road", "1", "0", "false", "1") "]"),
        // Deckung negativ, Bewegung keine ganze Zahl, unbegehbar kein Wahrheitswert
        MIT_GELAENDE("[" TERRAIN_OHNE_ROAD "," TERRAIN("road", "1", "-1", "false") "]"),
        MIT_GELAENDE("[" TERRAIN_OHNE_ROAD "," TERRAIN("road", "1.5", "0", "false") "]"),
        MIT_GELAENDE("[" TERRAIN_OHNE_ROAD "," TERRAIN("road", "1", "0", "0") "]"),
        // Bewegung ausserhalb von int16_t
        MIT_GELAENDE("[" TERRAIN_OHNE_ROAD "," TERRAIN("road", "-32769", "0", "false") "]"),
    };

    for(size_t i=0;i < sizeof(fehlerhaft) / sizeof(fehlerhaft[0]); ++i)
    {
        TEST_ASSERT_EQUAL_INT_MESSAGE(RAD_GAME_START_ERROR_SCHEMA, lade(fehlerhaft[i]), fehlerhaft[i]);
    }

    // Die Grenzen selbst gehen.
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_OK,
        lade(MIT_GELAENDE("[" TERRAIN_OHNE_ROAD "," TERRAIN("road", "-32768", "32767", "true") "]")));
    TEST_ASSERT_EQUAL_INT(-32768, start->terrain[RAD_TILE_TYPE_ROAD].movement_modifier);

    RAD_DestroyGameStart(&start);
}

///
/// Die Sichtweite ist ein Byte: 0 und 255 sind die Grenzen, beide gelten. Was
/// darueber liegt, lehnt test_spielstart_lehnt_fehlerhafte_dateien_ab ab.
///
void test_spielstart_sichtweite_bis_255(void)
{
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_OK, lade(ZWEI_SPIELER(SPIELER("a", "aaaaaaaa",
        "{\"typ\":\"T\",\"bild\":\"\",\"bewegung\":6,\"sichtweite\":0,\"transportkapazitaet\":0,\"kann_ziele_einnehmen\":true,"
        "\"entitaeten\":[" MITGLIED("S", "") "]},"
        "{\"typ\":\"T\",\"bild\":\"\",\"bewegung\":6,\"sichtweite\":255,\"transportkapazitaet\":0,\"kann_ziele_einnehmen\":true,"
        "\"entitaeten\":[" MITGLIED("S", "") "]}"))));

    TEST_ASSERT_EQUAL_UINT8(0, start->players[0].units[0].sight_range);
    TEST_ASSERT_EQUAL_UINT8(255, start->players[0].units[1].sight_range);

    RAD_DestroyGameStart(&start);
}

void test_spielstart_lehnt_fehlerhafte_dateien_ab(void)
{
    static const char *const fehlerhaft[] = {
        // kein JSON
        "{\"spieldaten\":",
        // ohne Spieler
        "{}",
        // ein Spieler zu wenig, einer zu viel
        "{\"spieldaten\":[" SPIELER("a", "aaaaaaaa", EINHEIT_1) "]}",
        "{\"spieldaten\":[" SPIELER("a", "aaaaaaaa", EINHEIT_1) "," SPIELER("b", "bbbbbbbb", EINHEIT_1) ","
            SPIELER("c", "cccccccc", EINHEIT_1) "]}",
        // leerer Name
        ZWEI_SPIELER(SPIELER("", "aaaaaaaa", EINHEIT_1)),
        // Kennung zu kurz, Kennung mit Zeichen ausserhalb [A-Za-z0-9]
        ZWEI_SPIELER(SPIELER("a", "aaaa", EINHEIT_1)),
        ZWEI_SPIELER(SPIELER("a", "aaaa-aaa", EINHEIT_1)),
        // Armee ohne Einheiten
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", "")),
        // Einheit ohne Entitaeten
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT("Trupp", ""))),
        // ohne Armee
        "{\"spieldaten\":[{\"name\":\"a\",\"kennung\":\"aaaaaaaa\"}," SPIELER("b", "bbbbbbbb", EINHEIT_1) "]}",
        // Name keine Zeichenkette
        "{\"spieldaten\":[{\"name\":1,\"kennung\":\"aaaaaaaa\",\"armee\":{}}," SPIELER("b", "bbbbbbbb", EINHEIT_1) "]}",
        // Einheit ohne Pflichtschluessel "bewegung"
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa",
            "{\"typ\":\"Trupp\",\"bild\":\"\",\"sichtweite\":4,\"transportkapazitaet\":0,\"kann_ziele_einnehmen\":true,"
            "\"entitaeten\":[" MITGLIED("S", "") "]}")),
        // Einheit ohne Pflichtschluessel "sichtweite"
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa",
            "{\"typ\":\"Trupp\",\"bild\":\"\",\"bewegung\":6,\"transportkapazitaet\":0,\"kann_ziele_einnehmen\":true,"
            "\"entitaeten\":[" MITGLIED("S", "") "]}")),
        // Sichtweite ueber einem Byte (RAD_Unit_t.sight_range), und negativ
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa",
            "{\"typ\":\"T\",\"bild\":\"\",\"bewegung\":6,\"sichtweite\":256,\"transportkapazitaet\":0,\"kann_ziele_einnehmen\":true,"
            "\"entitaeten\":[" MITGLIED("S", "") "]}")),
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa",
            "{\"typ\":\"T\",\"bild\":\"\",\"bewegung\":6,\"sichtweite\":-1,\"transportkapazitaet\":0,\"kann_ziele_einnehmen\":true,"
            "\"entitaeten\":[" MITGLIED("S", "") "]}")),
        // Mitglied ohne "ausruestung"
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT("Trupp",
            "{\"profil\":\"S\",\"leben\":1,\"ruestung\":3,\"widerstand\":3,\"staerke\":3,\"genauigkeit\":4,\"waffen\":[]}"))),
        // Mitglied ohne "widerstand"
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT("Trupp",
            "{\"profil\":\"S\",\"leben\":1,\"ruestung\":3,\"staerke\":3,\"genauigkeit\":4,"
            "\"waffen\":[],\"ausruestung\":[]}"))),
        // Einheit ohne Pflichtschluessel "bild" -- leer darf er sein, fehlen nicht
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa",
            "{\"typ\":\"T\",\"bewegung\":6,\"sichtweite\":4,\"transportkapazitaet\":0,\"kann_ziele_einnehmen\":true,"
            "\"entitaeten\":[" MITGLIED("S", "") "]}")),
        // Bild mit Zeichen ausserhalb [a-z0-9_], als Pfad gelesen, und keine Zeichenkette
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT_BILD("T", "Heavy_Tank", MITGLIED("S", "")))),
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT_BILD("T", "heavy-tank", MITGLIED("S", "")))),
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT_BILD("T", "../tiles", MITGLIED("S", "")))),
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa",
            "{\"typ\":\"T\",\"bild\":1,\"bewegung\":6,\"sichtweite\":4,\"transportkapazitaet\":0,\"kann_ziele_einnehmen\":true,"
            "\"entitaeten\":[" MITGLIED("S", "") "]}")),
        // leerer Einheitentyp
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT("", MITGLIED("S", "")))),
        // Wert negativ, zu gross, keine ganze Zahl, ein String
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa",
            "{\"typ\":\"T\",\"bild\":\"\",\"bewegung\":-1,\"sichtweite\":4,\"transportkapazitaet\":0,\"kann_ziele_einnehmen\":true,"
            "\"entitaeten\":[" MITGLIED("S", "") "]}")),
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa",
            "{\"typ\":\"T\",\"bild\":\"\",\"bewegung\":32768,\"sichtweite\":4,\"transportkapazitaet\":0,\"kann_ziele_einnehmen\":true,"
            "\"entitaeten\":[" MITGLIED("S", "") "]}")),
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa",
            "{\"typ\":\"T\",\"bild\":\"\",\"bewegung\":1.5,\"sichtweite\":4,\"transportkapazitaet\":0,\"kann_ziele_einnehmen\":true,"
            "\"entitaeten\":[" MITGLIED("S", "") "]}")),
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa",
            "{\"typ\":\"T\",\"bild\":\"\",\"bewegung\":\"6\",\"sichtweite\":4,\"transportkapazitaet\":0,\"kann_ziele_einnehmen\":true,"
            "\"entitaeten\":[" MITGLIED("S", "") "]}")),
        // kein Wahrheitswert
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa",
            "{\"typ\":\"T\",\"bild\":\"\",\"bewegung\":6,\"sichtweite\":4,\"transportkapazitaet\":0,\"kann_ziele_einnehmen\":1,"
            "\"entitaeten\":[" MITGLIED("S", "") "]}")),
        // unbekannte Waffenklasse
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT("T", MITGLIED("S", WAFFE("G", "gigantisch"))))),
        // Waffe ohne "vorbereitung", und keine Wahrheitswert darin
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT("T", MITGLIED("S",
            "{\"name\":\"G\",\"klasse\":\"heavy\",\"schuesse\":1,\"staerke\":3,"
            "\"min_reichweite\":0,\"max_reichweite\":24,\"durchschlag\":2,\"indirekt\":false}")))),
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT("T", MITGLIED("S",
            "{\"name\":\"G\",\"klasse\":\"heavy\",\"schuesse\":1,\"staerke\":3,"
            "\"min_reichweite\":0,\"max_reichweite\":24,\"durchschlag\":2,\"vorbereitung\":1,\"indirekt\":false}")))),
        // Waffe ohne "indirekt", und kein Wahrheitswert darin
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT("T", MITGLIED("S",
            "{\"name\":\"G\",\"klasse\":\"heavy\",\"schuesse\":1,\"staerke\":3,"
            "\"min_reichweite\":0,\"max_reichweite\":24,\"durchschlag\":2,\"vorbereitung\":false}")))),
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT("T", MITGLIED("S",
            "{\"name\":\"G\",\"klasse\":\"heavy\",\"schuesse\":1,\"staerke\":3,"
            "\"min_reichweite\":0,\"max_reichweite\":24,\"durchschlag\":2,\"vorbereitung\":false,\"indirekt\":\"ja\"}")))),
        // Ausruestung ohne Namen
        ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT("T",
            "{\"profil\":\"S\",\"leben\":1,\"ruestung\":3,\"widerstand\":3,\"staerke\":3,\"genauigkeit\":4,"
            "\"waffen\":[],\"ausruestung\":[{}]}"))),
    };

    for(size_t i=0;i < sizeof(fehlerhaft) / sizeof(fehlerhaft[0]); ++i)
    {
        TEST_ASSERT_EQUAL_INT_MESSAGE(i == 0 ? RAD_GAME_START_ERROR_SYNTAX : RAD_GAME_START_ERROR_SCHEMA,
                                      lade(fehlerhaft[i]), fehlerhaft[i]);
    }

    RAD_DestroyGameStart(&start);
}

///
/// Was das Schema zulaesst, die festen Felder des Spiels aber nicht halten: eine
/// eigene Absage (RAD_GAME_START_ERROR_LIMIT), nichts wird gekuerzt.
///
void test_spielstart_lehnt_ab_was_das_spiel_nicht_halten_kann(void)
{
    // Ein Name mit 32 Zeichen -- einer mehr, als neben der Null Platz hat.
    #define NAME_32 "abcdefghijklmnopqrstuvwxyz012345"
    // Ein Name mit 31 Zeichen geht gerade noch.
    #define NAME_31 "abcdefghijklmnopqrstuvwxyz01234"

    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_OK,
        lade(ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT(NAME_31, MITGLIED(NAME_31, WAFFE(NAME_31, "standard")))))));

    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_ERROR_LIMIT,
        lade(ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT(NAME_32, MITGLIED("S", ""))))));

    // Der Bild-Schluessel ebenso (RAD_UNIT_SPRITE_KEY_MAX): 31 Zeichen gehen, 32 nicht.
    #define BILD_31 "abcdefghijklmnopqrstuvwxyz_0123"
    #define BILD_32 "abcdefghijklmnopqrstuvwxyz_01234"
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_OK,
        lade(ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT_BILD("T", BILD_31, MITGLIED("S", ""))))));
    TEST_ASSERT_EQUAL_STRING(BILD_31, start->players[0].units[0].sprite);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_ERROR_LIMIT,
        lade(ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT_BILD("T", BILD_32, MITGLIED("S", ""))))));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_ERROR_LIMIT,
        lade(ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT("T", MITGLIED(NAME_32, ""))))));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_ERROR_LIMIT,
        lade(ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT("T", MITGLIED("S", WAFFE(NAME_32, "standard")))))));

    // Fuenf Waffen, eine mehr als RAD_UNIT_MAX_WEAPONS.
    #define W WAFFE("G", "standard")
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_ERROR_LIMIT,
        lade(ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT("T", MITGLIED("S", W "," W "," W "," W "," W))))));

    // Elf Mitglieder, eines mehr als RAD_UNIT_MAX_MEMBERS.
    #define M MITGLIED("S", "")
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_ERROR_LIMIT,
        lade(ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT("T", M "," M "," M "," M "," M "," M "," M "," M "," M "," M "," M)))));

    // 33 Einheiten, eine mehr als RAD_GAME_START_MAX_UNITS.
    #define E EINHEIT_1
    #define E4 E "," E "," E "," E
    #define E16 E4 "," E4 "," E4 "," E4
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_OK,
        lade(ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", E16 "," E16))));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_MAX_UNITS, start->players[0].number_of_units);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_ERROR_LIMIT,
        lade(ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", E16 "," E16 "," E))));

    RAD_DestroyGameStart(&start);
}

///
/// Ein misslungener Ladevorgang laesst den Stand des Aufrufers stehen.
///
void test_spielstart_liest_die_welt(void)
{
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_OK, lade(MIT_WELT(WELT)));
    // Behalten wird der Text, wie er in der Datei steht; geladen wird er erst beim
    // Einrichten (test_start_game.c).
    TEST_ASSERT_EQUAL_INT32((int32_t)strlen(WELT), start->world_length);
    TEST_ASSERT_EQUAL_STRING(WELT, start->world);

    // So schickt das Backend eine Karte ohne Siegfelder: die Liste leer, die
    // Hoehen flach -- beides da, nicht weggelassen.
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_OK,
        lade(MIT_WELT("{\"version\": 1, \"rows\": [\"..\"], \"heights\": [\"00\"], \"victory_tiles\": []}")));
    TEST_ASSERT_GREATER_THAN_INT32(0, start->world_length);

    // Ohne "welt" keine -- das Spiel behaelt dann seine.
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_OK, lade(ZWEI_SPIELER(SPIELER("a", "aaaaaaaa", EINHEIT_1))));
    TEST_ASSERT_EQUAL_INT32(0, start->world_length);
}

void test_spielstart_lehnt_fehlerhafte_welt_ab(void)
{
    // Alles, was der Leser einer Weltdatei ablehnt, lehnt auch der Spielstart ab --
    // schon beim Lesen, nicht erst beim Einrichten.
    const char *falsch[] = {
        MIT_WELT("[]"),
        MIT_WELT("\"Furt\""),
        MIT_WELT("{\"version\":2,\"rows\":[\"...\"]}"),
        MIT_WELT("{\"version\":1}"),
        MIT_WELT("{\"version\":1,\"rows\":[\"..x\"]}"),
        MIT_WELT("{\"version\":1,\"rows\":[\"...\",\"..\"]}"),
        MIT_WELT("{\"version\":1,\"rows\":[\"._\"],\"heights\":[\"01\"]}"),
        MIT_WELT("{\"version\":1,\"rows\":[\".~\"],\"victory_tiles\":[{\"x\":1,\"y\":0}]}"),
        MIT_WELT("{\"version\":1,\"rows\":[\".~\"],\"victory_tiles\":[{\"x\":2,\"y\":0}]}"),
        MIT_WELT("{\"version\":1,\"rows\":[\"...\"],\"farbe\":1}"),
        // Groesser, als das Spiel halten kann: 17 Felder breit.
        MIT_WELT("{\"version\":1,\"rows\":[\".................\"]}"),
    };
    for(size_t i=0;i < sizeof(falsch) / sizeof(falsch[0]); ++i)
    {
        TEST_ASSERT_EQUAL_INT_MESSAGE(RAD_GAME_START_ERROR_SCHEMA, lade(falsch[i]), falsch[i]);
    }
}

void test_spielstart_lehnt_zu_lange_welt_ab(void)
{
    // Eine gueltige Welt mit so vielen Leerzeichen, dass ihr Text nicht in
    // RAD_GameStart_t.world passt.
    const char *vorne = VORNE_WELT "{\"version\":1,";
    const char *hinten = "\"rows\":[\"...\"]}}";
    const size_t leer = RAD_GAME_START_WORLD_MAX;
    const size_t laenge = strlen(vorne) + leer + strlen(hinten);
    char *json = malloc(laenge + 1);
    TEST_ASSERT_NOT_NULL(json);
    memcpy(json, vorne, strlen(vorne));
    memset(json + strlen(vorne), ' ', leer);
    memcpy(json + strlen(vorne) + leer, hinten, strlen(hinten) + 1);

    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_ERROR_LIMIT, lade(json));
    free(json);
}

void test_spielstart_mit_welt_aus_datei(void)
{
    RAD_GameStart_t *gelesen = RAD_CreateGameStart();
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_OK,
        RAD_LoadGameStart(RAD_SCHEMA_EXAMPLES_DIR "/spielstart/valid/mit_welt.json", gelesen));

    TEST_ASSERT_GREATER_THAN_INT32(0, gelesen->world_length);
    TEST_ASSERT_NOT_NULL(strstr(gelesen->world, "\":^~\""));
    TEST_ASSERT_EQUAL_INT(2, gelesen->players[0].number_of_units);

    RAD_DestroyGameStart(&gelesen);
}

void test_spielstart_fehler_laesst_stand_unberuehrt(void)
{
    RAD_GameStart_t *vorher = RAD_CreateGameStart();
    TEST_ASSERT_NOT_NULL(vorher);
    strcpy(vorher->players[0].name, "vorher");

    const char *json = "{\"spieldaten\":[" SPIELER("neu", "aaaaaaaa", EINHEIT_1) "]}";
    TEST_ASSERT_NOT_EQUAL_INT(RAD_GAME_START_OK, RAD_ParseGameStart(json, strlen(json), vorher));

    TEST_ASSERT_EQUAL_STRING("vorher", vorher->players[0].name);

    RAD_DestroyGameStart(&vorher);
    TEST_ASSERT_NULL(vorher);
}

void test_spielstart_fehlende_datei(void)
{
    RAD_GameStart_t *gelesen = RAD_CreateGameStart();
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_ERROR_NOT_FOUND,
        RAD_LoadGameStart("/gibt/es/nicht/spielstart.json", gelesen));
    RAD_DestroyGameStart(&gelesen);
}

void test_spielstart_aus_datei(void)
{
    RAD_GameStart_t *gelesen = RAD_CreateGameStart();
    TEST_ASSERT_EQUAL_INT(RAD_GAME_START_OK,
        RAD_LoadGameStart(RAD_SCHEMA_EXAMPLES_DIR "/spielstart/valid/zwei_spieler.json", gelesen));

    TEST_ASSERT_EQUAL_STRING("test-user", gelesen->players[0].name);
    TEST_ASSERT_EQUAL_STRING("Erste Kompanie", gelesen->players[0].army_name);
    TEST_ASSERT_EQUAL_INT(2, gelesen->players[0].number_of_units);
    TEST_ASSERT_EQUAL_STRING("Zz1Yy2Xx", gelesen->players[1].identifier);

    // Ein Blick in die Werte: der Trupp mit Anfuehrer und Kanone, der Transporter
    // ohne Waffen.
    const RAD_Unit_t *trupp = &gelesen->players[0].units[0];
    TEST_ASSERT_EQUAL_STRING("Trupp", trupp->name);
    // Ohne Bild: leer, nicht fehlend.
    TEST_ASSERT_EQUAL_STRING("", trupp->sprite);
    TEST_ASSERT_EQUAL_UINT8(4, trupp->sight_range);
    TEST_ASSERT_EQUAL_INT(2, trupp->number_of_members);
    TEST_ASSERT_EQUAL_STRING("Kanone", trupp->members[0].weapons[1].name);
    TEST_ASSERT_EQUAL_INT(RAD_WEAPON_CLASS_HEAVY, trupp->members[0].weapons[1].weapon_class);
    TEST_ASSERT_FALSE(trupp->members[0].weapons[0].requires_preparation);
    TEST_ASSERT_TRUE(trupp->members[0].weapons[1].requires_preparation);
    TEST_ASSERT_FALSE(trupp->members[0].weapons[0].indirect_fire);
    TEST_ASSERT_TRUE(trupp->members[0].weapons[1].indirect_fire);

    const RAD_Unit_t *transporter = &gelesen->players[0].units[1];
    TEST_ASSERT_EQUAL_STRING("Transporter", transporter->name);
    TEST_ASSERT_EQUAL_INT(2, transporter->transport_capacity);
    TEST_ASSERT_EQUAL_INT(0, transporter->members[0].number_of_weapons);

    // Und das Gelaende.
    TEST_ASSERT_EQUAL_INT(-1, gelesen->terrain[RAD_TILE_TYPE_FOREST].movement_modifier);
    TEST_ASSERT_EQUAL_INT(2, gelesen->terrain[RAD_TILE_TYPE_FOREST].cover);
    TEST_ASSERT_TRUE(gelesen->terrain[RAD_TILE_TYPE_WATER_DEEP].impassable);

    RAD_DestroyGameStart(&gelesen);
}

///
/// Kennung und Id (start_game.h): gepackt, umkehrbar, und nie RAD_USER_NONE fuer
/// eine gueltige Kennung.
///
void test_spielstart_kennung_wird_zur_id(void)
{
    TEST_ASSERT_EQUAL_UINT64(0x614233784B397051ull, RAD_UserIdFromIdentifier("aB3xK9pQ"));
    TEST_ASSERT_EQUAL_UINT64(0x3030303030303030ull, RAD_UserIdFromIdentifier("00000000"));

    char zurueck[RAD_GAME_START_IDENTIFIER_LENGTH + 1];
    TEST_ASSERT_TRUE(RAD_IdentifierFromUserId(RAD_UserIdFromIdentifier("Zz1Yy2Xx"), zurueck));
    TEST_ASSERT_EQUAL_STRING("Zz1Yy2Xx", zurueck);

    // Keine Kennung: zu kurz, zu lang, falsche Zeichen, NULL.
    TEST_ASSERT_EQUAL_UINT64(RAD_USER_NONE, RAD_UserIdFromIdentifier("aaaa"));
    TEST_ASSERT_EQUAL_UINT64(RAD_USER_NONE, RAD_UserIdFromIdentifier("aaaaaaaaa"));
    TEST_ASSERT_EQUAL_UINT64(RAD_USER_NONE, RAD_UserIdFromIdentifier("aaaa aaa"));
    TEST_ASSERT_EQUAL_UINT64(RAD_USER_NONE, RAD_UserIdFromIdentifier(NULL));

    // Und keine Id: 0x1, wie ihn der Client heute fest sendet, ist keine Kennung.
    TEST_ASSERT_FALSE(RAD_IdentifierFromUserId((RAD_UserId_t)0x1, zurueck));
    TEST_ASSERT_EQUAL_STRING("", zurueck);
}
