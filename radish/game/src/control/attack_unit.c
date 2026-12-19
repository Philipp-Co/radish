#include <radish/game/game.h>
#include <radish/game/model/game.h>
#include <radish/game/control/commands.h>
#include <radish/game/control/unit_turn.h>
#include <radish/game/control/dice.h>
#include <radish/game/control/visibility.h>
#include <radish/logging/logging.h>
#include <inttypes.h>
#include <stddef.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_ATTACK_UNIT_LOG_NAME "game/control/attack_unit"
#include <string.h>

///
/// Der Angriff einer Einheit auf ein Feld (RAD_COMMAND_TYPE_ATTACK): die
/// Fabrik, die Regel samt Reichweite, das Ausfuehren und der Kampf -- alles, was
/// zu diesem Kommando gehoert, an einer Stelle. Was Ziehen und Angreifen
/// gemeinsam verlangen, steht in control/unit_turn.c.
///
/// **Der Kampf, Schuss fuer Schuss.** Jede Waffe jedes Mitglieds, die das Feld
/// erreicht, feuert alle ihre Schuesse; jeder Schuss geht durch vier Stufen, und
/// jede wird mit dem W10 des Spiels (RAD_Game_t.dice) entschieden:
///
///     1. Treffer       W10 >= Genauigkeit des Schuetzen
///                      -> ein zufaelliges Mitglied der Zieleinheit ist getroffen
///     2. Durchschlag   W10 + Durchschlag der Waffe >= Ruestung des Getroffenen
///     3. Wirkung       W10 + Staerke der Waffe     >= Widerstand des Getroffenen
///     4. Schaden       ein Lebenspunkt weniger
///
/// Faellt ein Mitglied auf 0, ist es nicht mehr da; hat die Einheit keins mehr,
/// ist sie zerstoert (RAD_GameDestroyUnit), und der Angriff ist zu Ende -- die
/// uebrigen Schuesse werden nicht gewuerfelt.
///
/// **Gezaehlt wird je Waffe** (RAD_AttackWeaponResult_t): jede Waffe, die
/// schiesst, bekommt einen Eintrag im Ergebnis, und erst ihre Summe ergibt die
/// Zaehler des ganzen Angriffs.
///
/// **Die Deckung des Gelaendes** (RAD_Terrain_t.cover) spielt im Kampf keine
/// Rolle: das Feld, auf dem das Ziel steht, erschwert den Treffer nicht.
///
/// **Die Reihenfolge ist fest**: Mitglieder, darin Waffen, darin Schuesse, je in
/// ihrer Reihenfolge. Zum selben Seed kommt also derselbe Kampf heraus.
///
/// Angegriffen werden darf jedes Feld in Reichweite und in Sicht, auch ein
/// leeres -- dann wird nicht geschossen -- und auch eine eigene Einheit, die dann
/// wie jede andere getroffen wird. Spaetere Regeln koennen das einschraenken.
///
/// **Nur, was der Besitzer sieht.** Angegriffen wird grundsaetzlich nur ein
/// Feld, das der Besitzer der Einheit sieht -- mit wenigstens einer seiner
/// Einheiten, in ihrer Sichtweite und Sichtlinie (RAD_GameIsTileVisible), wie
/// der Nebel. Ins Unbekannte schiesst keiner, auch nicht mit einer Waffe, die
/// weiter reicht, als ihre Einheit sieht. Eine Einheit ohne Besitzer sieht fuer
/// niemanden und greift deshalb nie an.
///
/// **Die Sichtlinie** der Einheit braucht dazu jede Waffe, die direkt feuert:
/// sie versperren Gelaende (RAD_Terrain_t.blocks_sight) und Einheiten auf den
/// Feldern zwischen Schuetze und Ziel (RAD_GameHasLineOfSight).
///
/// **Eine Waffe, die indirekt feuert** (RAD_Weapon_t.indirect_fire), braucht
/// sie nicht: sie feuert auch auf ein Feld, das ihre Einheit nicht sieht, wenn
/// es eine andere Einheit desselben Besitzers sieht -- ein Beobachter.
/// Entschieden wird je Waffe (RAD_AttackSight_t): Sieht die Einheit das Ziel
/// selbst, feuern alle Waffen, die reichen; sieht es nur ein Beobachter, nur die
/// indirekten, und die anderen schweigen still wie eine ausser Reichweite.
///
/// **Eine Waffe, die Vorbereitung braucht** (RAD_Weapon_t.requires_preparation),
/// feuert nur, wenn ihre Einheit vorbereitet ist (RAD_Unit_t.conditions.prepared).
/// Sonst schweigt sie still wie eine ausser Reichweite -- und erreicht auch fuer
/// die Regel kein Feld. Der Angriff selbst nimmt der Einheit die Vorbereitung nicht.
///

