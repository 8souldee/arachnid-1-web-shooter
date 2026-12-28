#include "load_cell_analyzer.h"
#include <cassert>
#include <cmath>
#include <cstdio>

using namespace arachnid_p1;

int main() {
  RigConfig cfg;
  cfg.target_load_n = 5.0f;     // ~510 g target sled
  cfg.min_safety_factor = 3.0f; // pass at >= 15.0 N sustained 500 ms
  cfg.cell_max_n = 196.2f;      // 20 kg cell

  LoadCellAnalyzer lc(cfg);
  lc.set_tare_counts(10000);
  lc.set_scale_counts_per_n(2000.0f);

  // 1. Tare & scaling conversion
  assert(std::fabs(lc.counts_to_newtons(10000) - 0.0f) < 1e-4f);
  assert(std::fabs(lc.counts_to_newtons(20000) - 5.0f) < 1e-4f);

  // 2. Idle baseline near zero
  auto o = lc.push_newtons(0, 0.05f);
  assert(o.status == PullStatus::IDLE && !o.pass_target);

  // 3. Loading ramp below pass threshold stays LOADING
  for (uint32_t t = 100; t <= 400; t += 50) {
    o = lc.push_newtons(t, 10.0f);
  }
  assert(o.status == PullStatus::LOADING && !o.pass_target);

  // 4. Holding >= 15 N for >= 500 ms latches HOLDING_PASS
  for (uint32_t t = 500; t <= 1200; t += 50) {
    o = lc.push_newtons(t, 18.0f);
  }
  assert(o.status == PullStatus::HOLDING_PASS && o.pass_target);
  assert(o.safety_factor > 3.4f);

  // 5. Sudden >45% drop triggers SNAPPED event and latches
  o = lc.push_newtons(1250, 1.0f);
  o = lc.push_newtons(1300, 0.5f);
  o = lc.push_newtons(1350, 0.2f);
  o = lc.push_newtons(1400, 0.1f);
  assert(o.status == PullStatus::SNAPPED);
  // Stays latched even if force rises again before reset_pull()
  o = lc.push_newtons(1450, 12.0f);
  assert(o.status == PullStatus::SNAPPED);

  // 6. Reset clears latch cleanly
  lc.reset_pull();
  o = lc.push_newtons(1500, 0.1f);
  assert(o.status == PullStatus::IDLE && lc.peak_n() < 0.2f);

  // 7. Overload protection latches OVERLOAD_CELL
  o = lc.push_newtons(1600, 195.0f);
  assert(o.status == PullStatus::OVERLOAD_CELL);

  // 8. Negative ADC drift clamps safely to 0 N
  lc.reset_pull();
  o = lc.push_newtons(1700, -4.2f);
  assert(o.raw_n == 0.0f && o.filtered_n == 0.0f);

  std::puts("ALL 8 LOAD-CELL ANALYZER TESTS PASSED!");
  return 0;
}
