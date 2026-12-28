/*
 * ARACHNID-1 — Phase 1 Benchtop Load-Cell CSV Logger
 * Hardware : Seeed XIAO ESP32-C3 + HX711 ADC + 20 kg straight-bar strain gauge
 * Safety   : Strictly clamped benchtop jig, <=8 bar regulated supply, PC blast shield,
 *            and zero human loads.
 * Output   : CSV @ 115200 baud -> t_ms,raw_n,filt_n,peak_n,sf,status
 * Commands : 't' = tare, 'r' = reset pull latch
 */
#include "load_cell_analyzer.h"
#include "HX711.h"

static constexpr uint8_t PIN_HX711_DOUT = D8;
static constexpr uint8_t PIN_HX711_SCK  = D9;
static constexpr float   CAL_COUNTS_PER_N = 2150.0f; // Calibrate w/ known 1 kg mass (9.81 N)!

HX711 g_scale;
arachnid_p1::RigConfig g_cfg;
arachnid_p1::LoadCellAnalyzer g_analyzer(g_cfg);

static const char* status_str(arachnid_p1::PullStatus s) {
  switch (s) {
    case arachnid_p1::PullStatus::IDLE:          return "IDLE";
    case arachnid_p1::PullStatus::LOADING:       return "LOADING";
    case arachnid_p1::PullStatus::HOLDING_PASS:  return "PASS_HOLD";
    case arachnid_p1::PullStatus::SNAPPED:       return "SNAPPED";
    case arachnid_p1::PullStatus::OVERLOAD_CELL: return "OVERLOAD";
    default:                                     return "UNKNOWN";
  }
}

void setup() {
  Serial.begin(115200);
  delay(250);
  g_scale.begin(PIN_HX711_DOUT, PIN_HX711_SCK);
  g_scale.set_gain(128);

  if (g_scale.wait_ready_timeout(2000)) {
    const int32_t tare = g_scale.read_average(16);
    g_analyzer.set_tare_counts(tare);
    g_analyzer.set_scale_counts_per_n(CAL_COUNTS_PER_N);
    Serial.println(F("# ARACHNID-1 Phase 1 HX711 Logger Ready (t=tare, r=reset)"));
  } else {
    Serial.println(F("# WARN: HX711 not ready at boot — check DOUT/SCK wiring"));
  }
  Serial.println(F("t_ms,raw_n,filt_n,peak_n,sf,status"));
}

void loop() {
  while (Serial.available() > 0) {
    const char ch = (char)Serial.read();
    if (ch == 't' && g_scale.wait_ready_timeout(500)) {
      g_analyzer.set_tare_counts(g_scale.read_average(12));
      g_analyzer.reset_pull();
      Serial.println(F("# TARED"));
    } else if (ch == 'r') {
      g_analyzer.reset_pull();
      Serial.println(F("# RESET"));
    }
  }

  if (g_scale.is_ready()) {
    const uint32_t now = millis();
    const int32_t raw_counts = g_scale.read();
    const float raw_n = g_analyzer.counts_to_newtons(raw_counts);
    const arachnid_p1::SampleOut out = g_analyzer.push_newtons(now, raw_n);

    Serial.printf("%lu,%.3f,%.3f,%.3f,%.2f,%s\n",
                  (unsigned long)now, out.raw_n, out.filtered_n,
                  out.peak_n, out.safety_factor, status_str(out.status));
  }
  delay(12); // ~80 Hz max HX711 high-rate mode
}