///
/// Wer das Zielfeld sieht -- davon haengt ab, welche Waffen darauf feuern
/// duerfen (RAD_GameWeaponMayFire).
///
typedef enum
{
    /// Der Besitzer sieht das Feld nicht (RAD_GameIsTileVisible): keine Waffe.
    RAD_ATTACK_SIGHT_NONE = 0,

    /// Er sieht es, aber nicht die Einheit selbst: nur die indirekten Waffen.
    RAD_ATTACK_SIGHT_OBSERVED,

    /// Er sieht es, und die Einheit hat Sichtlinie (RAD_GameHasLineOfSight):
    /// jede Waffe.
    RAD_ATTACK_SIGHT_DIRECT
} RAD_AttackSight_t;

static RAD_AttackSight_t RAD_GameAttackSight(const RAD_Game_t *game, const RAD_Unit_t *unit, int32_t x, int32_t y);
static bool RAD_GameUnitReaches(const RAD_Unit_t *unit, int32_t x, int32_t y, RAD_AttackSight_t sight);
static bool RAD_GameWeaponMayFire(const RAD_Unit_t *unit, const RAD_Weapon_t *weapon, int32_t distance,
                                  RAD_AttackSight_t sight);
static bool RAD_GameTileBlocksSight(const RAD_Game_t *game, int32_t x, int32_t y);
static void RAD_GameFireShot(RAD_Game_t *game, const RAD_UnitMember_t *shooter, const RAD_Weapon_t *weapon,
                             RAD_Unit_t *target, RAD_AttackWeaponResult_t *counts);
static void RAD_GameAddWeaponResult(RAD_AttackResult_t *result, const RAD_AttackWeaponResult_t *counts);
static void RAD_GameRemoveMember(RAD_Unit_t *unit, int32_t member);
static void RAD_GameLogAttacked(const RAD_AttackResult_t *result);

bool RAD_GameAttack(RAD_Game_t *game, RAD_UnitId_t id, int16_t x, int16_t y, RAD_Command_t *output)
{
    // Wie beim Aufstellen: erst pruefen, dann schreiben.
    if((game == NULL) || (output == NULL) || (id < 0))
    {
        return false;
    }

    output->header.type = RAD_COMMAND_TYPE_ATTACK;
    output->header.sequence = game->current_sequence_number++;
    output->header.user = game->local_user;

    output->command.attack.unit = id;
    output->command.attack.x = x;
    output->command.attack.y = y;
    return true;
}

RAD_GameResult_t RAD_GameCheckAttack(const RAD_Game_t *game, RAD_UserId_t user, RAD_UnitId_t unit, int32_t x, int32_t y)
{
    // In der Reihenfolge der Fragen: ob ueberhaupt, wer (control/unit_turn.h),
    // womit, dann wohin.
    const RAD_GameResult_t may_command = RAD_GameCheckUnitCommand(game, user, unit);
    if(may_command != RAD_GAME_OK)
    {
        return may_command;
    }
    const RAD_Unit_t *candidate = RAD_UnitPoolUnitById(game->unit_pool, unit);
    const RAD_GameResult_t may_act = RAD_GameCheckUnitMayAct(candidate);
    if(may_act != RAD_GAME_OK)
    {
        return may_act;
    }
    if(candidate->turn.attacked)
    {
        return RAD_GAME_ERROR_UNIT_ALREADY_ATTACKED;
    }

    if(!RAD_WorldInBounds(&game->world, x, y))
    {
        return RAD_GAME_ERROR_OUT_OF_BOUNDS;
    }
    // Erst die Reichweite, als saehe die Einheit das Ziel; dann ihre
    // Sichtlinie -- ohne sie zaehlen nur die indirekten Waffen --; zuletzt, ob
    // ihr Besitzer das Feld ueberhaupt sieht. So sagt die Antwort, woran es
    // liegt: an den Waffen oder an dem, was man sieht.
    if(!RAD_GameUnitReaches(candidate, x, y, RAD_ATTACK_SIGHT_DIRECT))
    {
        return RAD_GAME_ERROR_TARGET_OUT_OF_RANGE;
    }
    if(!RAD_GameHasLineOfSight(game, candidate->x, candidate->y, x, y)
       && !RAD_GameUnitReaches(candidate, x, y, RAD_ATTACK_SIGHT_OBSERVED))
    {
        return RAD_GAME_ERROR_NO_LINE_OF_SIGHT;
    }
    if(!RAD_GameIsTileVisible(game, candidate->owner, x, y))
    {
        return RAD_GAME_ERROR_TARGET_NOT_VISIBLE;
    }

    return RAD_GAME_OK;
}

