#include "trigger_fsm.h"
#include <cassert>
#include <cstdio>

using namespace arachnid;

static Output run_ms(TriggerFSM& fsm, uint32_t& t, uint32_t dur, bool arm, bool hall, float vbat) {
  Output out{};
  for (uint32_t i = 0; i < dur; i++) {
    t++;
    out = fsm.step(t, arm, hall, vbat);
  }
  return out;
}

int main() {
  uint32_t t = 0;
  TriggerFSM fsm;

  // 1. Disarmed refuses double-tap
  auto o = run_ms(fsm, t, 50, false, false, 8.0f);
  assert(o.state == State::DISARMED && !o.mosfet_on);
  run_ms(fsm, t, 60, false, true, 8.0f);
  run_ms(fsm, t, 120, false, false, 8.0f);
  o = run_ms(fsm, t, 60, false, true, 8.0f);
  assert(o.shot_count == 0 && !o.mosfet_on);

  // 2. Armed single tap must NOT fire and resets after window
  o = run_ms(fsm, t, 60, true, false, 8.0f);
  assert(o.state == State::ARMED_IDLE && o.led_green);
  run_ms(fsm, t, 50, true, true, 8.0f);
  assert(fsm.state() == State::WAIT_SECOND_TAP);
  run_ms(fsm, t, 500, true, false, 8.0f);
  assert(fsm.state() == State::ARMED_IDLE && fsm.shot_count() == 0);

  // 3. Magnetic bounce (<40 ms) ignored
  run_ms(fsm, t, 20, true, true, 8.0f);
  run_ms(fsm, t, 30, true, false, 8.0f);
  assert(fsm.state() == State::ARMED_IDLE && fsm.shot_count() == 0);

  // 4. Valid double-tap (gap ~200 ms) fires 40 ms pulse then cooldown
  run_ms(fsm, t, 50, true, true, 8.0f);   // Tap 1 registered
  assert(fsm.state() == State::WAIT_SECOND_TAP);
  run_ms(fsm, t, 100, true, false, 8.0f); // Release gap
  o = run_ms(fsm, t, 45, true, true, 8.0f); // Tap 2 debounces & fires!
  assert(fsm.shot_count() == 1);
  assert(o.state == State::FIRING_PULSE && o.mosfet_on);
  o = run_ms(fsm, t, 45, true, false, 8.0f); // Pulse shuts off -> COOLDOWN
  assert(o.state == State::COOLDOWN && !o.mosfet_on);

  // 5. Attempt fire during cooldown -> blocked!
  run_ms(fsm, t, 50, true, true, 8.0f);
  run_ms(fsm, t, 120, true, false, 8.0f);
  run_ms(fsm, t, 50, true, true, 8.0f);
  assert(fsm.shot_count() == 1);

  // 6. Wait out cooldown -> returns ARMED_IDLE
  run_ms(fsm, t, 1600, true, false, 8.0f);
  assert(fsm.state() == State::ARMED_IDLE);

  // 7. Low battery (<6.8V) triggers lockout and refuses double-tap
  o = run_ms(fsm, t, 20, true, false, 6.5f);
  assert(o.state == State::FAULT_LOW_BATT && !o.mosfet_on);
  run_ms(fsm, t, 50, true, true, 6.5f);
  run_ms(fsm, t, 120, true, false, 6.5f);
  run_ms(fsm, t, 50, true, true, 6.5f);
  assert(fsm.shot_count() == 1);

  // 8. Battery recovery hysteresis (>=7.1V) re-arms cleanly (+ debounce release)
  o = run_ms(fsm, t, 60, true, false, 7.2f);
  assert(o.state == State::ARMED_IDLE);

  // 9. Watchdog caps pulse_ms <= 60 ms even if caller asks for 500 ms
  fsm.set_pulse_ms(500);
  run_ms(fsm, t, 50, true, true, 8.0f);
  run_ms(fsm, t, 100, true, false, 8.0f);
  run_ms(fsm, t, 45, true, true, 8.0f);
  assert(fsm.shot_count() == 2 && fsm.state() == State::FIRING_PULSE);
  o = run_ms(fsm, t, 65, true, false, 8.0f);
  assert(!o.mosfet_on && o.state == State::COOLDOWN);

  std::puts("ALL 9 TRIGGER FSM TESTS PASSED!");
  return 0;
}
