#pragma once
// Optional touch pad on GPIO33, off by default: it behaves like the button, but it cannot factory-reset the board.
void touch_start();
bool touch_pressed();
