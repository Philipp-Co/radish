#ifndef __RAD_CONTROL_ATTACK_TARGET_H__
#define __RAD_CONTROL_ATTACK_TARGET_H__

#include <stdbool.h>
#include <stdint.h>
#include <radish/model/unit.h>
#include <radish/model/world.h>

///
/// Ob ein Feld Ziel eines Angriffs sein kann -- nach denselben Gruenden in
/// derselben Reihenfolge wie im Spiel (RAD_GameCheckAttack), soweit der Client
/// sie kennt. Zielwahl und Markierung fragen beide hier, so markiert die
/// Ansicht genau, was sie als Ziel annimmt.
///

///
/// Waffen einer Einheit: je Mitglied hoechstens RAD_CLIENT_MEMBER_WEAPONS_MAX.
///
#define RAD_CONTROL_ATTACK_RANGES_MAX (RAD_CLIENT_UNIT_MEMBERS_MAX * RAD_CLIENT_MEMBER_WEAPONS_MAX)

///
/// Wie weit eine Waffe reicht, in Feldern waagerecht plus senkrecht: von
/// "min_range" -- 0 heisst ohne Mindestweite -- bis "max_range". "indirect": sie
/// feuert auch ohne Sichtlinie (RAD_ClientWeapon_t.indirect_fire).
///
typedef struct
{
    int32_t min_range;
    int32_t max_range;
    bool indirect;
} RAD_ControlWeaponRange_t;

///
/// Die Waffen einer angreifenden Einheit, die feuern duerfen
/// (RAD_ControlReadAttackRanges); "count" belegt.
///
typedef struct
{
    RAD_ControlWeaponRange_t ranges[RAD_CONTROL_ATTACK_RANGES_MAX];
    int32_t count;
} RAD_ControlAttackRanges_t;

///
/// Ob "unit" jetzt angreifen darf: sie gehoert "own", der ist am Zug, das Spiel
/// laeuft noch (control/turn.h), und sie ist in diesem Zug weder aufgestellt
/// worden noch hat sie schon angegriffen. false fuer NULL.
///
bool RAD_ControlMayAttack(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own, const RAD_ClientUnit_t *unit);

///
/// Liest nach "ranges", wie weit die Waffen aller Mitglieder von "unit" reichen;
/// NULL: keine Waffen. Eine Waffe, die Vorbereitung braucht, zaehlt nur, wenn
/// die Einheit vorbereitet ist -- wie im Spiel, sonst boete die Ansicht Ziele
/// an, die der Server ablehnt.
///
void RAD_ControlReadAttackRanges(const RAD_ClientUnit_t *unit, RAD_ControlAttackRanges_t *ranges);

///
/// Die groesste Reichweite unter "ranges"; 0 ohne Waffen.
///
int32_t RAD_ControlAttackMaxRange(const RAD_ControlAttackRanges_t *ranges);

///
/// Warum eine Einheit des Spielers "own" auf "from" mit den Waffen "ranges" das
/// Feld "target" in "world" nicht angreifen darf; NULL, wenn sie darf:
///
///   - das Feld der Einheit selbst
///   - ein Feld, das der Client nicht kennt
///   - eine eigene Einheit darauf (das Spiel liesse sie zu, die Zielwahl nicht)
///   - keine Waffe reicht so weit
///   - nicht in Sicht (control/line_of_sight.h), und keine Waffe, die so weit
///     reicht, feuert indirekt
///   - im Nebel (control/visibility.h): angegriffen wird nur, was man sieht
///
/// Ein leeres Feld ist ein Ziel. Ein statischer Text: nicht freigeben. "world"
/// ist nicht NULL.
///
const char* RAD_ControlAttackRejection(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own,
                                       const RAD_ControlAttackRanges_t *ranges,
                                       RAD_ClientPosition_t from, RAD_ClientPosition_t target);

///
/// Wie RAD_ControlAttackRejection, nur fuer einen Angriff auf eine Einheit: ein
/// bekanntes Feld ohne Einheit ist kein Ziel ("keine Einheit").
///
const char* RAD_ControlUnitAttackRejection(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own,
                                           const RAD_ControlAttackRanges_t *ranges,
                                           RAD_ClientPosition_t from, RAD_ClientPosition_t target);

#endif
