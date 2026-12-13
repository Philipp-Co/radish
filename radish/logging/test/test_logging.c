#include <unity.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include <radish/logging/logging.h>

///
/// Das Log (radish/logging/logging.h): Format der Zeile, Schwelle, Correlation-Id,
/// bereinigte Felder, Kuerzen und die Datei selbst. Jeder Test schreibt in eine
/// eigene Datei unter /tmp und liest sie danach; tearDown (main.c) stellt das Log
/// wieder auf stdout ohne Correlation-Id.
///

/// Wie lang der Zeitstempel vorne ist: "2026-12-10T14:03:12.345Z".
#define ZEITSTEMPEL_LAENGE 24

/// Groesser als jede Datei, die ein Test schreibt.
#define INHALT_GROESSE 4096

///
/// Legt eine leere Datei an und gibt ihren Pfad zurueck.
///
static void neue_datei(char pfad[64])
{
    strcpy(pfad, "/tmp/radish_log_XXXXXX");
    const int fd = mkstemp(pfad);
    TEST_ASSERT_NOT_EQUAL(-1, fd);
    close(fd);
}

///
/// Schliesst das Log, liest die Datei ganz und loescht sie.
///
static void lies_und_loesche(const char *pfad, char *inhalt, size_t groesse)
{
    RAD_LogClose();
    FILE *datei = fopen(pfad, "r");
    TEST_ASSERT_NOT_NULL(datei);
    const size_t n = fread(inhalt, 1, groesse - 1, datei);
    inhalt[n] = '\0';
    fclose(datei);
    unlink(pfad);
}

///
/// Prueft den Zeitstempel einer Zeile und liefert, was danach kommt -- der Rest
/// ist fest und laesst sich als Ganzes vergleichen.
///
static const char *ohne_zeitstempel(const char *zeile)
{
    TEST_ASSERT_EQUAL_CHAR('[', zeile[0]);
    TEST_ASSERT_EQUAL_CHAR('-', zeile[5]);
    TEST_ASSERT_EQUAL_CHAR('-', zeile[8]);
    TEST_ASSERT_EQUAL_CHAR('T', zeile[11]);
    TEST_ASSERT_EQUAL_CHAR(':', zeile[14]);
    TEST_ASSERT_EQUAL_CHAR(':', zeile[17]);
    TEST_ASSERT_EQUAL_CHAR('.', zeile[20]);
    TEST_ASSERT_EQUAL_CHAR('Z', zeile[ZEITSTEMPEL_LAENGE]);
    TEST_ASSERT_EQUAL_CHAR(']', zeile[ZEITSTEMPEL_LAENGE + 1]);
    return zeile + ZEITSTEMPEL_LAENGE + 2;
}

///
/// Zeile "nummer" (ab 0) samt Zeilenumbruch, ohne den Zeitstempel davor, dessen
/// Form dabei geprueft wird. "" wenn es die Zeile nicht gibt. Der Puffer gehoert
/// der Funktion und gilt bis zum naechsten Aufruf.
///
static const char *zeile(const char *inhalt, int nummer)
{
    static char kopie[INHALT_GROESSE];
    const char *anfang = inhalt;
    for(int i = 0; (i < nummer) && (anfang != NULL); i++)
    {
        anfang = strchr(anfang, '\n');
        anfang = (anfang != NULL) ? anfang + 1 : NULL;
    }
    if((anfang == NULL) || (anfang[0] == '\0'))
    {
        return "";
    }
    const char *ende = strchr(anfang, '\n');
    const size_t laenge = (ende != NULL) ? (size_t)(ende - anfang) + 1 : strlen(anfang);
    memcpy(kopie, anfang, laenge);
    kopie[laenge] = '\0';
    return ohne_zeitstempel(kopie);
}

