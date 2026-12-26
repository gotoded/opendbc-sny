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
//   0x17E (GW_17E) bus 2: EPS torque sensor relay + lat active flag
//   0x244 (GW_244) bus 0: ACC longitudinal command
//   0x307 (GW_307) bus 0: ACC display / set speed relay
//   0x31A (GW_31A) bus 0: IACC/HWA mode + AEB relay

// Safety flags (passed in safetyParam)
#define CHANGAN_Z6_FLAG     0x1U   // Standard Z6 (Veoneer MPC/radar solution)
#define CHANGAN_Z6_IDD_FLAG 0x4U   // Changan Z6 IDD variant
#define CHANGAN_UNI_T_FLAG  0x10U  // Changan UNI-T 2022

// Steering limits: EPS_AngleCmd is 0.1 deg/LSB, max 980 deg -> 9800 raw
#define CHANGAN_STEER_ANGLE_MAX 9800
// Angle rate limit: 1.4 deg/frame (100Hz) = 14 raw/frame
#define CHANGAN_STEER_ANGLE_RATE 14

// ACC_ACCTargetAcceleration: 0.05 m/s^2 per LSB
#define CHANGAN_ACCEL_MAX   40    //  2.0 m/s^2 * 20
#define CHANGAN_ACCEL_MIN  -70    // -3.5 m/s^2 * 20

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
    if ((flags & CHANGAN_UNI_T_FLAG) != 0U) {
      // UNI-T 2022 encoding: EPS_AngleCmd lives in byte2-4, Motorola 24-bit big-endian:
      //   raw24 = (b2<<16)|(b3<<8)|b4 = 0x5DC200 + angle_raw*16
      //   angle_raw = angle_deg * 10 (0.1 deg/LSB)
      const int raw24 = ((int)to_send->data[2] << 16) | ((int)to_send->data[3] << 8) | (int)to_send->data[4];
      angle_cmd = (raw24 - 0x5DC200) / 16;
    } else {
      // Z6 / Z6 iDD: EPS_AngleCmd bits [1..14], factor 0.1 deg/LSB, signed
      const int raw_angle = (int)((((uint32_t)to_send->data[0] >> 1U) | ((uint32_t)to_send->data[1] << 7U)) & 0x3FFFU);
      angle_cmd = ((raw_angle & 0x2000) != 0) ? (raw_angle - 0x4000) : raw_angle;
    }
    const uint8_t lat_active = (uint8_t)(to_send->data[0] & 0x1U);

    if (lat_active != 0U) {
      const int angle_delta = angle_cmd - safety.changan_desired_angle_last;
      if ((angle_delta > CHANGAN_STEER_ANGLE_RATE) || (angle_delta < -CHANGAN_STEER_ANGLE_RATE)) {
        tx = false;
      }
      if ((angle_cmd > CHANGAN_STEER_ANGLE_MAX) || (angle_cmd < -CHANGAN_STEER_ANGLE_MAX)) {
        tx = false;
      }
    }
    if (tx) {
      safety.changan_desired_angle_last = angle_cmd;
    }
  }

  // GW_244: longitudinal acceleration command
  if ((addr == MSG_GW_244_TX) && (bus == 0U)) {
    if ((flags & CHANGAN_UNI_T_FLAG) != 0U) {
      // UNI-T 2022: ACC_ACCTargetAcceleration = byte0 unsigned 8-bit,
      //   physical = raw*0.05 - 5.0 (raw 100 = 0 m/s^2)
      const int accel_raw = (int)to_send->data[0];
      if ((accel_raw > 140) || (accel_raw < 30)) {
        tx = false;
      }
    } else {
      // Z6 / Z6 iDD: ACC_ACCTargetAcceleration bits [4..15], factor 0.05 m/s^2, signed 12-bit
      const int raw_accel_u = (int)((((uint32_t)to_send->data[0] >> 4U) | ((uint32_t)to_send->data[1] << 4U)) & 0xFFFU);
      const int accel_cmd = ((raw_accel_u & 0x800) != 0) ? (raw_accel_u - 0x1000) : raw_accel_u;
      if ((accel_cmd > CHANGAN_ACCEL_MAX) || (accel_cmd < CHANGAN_ACCEL_MIN)) {
        tx = false;
      }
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

static uint32_t changan_get_checksum(const CANPacket_t *msg) {
  return (uint32_t)msg->data[7];
}

static uint32_t changan_compute_checksum(const CANPacket_t *msg) {
  return changan_get_checksum(msg);
}

static uint8_t changan_get_counter(const CANPacket_t *msg) {
  return (uint8_t)((msg->data[6] >> 4) & 0xFU);
}

static bool changan_get_quality_flag_valid(const CANPacket_t *msg) {
  (void)msg;
  return true;
}

const safety_hooks changan_hooks = {
  .init = changan_init,
  .rx = changan_rx_hook,
  .tx = changan_tx_hook,
  .fwd = changan_fwd_hook,
  .get_checksum = changan_get_checksum,
  .compute_checksum = changan_compute_checksum,
  .get_counter = changan_get_counter,
  .get_quality_flag_valid = changan_get_quality_flag_valid,
};

#endif  // SAFETY_MODES_CHANGAN_H