bool RAD_GameUnitCanAttack(const RAD_Game_t *game, RAD_UnitId_t unit)
{
    // Wie RAD_GameUnitCanMove: nur was an der Einheit haengt, und vorbei ist vorbei.
    if(RAD_GameIsFinished(game))
    {
        return false;
    }
    const RAD_Unit_t *candidate = RAD_UnitPoolUnitById(game->unit_pool, unit);
    return (RAD_GameCheckUnitMayAct(candidate) == RAD_GAME_OK) && !candidate->turn.attacked;
}

///
/// Eine Einheit greift ein Feld an. Die Regel steht in RAD_GameCheckAttack und
/// gilt hier noch einmal, wie beim Aufstellen -- mit dem Absender "user": ob er
/// dran ist und ob die Einheit seine ist, entscheidet das Spiel selbst. Abgelehnt wird still -- ohne
/// Ereignis, nur mit einer Zeile im Log, wie auch das Ergebnis eines Angriffs.
///
/// Angenommen zaehlt der Angriff, bevor geschossen wird (RAD_Unit_t.turn), und
/// gemeldet wird er danach, mit dem, was er bewirkt hat (RAD_AttackResult_t).
///
void RAD_GameHandleAttackCommand(RAD_Game_t *game, RAD_UserId_t user, const RAD_CommandAttack_t *attack)
{
    const RAD_GameResult_t allowed = RAD_GameCheckAttack(game, user, attack->unit, attack->x, attack->y);
    if(allowed != RAD_GAME_OK)
    {
        RAD_LogInfo(RAD_ATTACK_UNIT_LOG_NAME, "Spieler 0x%" PRIx64 ": Einheit %d greift (%d,%d) nicht an: %s",
                    user, (int)attack->unit, (int)attack->x, (int)attack->y, RAD_GameResultText(allowed));
        return;
    }

    RAD_Unit_t *unit = RAD_WorldUnitById(&game->world, attack->unit);
    unit->turn.attacked = 1;

    RAD_Unit_t *target = RAD_WorldUnitAt(&game->world, attack->x, attack->y);
    RAD_AttackResult_t result = {
        .attacker = unit->id,
        .target = (target != NULL) ? target->id : RAD_UNIT_NONE,
        .x = attack->x,
        .y = attack->y
    };

    // Wer davon erfaehrt, entscheidet sich hier und nicht in der Welt -- und
    // vor dem Kampf: faellt das Ziel, saehe danach mancher durch sein Feld, der
    // es beim Schuss nicht tat. Zwei Listen:
    //
    //   ganz          der Besitzer der angreifenden Einheit und jeder, der ihr
    //                 Feld sieht -- sie wissen, wer geschossen hat
    //   ohne Schuetze der Besitzer der getroffenen Einheit und jeder, der das
    //                 Zielfeld sieht, aber nicht den Schuetzen -- sie erfahren,
    //                 was ankam, nicht woher (RAD_AttackResult_t.attacker leer)
    //
    // Wer nur den Schuetzen sieht, bekommt das ganze Ergebnis, auch das Ziel.
    // Eine bekannte Luecke: er erfaehrt so, was auf einem Feld stand, das er
    // nicht sieht. Den Besitzer des Schuetzen betrifft sie nicht -- er sieht
    // das Zielfeld immer (RAD_GameCheckAttack).
    RAD_Recipients_t whole;
    RAD_GameRecipientsForTile(game, unit->owner, unit->x, unit->y, &whole);
    RAD_Recipients_t at_target;
    RAD_GameRecipientsForTile(game, (target != NULL) ? target->owner : RAD_USER_NONE,
                              attack->x, attack->y, &at_target);
    RAD_Recipients_t anonymous = { .number_of_users = 0, .variant = true };
    for(int32_t i = 0; i < at_target.number_of_users; ++i)
    {
        if(!RAD_RecipientsContains(&whole, at_target.users[i]))
        {
            RAD_RecipientsAdd(&anonymous, at_target.users[i]);
        }
    }

    // Eine Einheit ohne Mitglieder kommt aus keiner Armee (RAD_WorldAddReserveUnit
    // verlangt eins), wohl aber aus RAD_WorldSpawnUnit. Auf sie wird nicht
    // geschossen -- es gaebe kein Mitglied, das ein Treffer waehlen koennte.
    if((target != NULL) && (target->number_of_members <= 0))
    {
        target = NULL;
    }

    const int32_t distance = RAD_GameDistance(unit, attack->x, attack->y);

    // Vor dem Kampf, wie die Empfaenger: faellt das Ziel, saehe danach mancher
    // anders. RAD_GameCheckAttack hat schon verlangt, dass der Besitzer sieht.
    const RAD_AttackSight_t sight = RAD_GameAttackSight(game, unit, attack->x, attack->y);

    for(int32_t m = 0; (target != NULL) && (m < unit->number_of_members) && (m < RAD_UNIT_MAX_MEMBERS); ++m)
    {
        const RAD_UnitMember_t *shooter = &unit->members[m];
        for(int32_t w = 0; (target != NULL) && (w < shooter->number_of_weapons) && (w < RAD_UNIT_MAX_WEAPONS); ++w)
        {
            const RAD_Weapon_t *weapon = &shooter->weapons[w];
            if(!RAD_GameWeaponMayFire(unit, weapon, distance, sight) || (weapon->shots <= 0))
            {
                continue;
            }

            // Ein Eintrag je Waffe, die schiesst -- hoechstens einer je Waffe
            // jedes Mitglieds, das Feld reicht also (RAD_ATTACK_MAX_WEAPONS).
            RAD_AttackWeaponResult_t *counts = &result.weapons[result.number_of_weapons++];
            counts->member = m;
            counts->weapon = w;

            for(int32_t shot = 0; (target != NULL) && (shot < weapon->shots); ++shot)
            {
                RAD_GameFireShot(game, shooter, weapon, target, counts);

                // Ohne Mitglied keine Einheit: vom Feld, und der Angriff ist aus.
                if(target->number_of_members == 0)
                {
                    RAD_GameDestroyUnit(game, target->id);
                    result.target_destroyed = true;
                    target = NULL;
                }
            }
            RAD_GameAddWeaponResult(&result, counts);
        }
    }

    // Gemeldet nach dem Kampf: ein Abonnent soll sie schon als eine sehen, die
    // angegriffen hat, und das Ziel mit dem, was davon uebrig ist -- an die
    // beiden Listen von oben, ohne Schuetzen an die zweite. Der Abonnent ohne
    // Empfaenger bekommt es genau einmal, ganz; die zweite ist eine weitere
    // Fassung und geht nur an ihre Liste (RAD_Recipients_t.variant).
    RAD_WorldNotifyUnitAttacked(&game->world, &result, &whole);
    if(anonymous.number_of_users > 0)
    {
        RAD_AttackResult_t without_attacker = result;
        without_attacker.attacker = RAD_UNIT_NONE;
        without_attacker.number_of_weapons = 0;
        RAD_WorldNotifyUnitAttacked(&game->world, &without_attacker, &anonymous);
    }

    RAD_GameLogAttacked(&result);
}