void test_log_schreibt_kopf_und_text(void)
{
    char pfad[64];
    neue_datei(pfad);
    TEST_ASSERT_TRUE(RAD_LogInitialize(pfad, "game-instance-1", "info"));

    RAD_LogInfo("control/execute", "Kommando %d von %s", 42, "aB3x");

    char inhalt[INHALT_GROESSE];
    lies_und_loesche(pfad, inhalt, sizeof(inhalt));
    TEST_ASSERT_EQUAL_STRING("[INFO   ][-][game-instance-1][control/execute]: Kommando 42 von aB3x\n",
                             zeile(inhalt, 0));
}

void test_log_jede_stufe_hat_ihren_namen(void)
{
    char pfad[64];
    neue_datei(pfad);
    TEST_ASSERT_TRUE(RAD_LogInitialize(pfad, "i", "debug"));

    RAD_LogDebug("m", "d");
    RAD_LogInfo("m", "i");
    RAD_LogWarning("m", "w");
    RAD_LogError("m", "e");

    char inhalt[INHALT_GROESSE];
    lies_und_loesche(pfad, inhalt, sizeof(inhalt));
    TEST_ASSERT_EQUAL_STRING("[DEBUG  ][-][i][m]: d\n", zeile(inhalt, 0));
    TEST_ASSERT_EQUAL_STRING("[INFO   ][-][i][m]: i\n", zeile(inhalt, 1));
    TEST_ASSERT_EQUAL_STRING("[WARNING][-][i][m]: w\n", zeile(inhalt, 2));
    TEST_ASSERT_EQUAL_STRING("[ERROR  ][-][i][m]: e\n", zeile(inhalt, 3));
    TEST_ASSERT_EQUAL_STRING("", zeile(inhalt, 4));
}

void test_log_unter_der_schwelle_faellt_weg(void)
{
    char pfad[64];
    neue_datei(pfad);
    TEST_ASSERT_TRUE(RAD_LogInitialize(pfad, "i", "WARNING"));

    RAD_LogDebug("m", "weg");
    RAD_LogInfo("m", "weg");
    RAD_LogWarning("m", "bleibt");
    RAD_LogError("m", "bleibt auch");

    char inhalt[INHALT_GROESSE];
    lies_und_loesche(pfad, inhalt, sizeof(inhalt));
    TEST_ASSERT_EQUAL_STRING("[WARNING][-][i][m]: bleibt\n", zeile(inhalt, 0));
    TEST_ASSERT_EQUAL_STRING("[ERROR  ][-][i][m]: bleibt auch\n", zeile(inhalt, 1));
    TEST_ASSERT_NULL(strstr(inhalt, "weg"));
    TEST_ASSERT_EQUAL_STRING("", zeile(inhalt, 2));
}

void test_log_ohne_stufe_gilt_info(void)
{
    char pfad[64];
    neue_datei(pfad);
    TEST_ASSERT_TRUE(RAD_LogInitialize(pfad, "i", NULL));

    RAD_LogDebug("m", "weg");
    RAD_LogInfo("m", "da");

    char inhalt[INHALT_GROESSE];
    lies_und_loesche(pfad, inhalt, sizeof(inhalt));
    TEST_ASSERT_EQUAL_STRING("[INFO   ][-][i][m]: da\n", zeile(inhalt, 0));
}

void test_log_unbekannte_stufe_gilt_info_und_wird_gemeldet(void)
{
    char pfad[64];
    neue_datei(pfad);
    TEST_ASSERT_TRUE(RAD_LogInitialize(pfad, "i", "laut"));

    RAD_LogDebug("m", "weg");
    RAD_LogInfo("m", "da");

    char inhalt[INHALT_GROESSE];
    lies_und_loesche(pfad, inhalt, sizeof(inhalt));
    TEST_ASSERT_EQUAL_STRING("[WARNING][-][i][logging]: Unbekannte Stufe 'laut' -- es gilt INFO.\n", zeile(inhalt, 0));
    TEST_ASSERT_EQUAL_STRING("[INFO   ][-][i][m]: da\n", zeile(inhalt, 1));
}

