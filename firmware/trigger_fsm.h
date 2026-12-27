// ARACHNID-1 — Phase 0.5 Trigger Finite State Machine (Header-Only, Platform Independent)
// Used identically by XIAO ESP32-C3 firmware (arachnid_trigger.ino) and host g++ unit tests.
#pragma once
#include <stdint.h>

namespace arachnid {

enum class State : uint8_t {
  DISARMED = 0,
  ARMED_IDLE,
  WAIT_SECOND_TAP,
  FIRING_PULSE,
  COOLDOWN,
  FAULT_LOW_BATT
};

struct Config {
  uint32_t debounce_ms      = 40;    // Ignore magnetic bounce spikes < 40 ms
  uint32_t min_tap_gap_ms   = 80;    // Minimum gap between two deliberate taps
  uint32_t max_tap_gap_ms   = 450;   // Double-tap window ceiling
  uint32_t pulse_ms         = 40;    // Solenoid/LED firing burst duration
  uint32_t max_pulse_ms     = 60;    // Hard watchdog ceiling preventing coil burn
  uint32_t cooldown_ms      = 1500;  // Protects coil temp & reduces CO2 chill sag
  float    low_batt_v       = 6.80f; // 2S LiPo safe cutoff (3.40 V/cell)
  float    recover_batt_v   = 7.10f; // Hysteresis before auto-clearing low-batt fault
};

struct Output {
  State    state;
  bool     mosfet_on;
  bool     led_green;
  bool     led_amber;
  bool     led_red;
  bool     just_fired;
  uint32_t shot_count;
};

class TriggerFSM {
public:
  explicit TriggerFSM(const Config& cfg = Config{}) : cfg_(cfg) {}

  void set_pulse_ms(uint32_t ms) {
    if (ms < 10) ms = 10;
    if (ms > cfg_.max_pulse_ms) ms = cfg_.max_pulse_ms;
    cfg_.pulse_ms = ms;
  }

  Output step(uint32_t now_ms, bool arm_switch_on, bool raw_sensor_active, float batt_v) {
    bool just_fired = false;

    // 1. Debounce raw Hall sensor input (rising edge detection)
    if (raw_sensor_active != last_raw_) {
      last_raw_ = raw_sensor_active;
      last_edge_ms_ = now_ms;
    }
    bool debounced = stable_active_;
    if ((now_ms - last_edge_ms_) >= cfg_.debounce_ms) {
      debounced = last_raw_;
    }
    const bool rising_edge = debounced && !stable_active_;
    stable_active_ = debounced;

    // 2. Battery voltage fault + hysteresis check (never block hard pulse shutoff)
    if (state_ == State::FAULT_LOW_BATT) {
      if (batt_v >= cfg_.recover_batt_v) {
        state_ = arm_switch_on ? State::ARMED_IDLE : State::DISARMED;
      }
    } else if (batt_v < cfg_.low_batt_v && state_ != State::FIRING_PULSE) {
      state_ = State::FAULT_LOW_BATT;
      mosfet_on_ = false;
    }

    // 3. Arm switch safety override (except while finishing watchdog-limited pulse)
    if (!arm_switch_on && state_ != State::FAULT_LOW_BATT && state_ != State::FIRING_PULSE) {
      state_ = State::DISARMED;
      mosfet_on_ = false;
    }

    // 4. Core FSM transitions
    switch (state_) {
      case State::DISARMED:
        mosfet_on_ = false;
        if (arm_switch_on && batt_v >= cfg_.low_batt_v) {
          state_ = State::ARMED_IDLE;
        }
        break;

      case State::ARMED_IDLE:
        mosfet_on_ = false;
        if (rising_edge) {
          first_tap_ms_ = now_ms;
          state_ = State::WAIT_SECOND_TAP;
        }
        break;

      case State::WAIT_SECOND_TAP:
        mosfet_on_ = false;
        if ((now_ms - first_tap_ms_) > cfg_.max_tap_gap_ms) {
          state_ = State::ARMED_IDLE; // Window expired -> safe reset
        } else if (rising_edge) {
          const uint32_t gap = now_ms - first_tap_ms_;
          if (gap >= cfg_.min_tap_gap_ms && gap <= cfg_.max_tap_gap_ms) {
            state_ = State::FIRING_PULSE;
            pulse_start_ms_ = now_ms;
            mosfet_on_ = true;
            just_fired = true;
            shot_count_++;
          } else {
            // Too fast — treat as flutter, ignore
            state_ = State::ARMED_IDLE;
          }
        }
        break;

      case State::FIRING_PULSE: {
        const uint32_t dur = (cfg_.pulse_ms <= cfg_.max_pulse_ms) ? cfg_.pulse_ms : cfg_.max_pulse_ms;
        if ((now_ms - pulse_start_ms_) >= dur) {
          mosfet_on_ = false;
          cooldown_start_ms_ = now_ms;
          state_ = (batt_v < cfg_.low_batt_v) ? State::FAULT_LOW_BATT : State::COOLDOWN;
        }
        break;
      }

      case State::COOLDOWN:
        mosfet_on_ = false;
        if ((now_ms - cooldown_start_ms_) >= cfg_.cooldown_ms) {
          state_ = arm_switch_on ? State::ARMED_IDLE : State::DISARMED;
        }
        break;

      case State::FAULT_LOW_BATT:
        mosfet_on_ = false;
        break;
    }

    // 5. Status LED mapping
    const bool blink_fast = ((now_ms / 150) % 2) == 0;
    const bool blink_slow = ((now_ms / 400) % 2) == 0;
    return Output{
      state_,
      mosfet_on_,
      /*led_green=*/ state_ == State::ARMED_IDLE || state_ == State::FIRING_PULSE,
      /*led_amber=*/ state_ == State::WAIT_SECOND_TAP || (state_ == State::COOLDOWN && blink_slow),
      /*led_red=*/   state_ == State::FAULT_LOW_BATT && blink_fast,
      just_fired,
      shot_count_
    };
  }

  State state() const { return state_; }
  uint32_t shot_count() const { return shot_count_; }

private:
  Config   cfg_;
  State    state_             = State::DISARMED;
  bool     last_raw_          = false;
  bool     stable_active_     = false;
  bool     mosfet_on_         = false;
  uint32_t last_edge_ms_      = 0;
  uint32_t first_tap_ms_      = 0;
  uint32_t pulse_start_ms_    = 0;
  uint32_t cooldown_start_ms_ = 0;
  uint32_t shot_count_        = 0;
};

} // namespace arachnid