///
/// @brief Meldet das Ergebnis eines Angriffs mit INFO ins Log.
///
/// Die Zaehler ueber alle Waffen (RAD_AttackResult_t), dazu, ob das Ziel faellt.
/// Ein Angriff auf ein leeres Feld ist angenommen und verbraucht, trifft aber
/// niemanden; er steht als solcher da.
///
/// @param[in] result Das ganze Ergebnis, mit Schuetzen.
///
static void RAD_GameLogAttacked(const RAD_AttackResult_t *result)
{
    if(result->target == RAD_UNIT_NONE)
    {
        RAD_LogInfo(RAD_ATTACK_UNIT_LOG_NAME, "Einheit %d greift das leere Feld (%d,%d) an",
                    (int)result->attacker, (int)result->x, (int)result->y);
        return;
    }
    RAD_LogInfo(RAD_ATTACK_UNIT_LOG_NAME,
                "Einheit %d greift Einheit %d auf (%d,%d) an: %d Schuesse, %d Treffer, %d durch, %d Schaden, %d gefallen%s",
                (int)result->attacker, (int)result->target, (int)result->x, (int)result->y,
                (int)result->shots, (int)result->hits, (int)result->penetrations, (int)result->wounds,
                (int)result->members_killed, result->target_destroyed ? ", Ziel zerstoert" : "");
}

