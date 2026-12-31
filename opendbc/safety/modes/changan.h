#ifndef SAFETY_MODES_CHANGAN_H
#define SAFETY_MODES_CHANGAN_H

#include "opendbc/safety/declarations.h"

// Safety model for Changan Z6 / Z6 IDD / UNI-T 2022
// Ported from the gotoded/opendbc-sny safety_changan.h (sunnypilot 0.9 layout)
// to the new opendbc safety framework.
//
// bus topology: ESC=0 (pt), MRR=1, MPC/cam=2
// TX messages (openpilot -> car):
//   0x1BA (GW_1BA) bus 0: EPS angle command (lateral)
//   0x17E (GW_17E) bus 2: EPS torque sensor relay
//   0x244 (GW_244) bus 0: ACC longitudinal command
//   0x307 (GW_307) bus 0: ACC display / set speed relay
//   0x31A (GW_31A) bus 0: IACC/HWA mode + AEB relay
//
// Encoding must match the platform DBC and changancan.py:
//   UNI-T 2022 (changan_unit_pt.dbc):
//     GW_1BA.EPS_AngleCmd 23|24@0- (1/1024 deg, offset -6000.5)
//       raw24 = 0x5DC200 + angle_deg * 1024 (bytes 2..4, big-endian)
//       safety works in 1/64 deg ticks: (raw24 - 0x5DC200) / 16 = angle_deg * 64
//     GW_244.ACC_ACCTargetAcceleration 7|16@0- (0.001, -25.6)
//       raw = (accel + 25.6) * 1000 (bytes 0..1, big-endian)
//   Z6 / Z6 iDD (changan_pt.dbc):
//     GW_1BA.EPS_AngleCmd 31|16@0- (0.1 deg, offset 0)
//       signed 16-bit big-endian in bytes 3..4, 0.1 deg/LSB
//     GW_244.ACC_ACCTargetAcceleration 7|16@0- (0.001, -25.6)
//       same 16-bit encoding as UNI-T

// Safety flags (passed in safetyParam)
#define CHANGAN_Z6_FLAG     0x1U   // Standard Z6 (Veoneer MPC/radar solution)
#define CHANGAN_Z6_IDD_FLAG 0x4U   // Changan Z6 IDD variant
#define CHANGAN_UNI_T_FLAG  0x10U  // Changan UNI-T 2022

// UNI-T steering limits: 1/64 deg ticks
//   absolute limit = vehicle SAS range +/-512 deg (GW_180)
//   rate limit = 3 deg/frame (300 deg/s) at 100 Hz, ~2x openpilot's 1.4 deg/frame
#define CHANGAN_UNIT_TICKS_PER_DEG   64
#define CHANGAN_STEER_ANGLE_MAX_UNIT (512 * CHANGAN_UNIT_TICKS_PER_DEG)  // 32768
#define CHANGAN_STEER_ANGLE_RATE_UNIT (3 * CHANGAN_UNIT_TICKS_PER_DEG)   // 192

// Z6 / Z6 iDD steering limits: 0.1 deg/LSB, max 980 deg -> 9800 raw,
// rate 1.4 deg/frame (100 Hz) -> 14 raw/frame
#define CHANGAN_STEER_ANGLE_MAX_Z6   9800
#define CHANGAN_STEER_ANGLE_RATE_Z6  14

// ACC_ACCTargetAcceleration raw limits for both DBCs (0.001, -25.6):
//   +2.0 m/s^2 -> 27600, -3.5 m/s^2 -> 22100
#define CHANGAN_ACCEL_RAW_MAX 27600
#define CHANGAN_ACCEL_RAW_MIN 22100

// RX messages
#define MSG_GW_50    0x050U   // SRS seatbelt
#define MSG_GW_170   0x170U   // EPS actual torque
#define MSG_GW_17A   0x17AU   // ESP speed (Z6 IDD variant)
#define MSG_GW_17E   0x17EU   // EPS sensor (also TX relay on bus 2)
#define MSG_GW_180   0x180U   // SAS steering angle + rate
#define MSG_GW_187   0x187U   // ESP speed (default Z6)
#define MSG_GW_196   0x196U   // EMS brake+accel (default Z6)
#define MSG_GW_1A6   0x1A6U   // EMS brake (Z6 IDD)
#define MSG_GW_1C6   0x1C6U   // EMS accel (Z6 IDD)
#define MSG_GW_24F   0x24FU   // EPS fault status
#define MSG_GW_28B   0x28BU   // BCM doors + turn signals
#define MSG_GW_28C   0x28CU   // MFS steering wheel buttons
#define MSG_GW_39B   0x39BU   // TCU gear (UNI-T 2022)
#define MSG_GW_338   0x338U   // TCU gear (default Z6 / IDD)
// ADAS frames relayed on bus 0
#define MSG_GW_1BA   0x1BAU
#define MSG_GW_244   0x244U
#define MSG_GW_307   0x307U
#define MSG_GW_31A   0x31AU

