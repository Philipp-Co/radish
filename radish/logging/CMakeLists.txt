# radish_logging -- das Log von radish als eigene Bibliothek: eine Zeile je
# Meldung, ein write je Zeile (include/radish/logging/logging.h).
#
# Es benutzen sie der Server (game-server-core) und die Spielbibliothek
# (radish_game). Sie haengt an nichts als libc und POSIX und wird deshalb vor
# beiden gebaut, in der Wurzel vor der Verzweigung Host/Wasm: radish_game wird
# auch unter Emscripten konfiguriert, und dann muss es dieses Ziel geben.
add_library(radish_logging STATIC
    src/logging.c
)

# PUBLIC: wer radish_logging linkt, bindet den Header als
#
#     #include <radish/logging/logging.h>
#
# ein, wie radish_game mit <radish/game/...>. Privates gibt es nicht -- Zustand,
# Stufen und Hilfsfunktionen stehen static in src/logging.c.
target_include_directories(radish_logging
    PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include
)
