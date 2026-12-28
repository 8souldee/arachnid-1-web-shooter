// ARACHNID-1 — Phase 1 Load-Cell Peak & Break-Event Analyzer (Header-Only C++11)
// Platform-independent so it runs identically on XIAO ESP32-C3 (HX711) and host g++ tests.
#pragma once
#include <stdint.h>

namespace arachnid_p1 {

enum class PullStatus : uint8_t {
  IDLE = 0,
  LOADING,
  HOLDING_PASS,
  SNAPPED,
  OVERLOAD_CELL
};

struct RigConfig {
  float    ema_alpha         = 0.35f;   // Smoothing factor for HX711 noise
  float    load_start_n      = 0.30f;   // Threshold to start tracking a pull test (N)
  float    cell_max_n        = 196.2f;  // 20 kg load cell max rating (N)
  float    target_load_n     = 4.905f;  // 0.5 kg test target weight (N)
  float    min_safety_factor = 3.0f;    // Phase 1 bench pass margin
  float    snap_drop_frac    = 0.45f;   // >45% sudden drop from peak flags a snap/slip
  float    snap_min_peak_n   = 1.50f;   // Ignore tiny noise drops below 1.5 N
};

struct SampleOut {
  PullStatus status;
  float      raw_n;
  float      filtered_n;
  float      peak_n;
  float      safety_factor;
  bool       snap_event;
  bool       pass_target;
};

class LoadCellAnalyzer {
public:
  explicit LoadCellAnalyzer(const RigConfig& cfg = RigConfig{}) : cfg_(cfg) {}

  void set_tare_counts(int32_t counts) { tare_counts_ = counts; }
  void set_scale_counts_per_n(float cpn) {
    if (cpn > 0.001f || cpn < -0.001f) counts_per_n_ = cpn;
  }
  void set_target_load_n(float n) {
    if (n > 0.05f) cfg_.target_load_n = n;
  }

  void reset_pull() {
    filtered_n_ = 0.0f;
    peak_n_ = 0.0f;
    primed_ = false;
    status_ = PullStatus::IDLE;
    hold_started_ms_ = 0;
  }

  float counts_to_newtons(int32_t counts) const {
    return (float)(counts - tare_counts_) / counts_per_n_;
  }

  SampleOut push_newtons(uint32_t now_ms, float raw_n) {
    if (raw_n < 0.0f) raw_n = 0.0f;

    if (!primed_) {
      filtered_n_ = raw_n;
      primed_ = true;
    } else {
      filtered_n_ = cfg_.ema_alpha * raw_n + (1.0f - cfg_.ema_alpha) * filtered_n_;
    }

    bool snap_event = false;

    // 1. Protect load cell rating first
    if (raw_n >= cfg_.cell_max_n * 0.98f) {
      status_ = PullStatus::OVERLOAD_CELL;
      if (filtered_n_ > peak_n_) peak_n_ = filtered_n_;
    } else if (status_ == PullStatus::SNAPPED || status_ == PullStatus::OVERLOAD_CELL) {
      // Latch terminal event until reset_pull()
    } else {
      if (filtered_n_ > peak_n_) peak_n_ = filtered_n_;

      // 2. Detect sudden snap / anchor slip
      if (peak_n_ >= cfg_.snap_min_peak_n &&
          filtered_n_ <= peak_n_ * (1.0f - cfg_.snap_drop_frac)) {
        status_ = PullStatus::SNAPPED;
        snap_event = true;
      } else if (filtered_n_ >= cfg_.load_start_n) {
        const float pass_n = cfg_.target_load_n * cfg_.min_safety_factor;
        if (filtered_n_ >= pass_n) {
          if (status_ != PullStatus::HOLDING_PASS) {
            if (hold_started_ms_ == 0) hold_started_ms_ = now_ms;
            if ((now_ms - hold_started_ms_) >= 500) {
              status_ = PullStatus::HOLDING_PASS;
            } else {
              status_ = PullStatus::LOADING;
            }
          }
        } else {
          hold_started_ms_ = 0;
          status_ = PullStatus::LOADING;
        }
      } else {
        hold_started_ms_ = 0;
        status_ = PullStatus::IDLE;
      }
    }

    const float sf = peak_n_ / cfg_.target_load_n;
    return SampleOut{
      status_,
      raw_n,
      filtered_n_,
      peak_n_,
      sf,
      snap_event,
      (status_ == PullStatus::HOLDING_PASS) && (sf >= cfg_.min_safety_factor)
    };
  }

  PullStatus status() const { return status_; }
  float peak_n() const { return peak_n_; }

private:
  RigConfig  cfg_;
  int32_t    tare_counts_     = 0;
  float      counts_per_n_    = 2150.0f; // Typical 20 kg bar cell @ HX711 gain 128
  float      filtered_n_      = 0.0f;
  float      peak_n_          = 0.0f;
  bool       primed_          = false;
  PullStatus status_          = PullStatus::IDLE;
  uint32_t   hold_started_ms_ = 0;
};

} // namespace arachnid_p1
