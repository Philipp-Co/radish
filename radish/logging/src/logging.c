#include <radish/logging/logging.h>

#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <strings.h>
#include <time.h>
#include <unistd.h>

///
/// @file logging.c
/// @brief Umsetzung von logging.h.
///
/// Die Datei ist ein Dateideskriptor und kein FILE: geschrieben wird mit einem
/// einzigen write je Zeile, ohne den Puffer von stdio dazwischen, der eine lange
/// Zeile in mehrere Teile zerlegen koennte (logging.h, "Ein Schreibvorgang je
/// Zeile"). Ohne eigene Datei geht es an STDOUT_FILENO; davor wird stdout
/// geleert, damit eine Zeile, die noch per printf im Puffer liegt, nicht hinter
/// der des Logs ankommt.
///
/// Geoeffnet wird mit O_CLOEXEC: das Programm, das das Spielende meldet
/// (interface/game_report.h), soll die Datei nicht erben.
///

///
/// @brief Wie lang der Name eines Moduls in der Zeile hoechstens wird, ohne die
///        abschliessende Null. Ein laengerer wird gekuerzt.
///
#define RAD_LOG_NAME_LENGTH 63

///
/// @brief Wie lang der Name der Instanz hoechstens wird, ohne die abschliessende
///        Null. Ein laengerer wird gekuerzt.
///
#define RAD_LOG_INSTANCE_LENGTH 63

///
/// @brief Was in einem Feld steht, das keinen Wert hat (logging.h, "Kein Feld faellt weg").
///
#define RAD_LOG_EMPTY_FIELD "-"

///
/// @brief Unter diesem Namen meldet das Log sich selbst, etwa eine unbekannte Stufe.
///
#define RAD_LOG_OWN_NAME "logging"

///
/// @brief Womit ein abgeschnittener Text endet (#RAD_LOG_LINE_LENGTH).
///
#define RAD_LOG_TRUNCATION_MARK "..."

///
/// @brief Platz fuer den Zeitstempel samt Null: "2026-12-10T14:03:12.345Z" sind
///        24 Zeichen.
///
#define RAD_LOG_TIMESTAMP_SIZE 32

///
/// @brief Die Rechte einer neu angelegten Datei: lesen fuer alle, schreiben nur
///        fuer den Server.
///
#define RAD_LOG_FILE_MODE 0644

///
/// @brief Wie wichtig eine Meldung ist, aufsteigend (logging.h, "Stufen").
///
typedef enum
{
    RAD_LOG_LEVEL_DEBUG = 0, ///< Jede Nachricht, jedes Ereignis.
    RAD_LOG_LEVEL_INFO,      ///< Start, Ende, Spielstart, Spieler verbunden, Spielende.
    RAD_LOG_LEVEL_WARNING,   ///< Etwas ging nicht, der Server laeuft weiter.
    RAD_LOG_LEVEL_ERROR      ///< Der Server kann nicht weiter oder steht ohne Spiel da.
} RAD_LogLevel_t;

///
/// @brief Der Zustand des Logs, einer je Prozess (logging.h, "Ein Log je Prozess").
///
/// Der Name gehoert nicht dazu: ihn bringt jeder Aufruf selbst mit.
///
typedef struct
{
    /// Das Feld instanz aus RAD_LogInitialize() -- im Server der Zucchini-Name.
    /// Schon bereinigt (copy_field()). Leer: #RAD_LOG_EMPTY_FIELD.
    char instance[RAD_LOG_INSTANCE_LENGTH + 1];

    /// Das Feld correlation-id aus RAD_LogSetCorrelationId(). Schon bereinigt.
    /// Leer: #RAD_LOG_EMPTY_FIELD.
    char correlation_id[RAD_LOG_CORRELATION_ID_LENGTH + 1];

    /// Meldungen unter dieser Stufe fallen weg.
    RAD_LogLevel_t threshold;

    /// Die Datei aus RAD_LogInitialize(). -1: keine offen, es geht nach stdout.
    int file;
} RAD_LogSettings_t;

///
/// @brief Der Zustand, bis RAD_LogInitialize() etwas anderes sagt: stdout,
///        Schwelle INFO, ohne Instanz und Correlation-Id.
///
static RAD_LogSettings_t settings = {
    .instance = "",
    .correlation_id = "",
    .threshold = RAD_LOG_LEVEL_INFO,
    .file = -1
};

///
/// @brief Liest eine Stufe aus Text, wie sie in RADISH_LOG_LEVEL steht.
///
/// Erkannt werden "debug", "info", "warning" und "error", gross oder klein
/// geschrieben.
///
/// @param[in]  text Der Text, darf NULL sein.
/// @param[out] out  Die erkannte Stufe. Bleibt unangetastet, wenn keine erkannt wird.
///
/// @return true, wenn eine Stufe erkannt wurde; false bei allem anderen, auch bei NULL.
///
static bool level_from_text(const char *text, RAD_LogLevel_t *out)
{
    static const struct
    {
        const char *text;
        RAD_LogLevel_t level;
    } levels[] = {
        { "debug", RAD_LOG_LEVEL_DEBUG },
        { "info", RAD_LOG_LEVEL_INFO },
        { "warning", RAD_LOG_LEVEL_WARNING },
        { "error", RAD_LOG_LEVEL_ERROR }
    };

    if(text == NULL)
    {
        return false;
    }
    for(size_t i = 0; i < sizeof(levels) / sizeof(levels[0]); i++)
    {
        if(strcasecmp(text, levels[i].text) == 0)
        {
            *out = levels[i].level;
            return true;
        }
    }
    return false;
}

