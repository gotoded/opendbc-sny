from opendbc.car.changan.can_crc import CanCrc

can_crc = CanCrc()


def create_244_command(packer, msg: dict, accel, counter, longActive, accTrq, vEgoRaw, is_unit: bool):
  values = msg.copy()
  if is_unit:
    # UNI-T 2022 DBC (changan_unit_pt.dbc): ACC_ACCMode=54|3@0+,
    # ACC_AccTrqReq=103|16@0+ (Motorola, unsigned).  Relay the camera's ACC mode
    # while openpilot is not driving, and force 3 (active) once longitudinal is
    # engaged so the vehicle accepts our acceleration requests.
    values.update(
      {
        "ACC_ACCTargetAcceleration": accel,
        "ACC_RollingCounter_24E": counter,
        "ACC_RollingCounter_25E": counter,
        "ACC_AccTrqReq": accTrq,
        "ACC_AccTrqReqActive": 1 if longActive and accel >= 0 else 0,
      }
    )
    if longActive:
      values["ACC_ACCMode"] = 3
  else:
    # Z6 / Z6 iDD original behavior
    values.update(
      {
        "ACC_ACCTargetAcceleration": accel,
        "ACC_RollingCounter_24E": counter,
        "ACC_RollingCounter_25E": counter,
        "ACC_ACCMode": 3 if longActive else 2,
        "ACC_AccTrqReq": accTrq,
        "ACC_AccTrqReqActive": 1 if longActive and accel >= 0 else 0,
      }
    )
  dat = packer.make_can_msg("GW_244", 0, values)[1]
  values["ACC_CRCCheck_24E"] = can_crc.crc_calculate_crc8(dat[:7])
  values["ACC_CRCCheck_25E"] = can_crc.crc_calculate_crc8(dat[8:15])
  return packer.make_can_msg("GW_244", 0, values)


def create_244_command_idd(packer, msg: dict, accel, counter, longActive, accTrq, vEgoRaw):
  values = msg.copy()
  values.update(
    {
      "ACC_ACCTargetAcceleration": accel,
      "ACC_RollingCounter_24E": counter,
      "ACC_RollingCounter_25E": counter,
      "ACC_ACCMode": 3 if longActive else 2,
      "ACC_AccTrqReq": accTrq,
      "ACC_AccTrqReqActive": 1 if longActive and accel >= 0 else 0,
      "ACC_AEBCtrlType": 0,
      "ACC_FCWPreWarning": 0,
    }
  )
  dat = packer.make_can_msg("GW_244", 0, values)[1]
  values["ACC_CRCCheck_24E"] = can_crc.crc_calculate_crc8(dat[:7])
  values["ACC_CRCCheck_25E"] = can_crc.crc_calculate_crc8(dat[8:15])
  return packer.make_can_msg("GW_244", 0, values)


def create_1BA_command(packer, msg: dict, angle, latCtrlActive, counter, is_unit: bool):
  # The packer rebuilds the frame from DBC signals, so any bit not covered by a
  # signal is zeroed.  The RAW_* signals in changan_unit_pt.dbc preserve the
  # rest of the relayed camera frame.
  #   UNI-T : EPS_AngleCmd 23|24@0- (0.0009765625,-6000.5) -> raw24 = 0x5DC200 + deg*1024
  #   Z6    : EPS_AngleCmd 31|16@0- (0.1,0)                -> 0.1 deg/LSB
  # EPS_LatCtrlActive is only defined in the Z6 / Z6 iDD DBC.  For UNI-T the
  # real bit is unknown (the old byte2 bit0 guess overlaps the 24-bit angle
  # field), so it must not be packed.
  values = msg.copy()
  values.update(
    {
      "EPS_AngleCmd": angle,
      "ACC_RollingCounter_1BA": counter,
    }
  )
  if not is_unit:
    values["EPS_LatCtrlActive"] = latCtrlActive
  dat = packer.make_can_msg("GW_1BA", 0, values)[1]

  values["ACC_CRCCheck_1BA"] = can_crc.crc_calculate_crc8(dat[:7])
  return packer.make_can_msg("GW_1BA", 0, values)


def create_17E_command(packer, msg: dict, counter):
  # Relay the EPS sensor frame to the camera side (bus 2) verbatim: only the
  # rolling counter is refreshed and the CRC-8 recomputed, so every other
  # signal (including EPS_MeasuredTorsionBarTorque) keeps the EPS's real value.
  # msg comes from CS.sigs17e, i.e. the EPS frame received on bus 0.
  values = msg.copy()
  values["EPS_RollingCounter_17E"] = counter
  dat = packer.make_can_msg("GW_17E", 0, values)[1]
  values["EPS_CRCCheck_17E"] = can_crc.crc_calculate_crc8(dat[:7])

  return packer.make_can_msg("GW_17E", 2, values)


def create_307_command(packer, msg: dict, counter, cruiseSpeed):
  # Relay the camera's original GW_307 display frame; only bump the 4
  # rolling counters and the set speed.  msg comes from CS.sigs307
  # (CANParser dict of the DBC-defined signals), so a plain copy preserves
  # every byte of the original frame.
  values = msg.copy()
  values.update(
    {
      "ACC_SetSpeed": cruiseSpeed,
      "ACC_RollingCounter_35E": counter,
      "ACC_RollingCounter_322": counter,
      "ACC_RollingCounter_344": counter,
      "ACC_RollingCounter_35F": counter,
    }
  )
  dat = packer.make_can_msg("GW_307", 0, values)[1]
  values["ACC_CRCCheck_35E"] = can_crc.crc_calculate_crc8(dat[:7])
  values["ACC_CRCCheck_322"] = can_crc.crc_calculate_crc8(dat[8:15])
  values["ACC_CRCCheck_344"] = can_crc.crc_calculate_crc8(dat[16:23])
  values["ACC_CRCCheck_35F"] = can_crc.crc_calculate_crc8(dat[24:31])
  return packer.make_can_msg("GW_307", 0, values)


def create_31A_command(packer, msg: dict, counter, longActive, steeringPressed):
  # Relay the camera's original GW_31A frame; only bump the 4 rolling
  # counters.  msg comes from CS.sigs31a.
  values = msg.copy()
  values.update(
    {
      "ACC_RollingCounter_36D": counter,
      "ACC_RollingCounter_30A": counter,
      "ACC_RollingCounter_30D": counter,
      "ACC_RollingCounter_367": counter,
    }
  )
  dat = packer.make_can_msg("GW_31A", 0, values)[1]
  values["ACC_CRCCheck_36D"] = can_crc.crc_calculate_crc8(dat[:7])
  values["ACC_CRCCheck_30A"] = can_crc.crc_calculate_crc8(dat[8:15])
  values["ACC_CRCCheck_30D"] = can_crc.crc_calculate_crc8(dat[16:23])
  values["ACC_CRCCheck_367"] = can_crc.crc_calculate_crc8(dat[24:31])
  return packer.make_can_msg("GW_31A", 0, values)
