#pragma once
void light_remote_listening(); // the next listening is visible also with the light off or at night
// While the button is held: releasing it now changes mute; or seconds to the factory reset, 0 = none in sight.
void light_button_held(bool mute_ready, int reset_seconds);
void light_mute_refusal(); // listening requested while muted: red flashes