///
/// @brief Der Name der Stufe, wie er in der Zeile steht.
///
/// @param[in] level Die Stufe.
///
/// @return "DEBUG  ", "INFO   ", "WARNING" oder "ERROR  " -- auf sieben Zeichen
///         aufgefuellt (logging.h, "Die Felder"). Immer ein gueltiger Zeiger,
///         auch bei einem Wert ausserhalb der Aufzaehlung.
///
static const char *level_text(RAD_LogLevel_t level)
{
    switch(level)
    {
        case RAD_LOG_LEVEL_DEBUG:   return "DEBUG  ";
        case RAD_LOG_LEVEL_INFO:    return "INFO   ";
        case RAD_LOG_LEVEL_WARNING: return "WARNING";
        case RAD_LOG_LEVEL_ERROR:   return "ERROR  ";
    }
    return "?      ";
}

///
/// @brief Kopiert einen Feldwert und bereinigt ihn dabei.
///
/// Ein "]" oder ein Zeilenumbruch wird zu "_" (logging.h, "Kein Feld faellt
/// weg"); was nicht passt, wird abgeschnitten.
///
/// @param[out] out  Das Ziel, danach immer mit Null abgeschlossen.
/// @param[in]  size Die Groesse von @p out samt Null, mindestens 1.
/// @param[in]  in   Der Wert. NULL zaehlt wie leer.
///
static void copy_field(char *out, size_t size, const char *in)
{
    size_t i = 0;
    for(; (in != NULL) && (in[i] != '\0') && (i + 1 < size); i++)
    {
        const bool breaks_field = (in[i] == ']') || (in[i] == '\n') || (in[i] == '\r');
        out[i] = breaks_field ? '_' : in[i];
    }
    out[i] = '\0';
}

///
/// @brief Was fuer einen Feldwert in der Zeile steht.
///
/// @param[in] value Der Wert, schon bereinigt.
///
/// @return @p value, oder #RAD_LOG_EMPTY_FIELD, wenn er leer ist.
///
static const char *field_or_empty(const char *value)
{
    return (value[0] == '\0') ? RAD_LOG_EMPTY_FIELD : value;
}

///
/// @brief Schreibt den Zeitstempel der Zeile: jetzt, in UTC, mit Millisekunden.
///
/// @param[out] out  Das Ziel.
/// @param[in]  size Die Groesse von @p out, mindestens #RAD_LOG_TIMESTAMP_SIZE.
///
static void format_timestamp(char *out, size_t size)
{
    struct timespec now;
    clock_gettime(CLOCK_REALTIME, &now);

    struct tm utc;
    gmtime_r(&now.tv_sec, &utc);

    const size_t length = strftime(out, size, "%Y-%m-%dT%H:%M:%S", &utc);
    snprintf(out + length, size - length, ".%03ldZ", (long)(now.tv_nsec / 1000000L));
}

///
/// @brief Macht aus jedem Zeilenumbruch im Text ein Leerzeichen.
///
/// @param[in,out] text   Der Text.
/// @param[in]     length Wie viele Zeichen davon.
///
static void flatten_text(char *text, size_t length)
{
    for(size_t i = 0; i < length; i++)
    {
        if((text[i] == '\n') || (text[i] == '\r'))
        {
            text[i] = ' ';
        }
    }
}

///
/// @brief Schreibt eine fertige Zeile an das Ziel des Logs.
///
/// Ein write fuer die ganze Zeile. Nur wenn das Betriebssystem weniger nimmt oder
/// ein Signal dazwischenkommt, folgt der Rest -- verloren geht dann nichts, nur
/// steht die Zeile womoeglich nicht mehr am Stueck.
///
/// @param[in] line   Die Zeile samt Zeilenumbruch.
/// @param[in] length Ihre Laenge in Bytes.
///
static void write_line(const char *line, size_t length)
{
    int target = settings.file;
    if(target < 0)
    {
        fflush(stdout);
        target = STDOUT_FILENO;
    }

    size_t written = 0;
    while(written < length)
    {
        const ssize_t result = write(target, line + written, length - written);
        if((result < 0) && (errno == EINTR))
        {
            continue;
        }
        if(result <= 0)
        {
            // Wohin sollte das Log melden, dass es nicht schreiben kann?
            return;
        }
        written += (size_t)result;
    }
}

