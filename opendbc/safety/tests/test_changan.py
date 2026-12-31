#!/usr/bin/env python3
import unittest

from opendbc.car.changan.values import ChanganSafetyFlags
from opendbc.car.structs import CarParams
import opendbc.safety.tests.common as common
from opendbc.safety.tests.libsafety import libsafety_py


class TestChanganUniTSafety(common.SafetyTest):
  DBC = "changan_unit_pt"
  SAFETY_MODEL = CarParams.SafetyModel.changan
  SAFETY_PARAM = int(ChanganSafetyFlags.CHANGAN_UNI_T_FLAG)

  TX_MSGS = [[0x1BA, 0], [0x17E, 2], [0x244, 0], [0x307, 0], [0x31A, 0]]
  FWD_BLACKLISTED_ADDRS = {2: [0x1BA, 0x244, 0x307, 0x31A], 0: [0x17E]}

  def _reset(self):
    self.safety.set_safety_hooks(self.SAFETY_MODEL, self.SAFETY_PARAM)

  def _angle_packet(self, angle):
    return self.packer.make_can_msg_safety("GW_1BA", 0, {"EPS_AngleCmd": angle})

  def _accel_packet(self, accel):
    return self.packer.make_can_msg_safety("GW_244", 0, {"ACC_ACCTargetAcceleration": accel})

  def test_dbc_angle_encoding_matches_captures(self):
    # changan_unit_pt.dbc: EPS_AngleCmd 23|24@0- (0.0009765625,-6000.5)
    # raw24 = 0x5DC200 + deg*1024.  Real captures: 5D C4 60 -> +0.59375 deg,
    # 5D BF 80 -> -0.625 deg, 5D C2 00 -> 0 deg.
    pkt = self._angle_packet(0.59375)
    self.assertEqual(bytes(pkt.data[2:5]), bytes.fromhex("5DC460"))
    self.assertTrue(self._tx(pkt))
    pkt = self._angle_packet(-0.625)
    self.assertEqual(bytes(pkt.data[2:5]), bytes.fromhex("5DBF80"))
    self.assertTrue(self._tx(pkt))
    self._reset()
    pkt = self._angle_packet(0.0)
    self.assertEqual(bytes(pkt.data[2:5]), bytes.fromhex("5DC200"))
    self.assertTrue(self._tx(pkt))

  def test_angle_rate_limit_uses_unit_ticks(self):
    # UNI-T rate limit is 3 deg/frame = 192 ticks of 1/64 deg, not 14 ticks (Z6).
    self._reset()
    self.assertTrue(self._tx(self._angle_packet(0.0)))
    self.assertTrue(self._tx(self._angle_packet(3.0)))
    self.assertFalse(self._tx(self._angle_packet(6.015625)))  # +3.015625 deg
    # rejected frame still slews the reference by 3 deg, so 6.0 deg is accepted
    self.assertTrue(self._tx(self._angle_packet(6.0)))

  def test_angle_slew_does_not_freeze_after_reject(self):
    self._reset()
    self.assertFalse(self._tx(self._angle_packet(100.0)))
    self.assertTrue(self._tx(self._angle_packet(3.0)))

  def test_angle_absolute_limit(self):
    self._reset()
    for i in range(1, 171):
      self.assertTrue(self._tx(self._angle_packet(i * 3.0)))
    self.assertTrue(self._tx(self._angle_packet(512.0)))
    self.assertFalse(self._tx(self._angle_packet(513.0)))

  def test_angle_abnormal_frame_rejected_regardless_of_byte0(self):
    # 01 C2 00 is ~ -5888 deg (24-bit) and must be rejected.  Byte 0 is
    # ACC_MotorTorqueMinLimitRequest (0xB5/0x80 in captures), not a lat-active
    # flag; its bit0 must not disable the safety checks.
    for byte0 in (0x00, 0x80, 0xB5, 0x01):
      dat = bytearray(32)
      dat[0] = byte0
      dat[2:5] = bytes.fromhex("01C200")
      self.assertFalse(self._tx(libsafety_py.make_CANPacket(0x1BA, 0, bytes(dat))))

  def test_angle_byte0_does_not_gate_valid_command(self):
    self._reset()
    dat = bytearray(32)
    dat[0] = 0xB5
    dat[2:5] = bytes.fromhex("5DC460")
    self.assertTrue(self._tx(libsafety_py.make_CANPacket(0x1BA, 0, bytes(dat))))

  def test_accel_limits_match_dbc(self):
    # changan_unit_pt.dbc: ACC_ACCTargetAcceleration 7|16@0- (0.001,-25.6)
    # +2.0 m/s^2 -> 27600 (0x6BD0), -3.5 m/s^2 -> 22100 (0x5654)
    self._reset()
    for accel in (2.0, -3.5, 0.0):
      self.assertTrue(self._tx(self._accel_packet(accel)), accel)
    for accel in (2.05, -3.55, 2.5, -4.0):
      self.assertFalse(self._tx(self._accel_packet(accel)), accel)

    for raw, expected in ((27600, True), (27601, False), (22100, True), (22099, False),
                          (25600, True), (0, False), (0xFFFF, False)):
      dat = bytearray(32)
      dat[0] = (raw >> 8) & 0xFF
      dat[1] = raw & 0xFF
      self.assertEqual(expected, self._tx(libsafety_py.make_CANPacket(0x244, 0, bytes(dat))), hex(raw))

  def test_fwd_hook(self):
    self.assertEqual(-1, self.safety.safety_fwd_hook(0, 0x17E))
    self.assertEqual(2, self.safety.safety_fwd_hook(0, 0x1BA))
    self.assertEqual(-1, self.safety.safety_fwd_hook(2, 0x1BA))
    self.assertEqual(-1, self.safety.safety_fwd_hook(2, 0x244))
    self.assertEqual(-1, self.safety.safety_fwd_hook(2, 0x307))
    self.assertEqual(-1, self.safety.safety_fwd_hook(2, 0x31A))
    self.assertEqual(0, self.safety.safety_fwd_hook(2, 0x17E))
    self.assertEqual(-1, self.safety.safety_fwd_hook(1, 0x1BA))