///
/// Ein Schuss von "shooter" mit "weapon" auf "target", durch die vier Stufen
/// oben. Jede Stufe, die er schafft, zaehlt
/// in "counts", dem Eintrag seiner Waffe; an der ersten, die er nicht schafft,
/// ist er zu Ende. "target" hat wenigstens ein Mitglied.
///
static void RAD_GameFireShot(RAD_Game_t *game, const RAD_UnitMember_t *shooter, const RAD_Weapon_t *weapon,
                             RAD_Unit_t *target, RAD_AttackWeaponResult_t *counts)
{
    counts->shots++;

    // 1. Trifft er das Feld? Getroffen ist dann eines der Mitglieder, die noch
    // da sind.
    if(RAD_DiceD10(&game->dice) < shooter->accuracy)
    {
        return;
    }
    counts->hits++;
    const int32_t victim_index = RAD_DiceRoll(&game->dice, target->number_of_members) - 1;
    RAD_UnitMember_t *victim = &target->members[victim_index];

    // 2. Kommt er durch die Ruestung?
    if(RAD_DiceD10(&game->dice) + weapon->penetration < victim->armor)
    {
        return;
    }
    counts->penetrations++;

    // 3. Wirkt er gegen den Widerstand?
    if(RAD_DiceD10(&game->dice) + weapon->strength < victim->toughness)
    {
        return;
    }
    counts->wounds++;

    // 4. Ein Lebenspunkt weniger -- und bei keinem mehr ist das Mitglied weg.
    victim->health--;
    if(victim->health <= 0)
    {
        RAD_GameRemoveMember(target, victim_index);
        counts->members_killed++;
    }
}

///
/// Zaehlt den Eintrag einer Waffe in die Zaehler des ganzen Angriffs.
///
static void RAD_GameAddWeaponResult(RAD_AttackResult_t *result, const RAD_AttackWeaponResult_t *counts)
{
    result->shots += counts->shots;
    result->hits += counts->hits;
    result->penetrations += counts->penetrations;
    result->wounds += counts->wounds;
    result->members_killed += counts->members_killed;
}

///
/// Nimmt das Mitglied "member" aus der Einheit; die hinter ihm ruecken auf, damit
/// die Reihe ohne Luecke und in ihrer Reihenfolge bleibt.
///
static void RAD_GameRemoveMember(RAD_Unit_t *unit, int32_t member)
{
    const int32_t behind = unit->number_of_members - member - 1;
    if(behind > 0)
    {
        memmove(&unit->members[member], &unit->members[member + 1], (size_t)behind * sizeof(unit->members[0]));
    }
    unit->number_of_members--;
    memset(&unit->members[unit->number_of_members], 0, sizeof(unit->members[0]));
}

///
/// Reicht wenigstens eine Waffe eines Mitglieds von "unit" bis (x, y)? Die
/// Entfernung in Feldern waagerecht plus senkrecht, zwischen min_range und
/// max_range der Waffe (RAD_GameCheckAttack). Das eigene Feld nie. Eine Waffe,
/// die Vorbereitung braucht, nur, wenn die Einheit vorbereitet ist, und bei
/// "sight" RAD_ATTACK_SIGHT_OBSERVED nur eine, die indirekt feuert.
///
static bool RAD_GameUnitReaches(const RAD_Unit_t *unit, int32_t x, int32_t y, RAD_AttackSight_t sight)
{
    const int32_t distance = RAD_GameDistance(unit, x, y);
    if(distance == 0)
    {
        return false;
    }

    for(int32_t m = 0; (m < unit->number_of_members) && (m < RAD_UNIT_MAX_MEMBERS); ++m)
    {
        const RAD_UnitMember_t *member = &unit->members[m];
        for(int32_t w = 0; (w < member->number_of_weapons) && (w < RAD_UNIT_MAX_WEAPONS); ++w)
        {
            if(RAD_GameWeaponMayFire(unit, &member->weapons[w], distance, sight))
            {
                return true;
            }
        }
    }

    return false;
}

