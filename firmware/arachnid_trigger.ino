/*
 * ARACHNID-1 — Phase 0.5 Dry-Fire Trigger Firmware
 * Target MCU : Seeed Studio XIAO ESP32-C3 (3.3V logic; tiny 21 x 17.5 mm)
 *              (For Arduino Nano: remap pins to D2, D3, D4, D5, D6, D7, A0)
 * Safety Note: Phase 0.5 is strictly for <=12V DC dummy LED / micro-solenoid dry-fire
 *              bench testing. Always wire a 1N5819 Schottky flyback diode across inductive coils.
 */
#include "trigger_fsm.h"

// Pin Map — Seeed XIAO ESP32-C3
static constexpr uint8_t PIN_HALL_SENSOR = D2; // A3144 open-collector (active LOW w/ INPUT_PULLUP)
static constexpr uint8_t PIN_ARM_SWITCH  = D3; // SPDT toggle to GND (active LOW w/ INPUT_PULLUP)
static constexpr uint8_t PIN_MOSFET_GATE = D4; // Logic-level N-MOSFET (AO3400 / IRLZ44N) + 10k pulldown
static constexpr uint8_t PIN_LED_GREEN   = D5; // Armed / Firing
static constexpr uint8_t PIN_LED_AMBER   = D6; // Tap 1 waiting / Cooldown
static constexpr uint8_t PIN_LED_RED     = D7; // Low-Battery Fault
static constexpr uint8_t PIN_VBAT_ADC    = A0; // 10k / 3.3k divider (max 8.4V -> 2.08V safe for 3.3V ADC)

// Voltage divider ratio: (R_top + R_bot) / R_bot = (10k + 3.3k) / 3.3k = 4.030
static constexpr float VDIV_RATIO = 4.030f;

arachnid::Config g_cfg;
arachnid::TriggerFSM g_fsm(g_cfg);
uint32_t g_last_log_ms = 0;

static float read_battery_voltage() {
  uint32_t mv = analogReadMilliVolts(PIN_VBAT_ADC); // ESP32-C3 calibrated mV
  return (mv / 1000.0f) * VDIV_RATIO;
}

static const char* state_name(arachnid::State s) {
  switch (s) {
    case arachnid::State::DISARMED:        return "DISARMED";
    case arachnid::State::ARMED_IDLE:      return "ARMED_IDLE";
    case arachnid::State::WAIT_SECOND_TAP: return "WAIT_TAP_2";
    case arachnid::State::FIRING_PULSE:    return "FIRING";
    case arachnid::State::COOLDOWN:        return "COOLDOWN";
    case arachnid::State::FAULT_LOW_BATT:  return "LOW_BATT";
    default:                               return "UNKNOWN";
  }
}

void setup() {
  // Force MOSFET gate LOW before anything else!
  pinMode(PIN_MOSFET_GATE, OUTPUT);
  digitalWrite(PIN_MOSFET_GATE, LOW);

  pinMode(PIN_HALL_SENSOR, INPUT_PULLUP);
  pinMode(PIN_ARM_SWITCH, INPUT_PULLUP);
  pinMode(PIN_LED_GREEN, OUTPUT);
  pinMode(PIN_LED_AMBER, OUTPUT);
  pinMode(PIN_LED_RED, OUTPUT);

  analogReadResolution(12);
  Serial.begin(115200);
  delay(200);
  Serial.println(F("ARACHNID-1 Phase 0.5 Dry-Fire Controller Ready"));
  Serial.println(F("Rule: Double-tap Hall switch within 80-450 ms while ARMED."));
}

void loop() {
  const uint32_t now = millis();
  const bool arm_on  = (digitalRead(PIN_ARM_SWITCH) == LOW);
  const bool hall_on = (digitalRead(PIN_HALL_SENSOR) == LOW);
  const float vbat   = read_battery_voltage();

  const arachnid::Output out = g_fsm.step(now, arm_on, hall_on, vbat);

  digitalWrite(PIN_MOSFET_GATE, out.mosfet_on ? HIGH : LOW);
  digitalWrite(PIN_LED_GREEN,   out.led_green ? HIGH : LOW);
  digitalWrite(PIN_LED_AMBER,   out.led_amber ? HIGH : LOW);
  digitalWrite(PIN_LED_RED,     out.led_red   ? HIGH : LOW);

  if (out.just_fired) {
    Serial.printf("[%lu ms] THWIP! Shot #%lu | pulse=%lu ms | vbat=%.2f V\n",
                  (unsigned long)now, (unsigned long)out.shot_count,
                  (unsigned long)g_cfg.pulse_ms, vbat);
  }

  if ((now - g_last_log_ms) >= 500) {
    g_last_log_ms = now;
    Serial.printf("[%lu ms] state=%s | arm=%d | hall=%d | vbat=%.2f V | shots=%lu\n",
                  (unsigned long)now, state_name(out.state),
                  arm_on ? 1 : 0, hall_on ? 1 : 0, vbat,
                  (unsigned long)out.shot_count);
  }

  delay(2); // ~500 Hz deterministic polling loop
}
