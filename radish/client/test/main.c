#include <unity.h>

///
/// Der Runner fuer die Host-Tests des Clients (client/test/CMakeLists.txt). Die
/// Prototypen und RUN_TEST stehen von Hand hier, wie in game/test -- Unity laeuft
/// ohne den Ruby-Generator.
///

void test_sprite_liest_den_panzer(void);
void test_sprite_nimmt_die_gueltigen_beispiele_an(void);
void test_sprite_weist_die_ungueltigen_beispiele_ab(void);
void test_sprite_prueft_die_schluesselbilder(void);
void test_sprite_grenzen_und_fehler_lassen_die_ausgabe_stehen(void);
void test_sprite_atlanten_je_animation_und_richtung(void);
void test_sprite_aufbau_und_abbau_sind_freiwillig(void);
void test_sprite_schluessel_und_pfad(void);
void test_sprite_bilder_einer_folge(void);

void test_tile_liest_das_hohe_gras(void);
void test_tile_nimmt_die_gueltigen_beispiele_an(void);
void test_tile_weist_die_ungueltigen_beispiele_ab(void);
void test_tile_grenzen_und_fehler_lassen_die_ausgabe_stehen(void);
void test_tile_doppelte_dekoration_gilt_die_letzte(void);
void test_tile_pfad(void);

void test_effect_liest_explosion_2(void);
void test_effect_nimmt_die_gueltigen_beispiele_an(void);
void test_effect_weist_die_ungueltigen_beispiele_ab(void);
void test_effect_grenzen_und_fehler_lassen_die_ausgabe_stehen(void);
void test_effect_schluessel_und_pfad(void);

void test_animation_faehrt_nur_waehrend_einer_fahrt(void);
void test_animation_auf_der_stelle_faehrt_nicht(void);
void test_animation_feuert_waehrend_des_haltens(void);

void test_reach_zaehlt_schritte_und_kosten_zusammen(void);
void test_reach_meidet_besetzte_unbegehbare_unbekannte_und_eigene_felder(void);
void test_reach_weg_zum_feld_ist_der_guenstigste(void);
void test_reach_weg_zum_feld_passt_in_die_schritte(void);
void test_reach_ziehen_darf_nur_eigene_einheit_am_eigenen_zug(void);

void test_attack_waffe_mit_vorbereitung_zaehlt_erst_vorbereitet(void);
void test_attack_ziel_nennt_den_grund(void);
void test_attack_angreifen_darf_nur_eigene_einheit_am_eigenen_zug(void);
void test_attack_einheit_als_ziel_braucht_eine_einheit(void);

void test_deploy_ziel_nennt_den_grund(void);
void test_deploy_nur_am_eigenen_zug_mit_reserve(void);
void test_deploy_mitte_der_aufstellzone(void);

void test_home_edge_folgt_der_aufstellzone(void);

void test_world_aufstellzone_meldet_nur_aenderungen(void);

void test_correlation_id_hat_32_hexzeichen_in_kleinbuchstaben(void);
void test_correlation_id_ist_jedes_mal_neu(void);

void test_button_klick(void);
void test_button_hinausziehen_bricht_den_druck_ab(void);
void test_button_druecken_ausserhalb_klickt_nicht(void);
void test_button_gesperrt_nimmt_nichts_an_und_merkt_sich_die_maus(void);
void test_button_trifft_seinen_kreis(void);

void setUp(void) {}
void tearDown(void) {}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_sprite_liest_den_panzer);
    RUN_TEST(test_sprite_nimmt_die_gueltigen_beispiele_an);
    RUN_TEST(test_sprite_weist_die_ungueltigen_beispiele_ab);
    RUN_TEST(test_sprite_prueft_die_schluesselbilder);
    RUN_TEST(test_sprite_grenzen_und_fehler_lassen_die_ausgabe_stehen);
    RUN_TEST(test_sprite_atlanten_je_animation_und_richtung);
    RUN_TEST(test_sprite_aufbau_und_abbau_sind_freiwillig);
    RUN_TEST(test_sprite_schluessel_und_pfad);
    RUN_TEST(test_sprite_bilder_einer_folge);

    RUN_TEST(test_tile_liest_das_hohe_gras);
    RUN_TEST(test_tile_nimmt_die_gueltigen_beispiele_an);
    RUN_TEST(test_tile_weist_die_ungueltigen_beispiele_ab);
    RUN_TEST(test_tile_grenzen_und_fehler_lassen_die_ausgabe_stehen);
    RUN_TEST(test_tile_doppelte_dekoration_gilt_die_letzte);
    RUN_TEST(test_tile_pfad);

    RUN_TEST(test_effect_liest_explosion_2);
    RUN_TEST(test_effect_nimmt_die_gueltigen_beispiele_an);
    RUN_TEST(test_effect_weist_die_ungueltigen_beispiele_ab);
    RUN_TEST(test_effect_grenzen_und_fehler_lassen_die_ausgabe_stehen);
    RUN_TEST(test_effect_schluessel_und_pfad);

    RUN_TEST(test_animation_faehrt_nur_waehrend_einer_fahrt);
    RUN_TEST(test_animation_auf_der_stelle_faehrt_nicht);
    RUN_TEST(test_animation_feuert_waehrend_des_haltens);

    RUN_TEST(test_reach_zaehlt_schritte_und_kosten_zusammen);
    RUN_TEST(test_reach_meidet_besetzte_unbegehbare_unbekannte_und_eigene_felder);
    RUN_TEST(test_reach_weg_zum_feld_ist_der_guenstigste);
    RUN_TEST(test_reach_weg_zum_feld_passt_in_die_schritte);
    RUN_TEST(test_reach_ziehen_darf_nur_eigene_einheit_am_eigenen_zug);

    RUN_TEST(test_attack_waffe_mit_vorbereitung_zaehlt_erst_vorbereitet);
    RUN_TEST(test_attack_ziel_nennt_den_grund);
    RUN_TEST(test_attack_angreifen_darf_nur_eigene_einheit_am_eigenen_zug);
    RUN_TEST(test_attack_einheit_als_ziel_braucht_eine_einheit);

    RUN_TEST(test_deploy_ziel_nennt_den_grund);
    RUN_TEST(test_deploy_nur_am_eigenen_zug_mit_reserve);
    RUN_TEST(test_deploy_mitte_der_aufstellzone);

    RUN_TEST(test_home_edge_folgt_der_aufstellzone);

    RUN_TEST(test_world_aufstellzone_meldet_nur_aenderungen);

    RUN_TEST(test_correlation_id_hat_32_hexzeichen_in_kleinbuchstaben);
    RUN_TEST(test_correlation_id_ist_jedes_mal_neu);

    RUN_TEST(test_button_klick);
    RUN_TEST(test_button_hinausziehen_bricht_den_druck_ab);
    RUN_TEST(test_button_druecken_ausserhalb_klickt_nicht);
    RUN_TEST(test_button_gesperrt_nimmt_nichts_an_und_merkt_sich_die_maus);
    RUN_TEST(test_button_trifft_seinen_kreis);
    return UNITY_END();
}