///
/// Darf "weapon" von "unit" auf ein Feld "distance" Felder weit feuern, das so
/// gesehen wird, wie "sight" sagt? Sie muss reichen, und braucht sie
/// Vorbereitung, muss die Einheit vorbereitet sein. Sieht der Besitzer das Feld
/// nicht, feuert keine; hat die Einheit keine Sichtlinie, nur eine indirekte.
///
static bool RAD_GameWeaponMayFire(const RAD_Unit_t *unit, const RAD_Weapon_t *weapon, int32_t distance,
                                  RAD_AttackSight_t sight)
{
    if(weapon->requires_preparation && !unit->conditions.prepared)
    {
        return false;
    }
    if((sight == RAD_ATTACK_SIGHT_NONE) || ((sight == RAD_ATTACK_SIGHT_OBSERVED) && !weapon->indirect_fire))
    {
        return false;
    }
    return (distance >= weapon->min_range) && (distance <= weapon->max_range);
}

///
/// Wie (x, y) fuer einen Angriff von "unit" gesehen wird: gar nicht, wenn ihr
/// Besitzer es nicht sieht; sonst mit Sichtlinie der Einheit oder ohne.
///
static RAD_AttackSight_t RAD_GameAttackSight(const RAD_Game_t *game, const RAD_Unit_t *unit, int32_t x, int32_t y)
{
    if(!RAD_GameIsTileVisible(game, unit->owner, x, y))
    {
        return RAD_ATTACK_SIGHT_NONE;
    }
    if(RAD_GameHasLineOfSight(game, unit->x, unit->y, x, y))
    {
        return RAD_ATTACK_SIGHT_DIRECT;
    }
    return RAD_ATTACK_SIGHT_OBSERVED;
}

///
/// Die Regel steht in game.h. Gelaufen wird die Linie Feld fuer Feld, wie sie
/// die Kanten des Rasters kreuzt -- jedes Feld, durch das sie geht, und keins
/// daneben.
///
/// Gerechnet wird in ganzen Zahlen: die Linie geht von Mitte zu Mitte, nach
/// ix Schritten waagerecht und iy senkrecht steht sie vor der Kante bei
/// (2*ix + 1) / (2*nx) bzw. (2*iy + 1) / (2*ny) ihrer Laenge. Welche sie
/// zuerst kreuzt, sagt der Vergleich ueber Kreuz; sind beide gleich, geht sie
/// durch die Ecke. Zum selben Paar Felder kommt also immer dieselbe Antwort, und
/// in umgekehrter Richtung dieselben Felder.
///
bool RAD_GameHasLineOfSight(const RAD_Game_t *game, int32_t from_x, int32_t from_y, int32_t to_x, int32_t to_y)
{
    if((game == NULL)
       || !RAD_WorldInBounds(&game->world, from_x, from_y)
       || !RAD_WorldInBounds(&game->world, to_x, to_y))
    {
        return false;
    }

    const int32_t nx = (to_x > from_x) ? (to_x - from_x) : (from_x - to_x);
    const int32_t ny = (to_y > from_y) ? (to_y - from_y) : (from_y - to_y);
    const int32_t sx = (to_x > from_x) ? 1 : -1;
    const int32_t sy = (to_y > from_y) ? 1 : -1;

    int32_t x = from_x;
    int32_t y = from_y;
    for(int32_t ix = 0, iy = 0; (ix < nx) || (iy < ny);)
    {
        const int32_t decision = (1 + 2 * ix) * ny - (1 + 2 * iy) * nx;
        if(decision == 0)
        {
            // Durch die Ecke: versperrt nur, wenn beide Felder daneben es sind.
            // Keins davon ist ein Ende -- das naechste Feld liegt schraeg.
            if(RAD_GameTileBlocksSight(game, x + sx, y) && RAD_GameTileBlocksSight(game, x, y + sy))
            {
                return false;
            }
            x += sx;
            y += sy;
            ++ix;
            ++iy;
        }
        else if(decision < 0)
        {
            x += sx;
            ++ix;
        }
        else
        {
            y += sy;
            ++iy;
        }

        // Das Ziel selbst versperrt nichts.
        if(((x != to_x) || (y != to_y)) && RAD_GameTileBlocksSight(game, x, y))
        {
            return false;
        }
    }

    return true;
}

///
/// Versperrt das Feld (x, y) die Sicht -- sein Gelaende oder eine Einheit darauf?
/// (x, y) liegt in der Welt: es liegt auf der Linie zwischen zwei Feldern darin,
/// und die Welt ist ein Rechteck.
///
static bool RAD_GameTileBlocksSight(const RAD_Game_t *game, int32_t x, int32_t y)
{
    const RAD_Tile_t *tile = &game->world.tiles[y][x];
    return tile->terrain.blocks_sight || (tile->unit != RAD_UNIT_NONE);
}
