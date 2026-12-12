# Die Tests von radish_logging: ein Programm, gegen die Bibliothek gelinkt. Jeder
# Test schreibt in eine eigene Datei unter /tmp und liest sie danach
# (test_logging.c).
add_executable(test_logging
    main.c
    test_logging.c
)
target_link_libraries(test_logging PRIVATE radish_logging unity::framework)

add_test(NAME logging COMMAND test_logging)
