#include <unity.h>
#include <radish/view/state/button.h>

///
/// Ein freier Knopf um (100, 50) mit Radius 10, die Maus noch nicht ueber ihm.
///
static RAD_Button_t* RAD_TestButton(void)
{
    RAD_Button_t *button = RAD_CreateButton(100.0f, 50.0f, 10.0f);
    TEST_ASSERT_NOT_NULL(button);
    TEST_ASSERT_EQUAL_INT(RAD_BUTTON_STATE_NORMAL, RAD_ButtonState(button));
    return button;
}

void test_button_klick(void)
{
    RAD_Button_t *button = RAD_TestButton();

    RAD_ButtonOnMouseIn(button);
    TEST_ASSERT_EQUAL_INT(RAD_BUTTON_STATE_HOVERED, RAD_ButtonState(button));
    RAD_ButtonOnButtonDown(button);
    TEST_ASSERT_EQUAL_INT(RAD_BUTTON_STATE_PRESSED, RAD_ButtonState(button));
    RAD_ButtonOnButtonUp(button);
    TEST_ASSERT_EQUAL_INT(RAD_BUTTON_STATE_CLICKED, RAD_ButtonState(button));

    RAD_ButtonOnButtonDown(button);
    TEST_ASSERT_EQUAL_INT_MESSAGE(RAD_BUTTON_STATE_PRESSED, RAD_ButtonState(button), "nach dem Klick steht die Maus noch ueber ihm");
    RAD_ButtonOnButtonUp(button);
    RAD_ButtonOnMouseOut(button);
    TEST_ASSERT_EQUAL_INT_MESSAGE(RAD_BUTTON_STATE_NORMAL, RAD_ButtonState(button), "der Klick gilt nur bis zum naechsten Ereignis");

    RAD_DestroyButton(&button);
    TEST_ASSERT_NULL(button);
}

void test_button_hinausziehen_bricht_den_druck_ab(void)
{
    RAD_Button_t *button = RAD_TestButton();

    RAD_ButtonOnMouseIn(button);
    RAD_ButtonOnButtonDown(button);
    RAD_ButtonOnMouseOut(button);
    TEST_ASSERT_EQUAL_INT(RAD_BUTTON_STATE_NORMAL, RAD_ButtonState(button));
    RAD_ButtonOnMouseIn(button);
    TEST_ASSERT_EQUAL_INT(RAD_BUTTON_STATE_HOVERED, RAD_ButtonState(button));
    RAD_ButtonOnButtonUp(button);
    TEST_ASSERT_EQUAL_INT_MESSAGE(RAD_BUTTON_STATE_HOVERED, RAD_ButtonState(button), "zurueckgezogen und losgelassen: kein Klick");

    RAD_DestroyButton(&button);
}

void test_button_druecken_ausserhalb_klickt_nicht(void)
{
    RAD_Button_t *button = RAD_TestButton();

    RAD_ButtonOnButtonDown(button);
    TEST_ASSERT_EQUAL_INT(RAD_BUTTON_STATE_NORMAL, RAD_ButtonState(button));
    RAD_ButtonOnMouseIn(button);
    TEST_ASSERT_EQUAL_INT(RAD_BUTTON_STATE_HOVERED, RAD_ButtonState(button));
    RAD_ButtonOnButtonUp(button);
    TEST_ASSERT_EQUAL_INT(RAD_BUTTON_STATE_HOVERED, RAD_ButtonState(button));

    RAD_DestroyButton(&button);
}

void test_button_gesperrt_nimmt_nichts_an_und_merkt_sich_die_maus(void)
{
    RAD_Button_t *button = RAD_TestButton();

    RAD_ButtonOnMouseIn(button);
    RAD_ButtonOnButtonDown(button);
    RAD_ButtonSetEnabled(button, false);
    TEST_ASSERT_EQUAL_INT(RAD_BUTTON_STATE_DISABLED, RAD_ButtonState(button));
    RAD_ButtonOnButtonUp(button);
    RAD_ButtonOnButtonDown(button);
    TEST_ASSERT_EQUAL_INT(RAD_BUTTON_STATE_DISABLED, RAD_ButtonState(button));

    RAD_ButtonSetEnabled(button, true);
    TEST_ASSERT_EQUAL_INT_MESSAGE(RAD_BUTTON_STATE_HOVERED, RAD_ButtonState(button), "der Druck ist verfallen, die Maus steht noch ueber ihm");

    RAD_ButtonSetEnabled(button, false);
    RAD_ButtonOnMouseOut(button);
    RAD_ButtonSetEnabled(button, true);
    TEST_ASSERT_EQUAL_INT_MESSAGE(RAD_BUTTON_STATE_NORMAL, RAD_ButtonState(button), "gesperrt hinausgegangen");

    RAD_ButtonOnMouseIn(button);
    RAD_ButtonSetEnabled(button, true);
    TEST_ASSERT_EQUAL_INT_MESSAGE(RAD_BUTTON_STATE_HOVERED, RAD_ButtonState(button), "schon frei: nichts aendert sich");

    RAD_DestroyButton(&button);
}

void test_button_trifft_seinen_kreis(void)
{
    RAD_Button_t *button = RAD_TestButton();

    TEST_ASSERT_TRUE_MESSAGE(RAD_ButtonContains(button, 100, 50), "Mitte");
    TEST_ASSERT_TRUE_MESSAGE(RAD_ButtonContains(button, 110, 50), "Rand");
    TEST_ASSERT_FALSE_MESSAGE(RAD_ButtonContains(button, 108, 58), "Ecke des umgebenden Quadrats");
    TEST_ASSERT_FALSE(RAD_ButtonContains(button, 111, 50));

    RAD_ButtonSetEnabled(button, false);
    TEST_ASSERT_TRUE_MESSAGE(RAD_ButtonContains(button, 100, 50), "auch gesperrt");

    RAD_ButtonSetCenter(button, 20.0f, 30.0f);
    TEST_ASSERT_TRUE(RAD_ButtonContains(button, 20, 30));
    TEST_ASSERT_FALSE(RAD_ButtonContains(button, 100, 50));
    TEST_ASSERT_EQUAL_INT_MESSAGE(RAD_BUTTON_STATE_DISABLED, RAD_ButtonState(button), "Verschieben laesst den Zustand");

    RAD_DestroyButton(&button);
}