void test_log_correlation_id_gilt_bis_sie_geloescht_wird(void)
{
    char pfad[64];
    neue_datei(pfad);
    TEST_ASSERT_TRUE(RAD_LogInitialize(pfad, "i", "info"));

    RAD_LogSetCorrelationId("3f2a9c0e5b7d41e8a6c4f1d2b9e07a53");
    RAD_LogInfo("m", "eins");
    RAD_LogInfo("m", "zwei");
    RAD_LogClearCorrelationId();
    RAD_LogInfo("m", "drei");

    char inhalt[INHALT_GROESSE];
    lies_und_loesche(pfad, inhalt, sizeof(inhalt));
    TEST_ASSERT_EQUAL_STRING("[INFO   ][3f2a9c0e5b7d41e8a6c4f1d2b9e07a53][i][m]: eins\n", zeile(inhalt, 0));
    TEST_ASSERT_EQUAL_STRING("[INFO   ][3f2a9c0e5b7d41e8a6c4f1d2b9e07a53][i][m]: zwei\n", zeile(inhalt, 1));
    TEST_ASSERT_EQUAL_STRING("[INFO   ][-][i][m]: drei\n", zeile(inhalt, 2));
}

void test_log_zu_lange_correlation_id_wird_gekuerzt(void)
{
    char pfad[64];
    neue_datei(pfad);
    TEST_ASSERT_TRUE(RAD_LogInitialize(pfad, "i", "info"));

    RAD_LogSetCorrelationId("0123456789abcdef0123456789abcdefUEBERHANG");
    RAD_LogInfo("m", "x");

    char inhalt[INHALT_GROESSE];
    lies_und_loesche(pfad, inhalt, sizeof(inhalt));
    TEST_ASSERT_EQUAL_STRING("[INFO   ][0123456789abcdef0123456789abcdef][i][m]: x\n", zeile(inhalt, 0));
}

void test_log_correlation_id_laesst_sich_abfragen(void)
{
    RAD_LogClearCorrelationId();
    TEST_ASSERT_EQUAL_STRING_MESSAGE("", RAD_LogCorrelationId(), "ohne Id");

    RAD_LogSetCorrelationId("3f2a9c0e5b7d41e8a6c4f1d2b9e07a53");
    TEST_ASSERT_EQUAL_STRING("3f2a9c0e5b7d41e8a6c4f1d2b9e07a53", RAD_LogCorrelationId());

    RAD_LogSetCorrelationId("0123456789abcdef0123456789abcdefUEBERHANG");
    TEST_ASSERT_EQUAL_STRING_MESSAGE("0123456789abcdef0123456789abcdef", RAD_LogCorrelationId(), "gekuerzt wie im Feld");

    RAD_LogClearCorrelationId();
    TEST_ASSERT_EQUAL_STRING_MESSAGE("", RAD_LogCorrelationId(), "nach dem Loeschen");
}

void test_log_leere_felder_zeigen_einen_strich(void)
{
    char pfad[64];
    neue_datei(pfad);
    TEST_ASSERT_TRUE(RAD_LogInitialize(pfad, NULL, "info"));

    RAD_LogSetCorrelationId("");
    RAD_LogInfo(NULL, "a");
    RAD_LogInfo("", "b");

    char inhalt[INHALT_GROESSE];
    lies_und_loesche(pfad, inhalt, sizeof(inhalt));
    TEST_ASSERT_EQUAL_STRING("[INFO   ][-][-][-]: a\n", zeile(inhalt, 0));
    TEST_ASSERT_EQUAL_STRING("[INFO   ][-][-][-]: b\n", zeile(inhalt, 1));
}

