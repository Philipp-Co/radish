"""
Eine Armee in einem Spiel: ob sie zum Punktelimit passt, und die Sperre, die
verhindert, dass sie sich am Spiel vorbei aendert.

Beide Seiten sperren die Zeile der Armee, bevor sie entscheiden:
- Erstellen und Beitreten (lock_army_for_game), bevor sie die Kosten rechnen;
- Aendern und Loeschen (army_for_change), bevor sie pruefen, ob ein Spiel auf
  die Armee verweist.
Ein gleichzeitiges Aendern wartet so, bis das Spiel auf die Armee verweist, und
scheitert dann; ein Aendern, das schon laeuft, ist durch, bevor die Kosten
gerechnet werden. Gesperrt wird nur die Armee (of=("self",)), nicht Spieler
oder Spezies -- den Spieler sperrt matchmaking selbst.
"""

# Djangos Standard-User-Model (kein AUTH_USER_MODEL).
# pylint: disable-next=imported-auth-user
from django.contrib.auth.models import User
from django.db.models import Q

from api.domain.armies.queries import armies_with_costs
from api.domain.errors import Conflict, Invalid, NotFound
from api.models import Army, Game, Player


def army_problem(army: Army | None, points_limit: int) -> str | None:
    """
    Was dagegen spricht, mit der Armee bei points_limit anzutreten: es gibt
    sie nicht, sie hat keine Einheiten oder sie kostet zu viel. None, wenn sie
    passt. army muss ueber armies_with_costs() geladen sein.
    """
    if army is None:
        return "Armee nicht gefunden."
    if not army.units.all():
        return f"Die Armee „{army.name}“ hat noch keine Einheiten."
    cost: int = army.total_cost()
    if cost > points_limit:
        return f"Die Armee „{army.name}“ kostet {cost} Punkte, erlaubt sind hoechstens {points_limit}."
    return None


def lock_army_for_game(player: Player, army_id: int, points_limit: int) -> Army:
    """
    Die Armee, mit der ein Spieler antreten will, gesperrt bis zum Ende der
    laufenden Transaktion: sie muss ihm gehoeren, mindestens eine Einheit haben
    und darf hoechstens points_limit kosten. Sonst Invalid.
    """
    army: Army | None = (
        armies_with_costs().select_for_update(of=("self",)).filter(pk=army_id, player=player).first()
    )
    problem: str | None = army_problem(army, points_limit)
    if problem is not None:
        raise Invalid(problem)
    # Ohne Problem gibt es die Armee (army_problem meldet None als Problem).
    assert army is not None
    return army


def game_using(army: Army) -> Game | None:
    """Das Spiel (Lobby oder laufend), in dem die Armee antritt, oder None."""
    return Game.objects.filter(Q(host_army=army) | Q(second_player_army=army)).first()


def army_for_change(user: User, army_id: int) -> Army:
    """
    Die eigene Armee, gesperrt bis zum Ende der laufenden Transaktion, damit
    sie geaendert oder geloescht werden kann. NotFound, wenn es sie fuer den
    User nicht gibt (auch die eines anderen: die API verraet nicht, welche ids
    es gibt); Conflict, wenn sie in einem Spiel steckt -- sonst liesse sie sich
    nachtraeglich ueber dessen Punktelimit bringen.
    """
    army: Army | None = (
        Army.objects.select_for_update(of=("self",)).filter(pk=army_id, player__user=user).first()
    )
    if army is None:
        raise NotFound("Armee nicht gefunden.")
    game: Game | None = game_using(army)
    if game is not None:
        raise Conflict(
            f"Die Armee wird im Spiel „{game.name}“ verwendet und kann erst danach geaendert oder geloescht werden."
        )
    return army