// TX messages
#define MSG_GW_1BA_TX  0x1BAU  // bus 0: lateral angle command
#define MSG_GW_17E_TX  0x17EU  // bus 2: EPS torque relay
#define MSG_GW_244_TX  0x244U  // bus 0: longitudinal command
#define MSG_GW_307_TX  0x307U  // bus 0: set speed relay
#define MSG_GW_31A_TX  0x31AU  // bus 0: IACC mode relay

static const CanMsg CHANGAN_TX_MSGS[] = {
  {MSG_GW_1BA_TX, 0, 32, .check_relay = false},  // EPS lateral angle command
  {MSG_GW_17E_TX, 2, 8, .check_relay = true},    // EPS relay (bus 2 = cam)
  {MSG_GW_244_TX, 0, 32, .check_relay = false},  // ACC longitudinal
  {MSG_GW_307_TX, 0, 64, .check_relay = false},  // ACC display relay
  {MSG_GW_31A_TX, 0, 64, .check_relay = false},  // IACC mode relay
};

#define CHANGAN_RX_CHECK(addr, bus, len, freq) \
  {.msg = {{addr, bus, len, freq, .ignore_checksum = true, .ignore_counter = true, .ignore_quality_flag = true}, {0}, {0}}}

static const RxCheck changan_rx_checks[] = {
  // bus 0 (pt)
  {.msg = {{MSG_GW_50, 0, 8, 10U, .ignore_checksum = true, .ignore_counter = true, .ignore_quality_flag = true},
           {MSG_GW_50, 0, 4, 10U, .ignore_checksum = true, .ignore_counter = true, .ignore_quality_flag = true},
           {0}}},
  CHANGAN_RX_CHECK(MSG_GW_170, 0, 8, 100U),
  CHANGAN_RX_CHECK(MSG_GW_17E, 0, 8, 100U),
  CHANGAN_RX_CHECK(MSG_GW_180, 0, 8, 100U),
  CHANGAN_RX_CHECK(MSG_GW_24F, 0, 8, 20U),
  CHANGAN_RX_CHECK(MSG_GW_28B, 0, 8, 10U),
  CHANGAN_RX_CHECK(MSG_GW_28C, 0, 8, 20U),
  {.msg = {{MSG_GW_187, 0, 8, 100U, .ignore_checksum = true, .ignore_counter = true, .ignore_quality_flag = true},
           {MSG_GW_17A, 0, 8, 100U, .ignore_checksum = true, .ignore_counter = true, .ignore_quality_flag = true},
           {0}}},
  {.msg = {{MSG_GW_196, 0, 8, 100U, .ignore_checksum = true, .ignore_counter = true, .ignore_quality_flag = true},
           {MSG_GW_1A6, 0, 8, 100U, .ignore_checksum = true, .ignore_counter = true, .ignore_quality_flag = true},
           {MSG_GW_1C6, 0, 8, 100U, .ignore_checksum = true, .ignore_counter = true, .ignore_quality_flag = true}}},
  {.msg = {{MSG_GW_338, 0, 8, 20U, .ignore_checksum = true, .ignore_counter = true, .ignore_quality_flag = true},
           {MSG_GW_39B, 0, 8, 10U, .ignore_checksum = true, .ignore_counter = true, .ignore_quality_flag = true},
           {0}}},
  // ADAS frames relayed on bus 0 by the gateway (UNI-T 2022 sees them only on bus 0)
  CHANGAN_RX_CHECK(MSG_GW_1BA, 0, 32, 100U),
  CHANGAN_RX_CHECK(MSG_GW_244, 0, 32, 50U),
  CHANGAN_RX_CHECK(MSG_GW_307, 0, 64, 10U),
  CHANGAN_RX_CHECK(MSG_GW_31A, 0, 64, 10U),
};