void test_log_klammer_und_umbruch_zerlegen_die_zeile_nicht(void)
{
    char pfad[64];
    neue_datei(pfad);
    TEST_ASSERT_TRUE(RAD_LogInitialize(pfad, "a]b", "info"));

    RAD_LogSetCorrelationId("c]d\ne");
    RAD_LogInfo("x\ny", "eins\nzwei\r\ndrei");

    char inhalt[INHALT_GROESSE];
    lies_und_loesche(pfad, inhalt, sizeof(inhalt));
    TEST_ASSERT_EQUAL_STRING("[INFO   ][c_d_e][a_b][x_y]: eins zwei  drei\n", zeile(inhalt, 0));
}

void test_log_zu_lange_zeile_wird_gekuerzt_und_markiert(void)
{
    char pfad[64];
    neue_datei(pfad);
    TEST_ASSERT_TRUE(RAD_LogInitialize(pfad, "i", "info"));

    char text[2 * RAD_LOG_LINE_LENGTH];
    memset(text, 'x', sizeof(text) - 1);
    text[sizeof(text) - 1] = '\0';
    RAD_LogInfo("m", "%s", text);
    RAD_LogInfo("m", "danach");

    char inhalt[INHALT_GROESSE];
    lies_und_loesche(pfad, inhalt, sizeof(inhalt));
    const char *ende = strchr(inhalt, '\n');
    TEST_ASSERT_NOT_NULL(ende);
    TEST_ASSERT_EQUAL_size_t(RAD_LOG_LINE_LENGTH, (size_t)(ende - inhalt) + 1);
    TEST_ASSERT_EQUAL_STRING_LEN("x...\n", ende - 4, 5);
    TEST_ASSERT_EQUAL_STRING("[INFO   ][-][i][m]: danach\n", zeile(inhalt, 1));
}

void test_log_haengt_an_die_datei_an(void)
{
    char pfad[64];
    neue_datei(pfad);

    TEST_ASSERT_TRUE(RAD_LogInitialize(pfad, "i", "info"));
    RAD_LogInfo("m", "erster Start");
    RAD_LogClose();
    TEST_ASSERT_TRUE(RAD_LogInitialize(pfad, "i", "info"));
    RAD_LogInfo("m", "zweiter Start");

    char inhalt[INHALT_GROESSE];
    lies_und_loesche(pfad, inhalt, sizeof(inhalt));
    TEST_ASSERT_EQUAL_STRING("[INFO   ][-][i][m]: erster Start\n", zeile(inhalt, 0));
    TEST_ASSERT_EQUAL_STRING("[INFO   ][-][i][m]: zweiter Start\n", zeile(inhalt, 1));
}

void test_log_nach_dem_schliessen_landet_nichts_mehr_in_der_datei(void)
{
    char pfad[64];
    neue_datei(pfad);
    TEST_ASSERT_TRUE(RAD_LogInitialize(pfad, "i", "warning"));
    RAD_LogClose();
    RAD_LogClose();

    // Unter der Schwelle: geht nach stdout, und dort auch nicht -- die Ausgabe
    // des Tests bleibt sauber.
    RAD_LogInfo("m", "nicht in der Datei");

    char inhalt[INHALT_GROESSE];
    lies_und_loesche(pfad, inhalt, sizeof(inhalt));
    TEST_ASSERT_EQUAL_STRING("", inhalt);
}

void test_log_nicht_zu_oeffnende_datei_liefert_false_und_errno(void)
{
    errno = 0;
    TEST_ASSERT_FALSE(RAD_LogInitialize("/gibt/es/nicht/radish.log", "i", "error"));
    TEST_ASSERT_EQUAL_INT(ENOENT, errno);
}

void test_log_laesst_errno_stehen(void)
{
    char pfad[64];
    neue_datei(pfad);
    TEST_ASSERT_TRUE(RAD_LogInitialize(pfad, "i", "info"));

    errno = EAGAIN;
    RAD_LogInfo("m", "x");
    TEST_ASSERT_EQUAL_INT(EAGAIN, errno);

    char inhalt[INHALT_GROESSE];
    lies_und_loesche(pfad, inhalt, sizeof(inhalt));
}