class TestChanganZ6Encoding(common.SafetyTestBase):
  DBC = "changan_pt"
  SAFETY_MODEL = CarParams.SafetyModel.changan
  SAFETY_PARAM = int(ChanganSafetyFlags.CHANGAN_Z6_FLAG)

  def _reset(self):
    self.safety.set_safety_hooks(self.SAFETY_MODEL, self.SAFETY_PARAM)

  def _angle_packet(self, angle):
    return self.packer.make_can_msg_safety("GW_1BA", 0, {"EPS_AngleCmd": angle, "EPS_LatCtrlActive": 1})

  def _accel_packet(self, accel):
    return self.packer.make_can_msg_safety("GW_244", 0, {"ACC_ACCTargetAcceleration": accel})

  def test_z6_angle_encoding_and_rate(self):
    # changan_pt.dbc: EPS_AngleCmd 31|16@0- (0.1,0), bytes 3..4 big-endian
    self._reset()
    pkt = self._angle_packet(1.0)
    self.assertEqual(bytes(pkt.data[3:5]), bytes.fromhex("000A"))
    self.assertTrue(self._tx(pkt))
    self.assertTrue(self._tx(self._angle_packet(2.4)))    # +1.4 deg = rate limit
    self.assertFalse(self._tx(self._angle_packet(4.0)))   # +1.6 deg > 1.4
    self.assertTrue(self._tx(self._angle_packet(3.8)))    # reference slew to 3.8 deg

    self._reset()
    self.assertTrue(self._tx(self._angle_packet(-1.4)))
    self.assertFalse(self._tx(self._angle_packet(-3.0)))

  def test_z6_accel_limits_match_dbc(self):
    self._reset()
    for accel in (2.0, -3.5, 0.0):
      self.assertTrue(self._tx(self._accel_packet(accel)), accel)
    for accel in (2.05, -3.55):
      self.assertFalse(self._tx(self._accel_packet(accel)), accel)


if __name__ == "__main__":
  unittest.main()