static safety_config changan_init(uint16_t param) {
  SAFETY_UNUSED(param);
  safety.changan_desired_angle_last = 0;
  return BUILD_SAFETY_CFG(changan_rx_checks, CHANGAN_TX_MSGS);
}

static bool changan_tx_hook(const CANPacket_t *to_send) {
  const uint32_t addr = to_send->addr;
  const uint32_t bus = to_send->bus;
  const uint32_t flags = safety_setup.current_safety_param;
  bool tx = true;

  // GW_1BA: lateral angle command
  if ((addr == MSG_GW_1BA_TX) && (bus == 0U)) {
    int angle_cmd;
    int angle_max;
    int angle_rate;
    if ((flags & CHANGAN_UNI_T_FLAG) != 0U) {
      // UNI-T 2022: 24-bit big-endian angle over bytes 2..4
      //   raw24 = 0x5DC200 + angle_deg * 1024 -> angle_cmd = angle_deg * 64
      const int raw24 = ((int)to_send->data[2] << 16) | ((int)to_send->data[3] << 8) | (int)to_send->data[4];
      angle_cmd = (raw24 - 0x5DC200) / 16;
      angle_max = CHANGAN_STEER_ANGLE_MAX_UNIT;
      angle_rate = CHANGAN_STEER_ANGLE_RATE_UNIT;
    } else {
      // Z6 / Z6 iDD: signed 16-bit big-endian over bytes 3..4, 0.1 deg/LSB
      const int raw_angle = ((int)to_send->data[3] << 8) | (int)to_send->data[4];
      angle_cmd = ((raw_angle & 0x8000) != 0) ? (raw_angle - 0x10000) : raw_angle;
      angle_max = CHANGAN_STEER_ANGLE_MAX_Z6;
      angle_rate = CHANGAN_STEER_ANGLE_RATE_Z6;
    }

    const int angle_delta = angle_cmd - safety.changan_desired_angle_last;
    if ((angle_delta > angle_rate) || (angle_delta < -angle_rate)) {
      tx = false;
    }
    if ((angle_cmd > angle_max) || (angle_cmd < -angle_max)) {
      tx = false;
    }

    // Slew the reference toward the command by at most angle_rate per frame,
    // even when this frame is rejected, so the reference cannot freeze and
    // permanently reject every later frame.
    if (angle_delta > angle_rate) {
      safety.changan_desired_angle_last += angle_rate;
    } else if (angle_delta < -angle_rate) {
      safety.changan_desired_angle_last -= angle_rate;
    } else {
      safety.changan_desired_angle_last = angle_cmd;
    }
  }

  // GW_244: longitudinal acceleration command
  if ((addr == MSG_GW_244_TX) && (bus == 0U)) {
    // Both changan_unit_pt.dbc and changan_pt.dbc define
    // ACC_ACCTargetAcceleration as 7|16@0- (0.001, -25.6), bytes 0..1 big-endian.
    const int accel_raw = ((int)to_send->data[0] << 8) | (int)to_send->data[1];
    if ((accel_raw > CHANGAN_ACCEL_RAW_MAX) || (accel_raw < CHANGAN_ACCEL_RAW_MIN)) {
      tx = false;
    }
  }

  return tx;
}

static void changan_rx_hook(const CANPacket_t *to_push) {
  (void)to_push;
}

// Forward logic:
//   bus 0 (ESC/pt) -> bus 2 (MPC/cam): block EPS relay 0x17E (openpilot modifies and sends on bus 2)
//   bus 2 (cam) -> bus 0 (ESC/pt): block ADAS msgs openpilot replaces
static bool changan_fwd_hook(int bus_num, int addr) {
  bool block = false;
  if (bus_num == 2) {
    block = ((addr == (int)MSG_GW_1BA_TX) ||
             (addr == (int)MSG_GW_244_TX) ||
             (addr == (int)MSG_GW_307_TX) ||
             (addr == (int)MSG_GW_31A_TX));
  } else if (bus_num == 0) {
    block = (addr == (int)MSG_GW_17E);
  }
  return block;
}

static uint8_t changan_get_counter(const CANPacket_t *msg) {
  // DBC rolling counters are bits 51..48 (low nibble of byte 6)
  return (uint8_t)(msg->data[6] & 0xFU);
}

const safety_hooks changan_hooks = {
  .init = changan_init,
  .rx = changan_rx_hook,
  .tx = changan_tx_hook,
  .fwd = changan_fwd_hook,
  .get_counter = changan_get_counter,
};

#endif  // SAFETY_MODES_CHANGAN_H
