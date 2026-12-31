#!/usr/bin/env python3
import unittest

from opendbc.can.dbc import DBC
from opendbc.can.packer import CANPacker
from opendbc.can.parser import CANParser
from opendbc.car.changan import changancan
from opendbc.car.changan.can_crc import CanCrc

can_crc = CanCrc()


class TestChanganUnitDbc(unittest.TestCase):
  def setUp(self):
    self.packer = CANPacker("changan_unit_pt")

  def _parse(self, dbc, name, dat, bus=0):
    parser = CANParser(dbc, [(name, 0)], bus)
    addr = DBC(dbc).name_to_msg[name].address
    parser.update([(0, [[addr, bytes(dat), bus]])])
    return parser.vl[name]

  def test_gw_180_steering_angle_bits(self):
    # 7|16@0- (0.015625,0): real captures 00 26 -> +0.59375, FF D8 -> -0.625
    for angle, expected in ((0.59375, "0026"), (-0.625, "FFD8")):
      addr, dat, _ = self.packer.make_can_msg("GW_180", 0, {"SAS_SteeringAngle": angle})
      self.assertEqual(addr, 0x180)
      self.assertEqual(bytes(dat[0:2]), bytes.fromhex(expected))
      vl = self._parse("changan_unit_pt", "GW_180", dat)
      self.assertAlmostEqual(vl["SAS_SteeringAngle"], angle, places=6)

  def test_1ba_angle_is_24bit_without_lat_active(self):
    msg = DBC("changan_unit_pt").name_to_msg["GW_1BA"]
    sig = msg.sigs["EPS_AngleCmd"]
    self.assertEqual(sig.size, 24)
    self.assertEqual(sig.msb, 23)
    self.assertEqual(sig.lsb, 32)
    self.assertNotIn("EPS_LatCtrlActive", msg.sigs)

  def test_1ba_unit_relay_preserves_bytes(self):
    orig = bytearray(32)
    orig[0] = 0xB5
    orig[1] = 0x80
    orig[2:5] = bytes.fromhex("5DC460")
    orig[6] = 0x00
    orig[7] = can_crc.crc_calculate_crc8(orig[:7])
    vl = self._parse("changan_unit_pt", "GW_1BA", orig)
    addr, out, _ = changancan.create_1BA_command(self.packer, vl, 1.0, 1, 3, True)
    self.assertEqual(addr, 0x1BA)
    self.assertEqual(bytes(out[0:2]), bytes(orig[0:2]))
    self.assertEqual(bytes(out[2:5]), bytes.fromhex("5DC600"))  # 0x5DC200 + 1024
    self.assertEqual(out[6] & 0xF, 3)
    self.assertEqual(out[7], can_crc.crc_calculate_crc8(out[:7]))

  def test_17e_relay_preserves_bytes(self):
    orig = bytearray([0x81, 0x12, 0x34, 0x56, 0x78, 0x9A, 0x5C, 0x00])
    orig[7] = can_crc.crc_calculate_crc8(orig[:7])
    vl = self._parse("changan_unit_pt", "GW_17E", orig)
    addr, out, bus = changancan.create_17E_command(self.packer, vl, 9)
    self.assertEqual((addr, bus), (0x17E, 2))
    self.assertEqual(out[0], orig[0])
    self.assertEqual(bytes(out[1:6]), bytes(orig[1:6]))
    self.assertEqual(out[6] & 0xF0, orig[6] & 0xF0)
    self.assertEqual(out[6] & 0xF, 9)
    self.assertEqual(out[7], can_crc.crc_calculate_crc8(out[:7]))

  def test_244_unit_relay_preserves_raw_bytes(self):
    orig = bytearray((i * 37 + 11) & 0xFF for i in range(32))
    orig[6] = 0x22  # ACC_ACCReq=0, camera ACC_ACCMode=2 (standby), counter=2
    orig[7] = can_crc.crc_calculate_crc8(orig[:7])
    orig[15] = can_crc.crc_calculate_crc8(orig[8:15])
    vl = self._parse("changan_unit_pt", "GW_244", orig)

    addr, out, _ = changancan.create_244_command(self.packer, vl, 1.0, 5, True, 1234, 10.0, True)
    self.assertEqual(addr, 0x244)
    # accel 1.0 m/s^2 -> (1.0 + 25.6) * 1000 = 26600 = 0x67E8
    self.assertEqual(bytes(out[0:2]), bytes.fromhex("67E8"))
    # untouched raw bytes preserved
    for i in (2, 3, 4, 8, 9, 10, 11, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31):
      self.assertEqual(out[i], orig[i], i)
    # ACC_AccTrqReq bytes 12..13 = 1234 = 0x04D2
    self.assertEqual(bytes(out[12:14]), bytes.fromhex("04D2"))
    # counter low nibble and ACC_ACCMode=3 when longActive
    self.assertEqual(out[14] & 0xF, 5)
    self.assertEqual(out[14] & 0xF0, orig[14] & 0xF0)
    self.assertEqual((out[6] >> 4) & 0x7, 3)
    self.assertEqual(out[7], can_crc.crc_calculate_crc8(out[:7]))
    self.assertEqual(out[15], can_crc.crc_calculate_crc8(out[8:15]))

    # when longitudinal is inactive, relay camera ACC_ACCMode unchanged
    vl2 = self._parse("changan_unit_pt", "GW_244", orig)
    _, out2, _ = changancan.create_244_command(self.packer, vl2, 1.0, 5, False, 1234, 10.0, True)
    self.assertEqual((out2[6] >> 4) & 0x7, 2)

  def test_307_relay_preserves_raw_bytes(self):
    orig = bytearray((i * 53 + 7) & 0xFF for i in range(64))
    vl = self._parse("changan_unit_pt", "GW_307", orig)
    addr, out, _ = changancan.create_307_command(self.packer, vl, 7, 80.0)
    self.assertEqual(addr, 0x307)
    self.assertEqual(bytes(out[0:2]), bytes.fromhex("2800"))  # 80 / 0.0078125 = 10240
    modified = {0, 1, 6, 7, 14, 15, 22, 23, 30, 31}
    for i in range(64):
      if i not in modified:
        self.assertEqual(out[i], orig[i], i)
    for i in (6, 14, 22, 30):
      self.assertEqual(out[i] & 0xF0, orig[i] & 0xF0, i)
      self.assertEqual(out[i] & 0xF, 7, i)
    self.assertEqual(out[7], can_crc.crc_calculate_crc8(out[:7]))
    self.assertEqual(out[15], can_crc.crc_calculate_crc8(out[8:15]))
    self.assertEqual(out[23], can_crc.crc_calculate_crc8(out[16:23]))
    self.assertEqual(out[31], can_crc.crc_calculate_crc8(out[24:31]))

  def test_31a_relay_preserves_raw_bytes(self):
    orig = bytearray((i * 29 + 5) & 0xFF for i in range(64))
    vl = self._parse("changan_unit_pt", "GW_31A", orig)
    addr, out, _ = changancan.create_31A_command(self.packer, vl, 7, True, False)
    self.assertEqual(addr, 0x31A)
    modified = {6, 7, 14, 15, 22, 23, 30, 31}
    for i in range(64):
      if i not in modified:
        self.assertEqual(out[i], orig[i], i)
    for i in (6, 14, 22, 30):
      self.assertEqual(out[i] & 0xF0, orig[i] & 0xF0, i)
      self.assertEqual(out[i] & 0xF, 7, i)
    self.assertEqual(out[7], can_crc.crc_calculate_crc8(out[:7]))
    self.assertEqual(out[15], can_crc.crc_calculate_crc8(out[8:15]))
    self.assertEqual(out[23], can_crc.crc_calculate_crc8(out[16:23]))
    self.assertEqual(out[31], can_crc.crc_calculate_crc8(out[24:31]))


class TestChanganZ6Dbc(unittest.TestCase):
  def test_z6_1ba_uses_bytes3_4_and_lat_active(self):
    packer = CANPacker("changan_pt")
    addr, out, _ = changancan.create_1BA_command(packer, {}, 1.0, 1, 2, False)
    self.assertEqual(addr, 0x1BA)
    self.assertEqual(bytes(out[3:5]), bytes.fromhex("000A"))
    self.assertEqual(out[2] & 0x1, 1)
    self.assertEqual(out[6] & 0xF, 2)


if __name__ == "__main__":
  unittest.main()
