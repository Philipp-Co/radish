#include <unity.h>

#include <radish/logging/logging.h>

///
/// Die Tests der Bibliothek radish_logging. Wie in game/test: die Prototypen und
/// RUN_TEST stehen hier von Hand, Unity laeuft ohne den Ruby-Generator.
///
/// tearDown stellt das Log nach jedem Test auf seinen Anfang zurueck -- stdout,
/// Schwelle INFO, ohne Correlation-Id --, damit kein Test vom vorigen erbt. Das
/// Log hat seinen Zustand im Modul (radish/logging/logging.h).
///

void test_log_schreibt_kopf_und_text(void);
void test_log_jede_stufe_hat_ihren_namen(void);
void test_log_unter_der_schwelle_faellt_weg(void);
void test_log_ohne_stufe_gilt_info(void);
void test_log_unbekannte_stufe_gilt_info_und_wird_gemeldet(void);
void test_log_correlation_id_gilt_bis_sie_geloescht_wird(void);
void test_log_zu_lange_correlation_id_wird_gekuerzt(void);
void test_log_correlation_id_laesst_sich_abfragen(void);
void test_log_leere_felder_zeigen_einen_strich(void);
void test_log_klammer_und_umbruch_zerlegen_die_zeile_nicht(void);
void test_log_zu_lange_zeile_wird_gekuerzt_und_markiert(void);
void test_log_haengt_an_die_datei_an(void);
void test_log_nach_dem_schliessen_landet_nichts_mehr_in_der_datei(void);
void test_log_nicht_zu_oeffnende_datei_liefert_false_und_errno(void);
void test_log_laesst_errno_stehen(void);


void setUp(void) {}

void tearDown(void)
{
    RAD_LogClearCorrelationId();
    RAD_LogInitialize(NULL, NULL, NULL);
}

int main(void)
{
    UNITY_BEGIN();

    RUN_TEST(test_log_schreibt_kopf_und_text);
    RUN_TEST(test_log_jede_stufe_hat_ihren_namen);
    RUN_TEST(test_log_unter_der_schwelle_faellt_weg);
    RUN_TEST(test_log_ohne_stufe_gilt_info);
    RUN_TEST(test_log_unbekannte_stufe_gilt_info_und_wird_gemeldet);
    RUN_TEST(test_log_correlation_id_gilt_bis_sie_geloescht_wird);
    RUN_TEST(test_log_zu_lange_correlation_id_wird_gekuerzt);
    RUN_TEST(test_log_correlation_id_laesst_sich_abfragen);
    RUN_TEST(test_log_leere_felder_zeigen_einen_strich);
    RUN_TEST(test_log_klammer_und_umbruch_zerlegen_die_zeile_nicht);
    RUN_TEST(test_log_zu_lange_zeile_wird_gekuerzt_und_markiert);
    RUN_TEST(test_log_haengt_an_die_datei_an);
    RUN_TEST(test_log_nach_dem_schliessen_landet_nichts_mehr_in_der_datei);
    RUN_TEST(test_log_nicht_zu_oeffnende_datei_liefert_false_und_errno);
    RUN_TEST(test_log_laesst_errno_stehen);

    return UNITY_END();
}