///
/// @brief Schreibt eine Zeile mit dieser Stufe, die Argumente als va_list.
///
/// Der einzige Weg in die Datei bzw. nach stdout: baut Kopf und Text zu einer
/// Zeile und schreibt sie auf einmal (logging.h). errno bleibt, wie es war --
/// ein Aufrufer, der nach einem Fehler erst loggt und dann errno liest, soll noch
/// den Grund finden.
///
/// @param[in] level     Die Stufe der Meldung.
/// @param[in] name      Das Modul, das meldet. NULL oder leer: #RAD_LOG_EMPTY_FIELD.
/// @param[in] format    Der Text wie bei printf, ohne "\n" am Ende.
/// @param[in] arguments Die Argumente zu @p format.
///
__attribute__((format(printf, 3, 0)))
static void log_line_v(RAD_LogLevel_t level, const char *name, const char *format, va_list arguments)
{
    if(level < settings.threshold)
    {
        return;
    }
    const int saved_errno = errno;

    char timestamp[RAD_LOG_TIMESTAMP_SIZE];
    format_timestamp(timestamp, sizeof(timestamp));
    char module[RAD_LOG_NAME_LENGTH + 1];
    copy_field(module, sizeof(module), name);

    // Platz fuer den Text ohne den Zeilenumbruch, der zur Laenge zaehlt, plus
    // eins fuer die Null, die snprintf immer setzt.
    char line[RAD_LOG_LINE_LENGTH + 1];
    const size_t content_size = RAD_LOG_LINE_LENGTH;

    const int head = snprintf(line, content_size, "[%s][%s][%s][%s][%s]: ",
                              timestamp,
                              level_text(level),
                              field_or_empty(settings.correlation_id),
                              field_or_empty(settings.instance),
                              field_or_empty(module));
    // Der Kopf ist hoechstens rund 200 Zeichen lang und passt immer.
    const size_t head_length = (head > 0) ? (size_t)head : 0;

    const int text = vsnprintf(line + head_length, content_size - head_length, format, arguments);
    size_t length = head_length + ((text > 0) ? (size_t)text : 0);
    if(length > content_size - 1)
    {
        length = content_size - 1;
        const size_t mark_length = strlen(RAD_LOG_TRUNCATION_MARK);
        memcpy(line + length - mark_length, RAD_LOG_TRUNCATION_MARK, mark_length);
    }
    flatten_text(line + head_length, length - head_length);
    line[length++] = '\n';

    write_line(line, length);
    errno = saved_errno;
}

///
/// @brief Wie log_line_v(), mit den Argumenten wie bei printf.
///
/// @param[in] level  Die Stufe der Meldung.
/// @param[in] name   Das Modul, das meldet. NULL oder leer: #RAD_LOG_EMPTY_FIELD.
/// @param[in] format Der Text wie bei printf, ohne "\n" am Ende.
/// @param[in] ...    Die Argumente zu @p format.
///
__attribute__((format(printf, 3, 4)))
static void log_line(RAD_LogLevel_t level, const char *name, const char *format, ...)
{
    va_list arguments;
    va_start(arguments, format);
    log_line_v(level, name, format, arguments);
    va_end(arguments);
}

bool RAD_LogInitialize(const char *path, const char *instance, const char *level)
{
    RAD_LogClose();
    copy_field(settings.instance, sizeof(settings.instance), instance);

    const bool level_given = (level != NULL) && (level[0] != '\0');
    settings.threshold = RAD_LOG_LEVEL_INFO;
    const bool level_known = level_from_text(level, &settings.threshold);

    bool opened = true;
    int open_errno = 0;
    if(path != NULL)
    {
        settings.file = open(path, O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, RAD_LOG_FILE_MODE);
        opened = (settings.file >= 0);
        open_errno = errno;
    }

    if(level_given && !level_known)
    {
        log_line(RAD_LOG_LEVEL_WARNING, RAD_LOG_OWN_NAME, "Unbekannte Stufe '%s' -- es gilt INFO.", level);
    }
    if(!opened)
    {
        errno = open_errno;
    }
    return opened;
}

void RAD_LogClose(void)
{
    if(settings.file >= 0)
    {
        close(settings.file);
        settings.file = -1;
    }
}

void RAD_LogSetCorrelationId(const char *id)
{
    copy_field(settings.correlation_id, sizeof(settings.correlation_id), id);
}

void RAD_LogClearCorrelationId(void)
{
    settings.correlation_id[0] = '\0';
}

const char *RAD_LogCorrelationId(void)
{
    return settings.correlation_id;
}

void RAD_LogDebug(const char *name, const char *format, ...)
{
    va_list arguments;
    va_start(arguments, format);
    log_line_v(RAD_LOG_LEVEL_DEBUG, name, format, arguments);
    va_end(arguments);
}

void RAD_LogInfo(const char *name, const char *format, ...)
{
    va_list arguments;
    va_start(arguments, format);
    log_line_v(RAD_LOG_LEVEL_INFO, name, format, arguments);
    va_end(arguments);
}

void RAD_LogWarning(const char *name, const char *format, ...)
{
    va_list arguments;
    va_start(arguments, format);
    log_line_v(RAD_LOG_LEVEL_WARNING, name, format, arguments);
    va_end(arguments);
}

void RAD_LogError(const char *name, const char *format, ...)
{
    va_list arguments;
    va_start(arguments, format);
    log_line_v(RAD_LOG_LEVEL_ERROR, name, format, arguments);
    va_end(arguments);
}
