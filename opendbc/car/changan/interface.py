from opendbc.car import structs, get_safety_config
from opendbc.car.interfaces import CarInterfaceBase
from opendbc.car.changan.values import CAR, CarControllerParams, ChanganSafetyFlags, MIN_ACC_SPEED
from opendbc.car.changan.carstate import CarState
from opendbc.car.changan.carcontroller import CarController
from opendbc.car.changan.radar_interface import RadarInterface


SteerControlType = structs.CarParams.SteerControlType
NetworkLocation = structs.CarParams.NetworkLocation
SafetyModel = structs.CarParams.SafetyModel


class CarInterface(CarInterfaceBase):
  CarState = CarState
  CarController = CarController
  RadarInterface = RadarInterface

  @staticmethod
  def get_pid_accel_limits(CP, CP_SP, current_speed, cruise_speed):
    return CarControllerParams(CP).ACCEL_MIN, CarControllerParams(CP).ACCEL_MAX

  @staticmethod
  def _get_params(ret: structs.CarParams, candidate, fingerprint, car_fw, alpha_long, is_release, docs) -> structs.CarParams:
    ret.brand = "changan"
    ret.safetyConfigs = [get_safety_config(SafetyModel.changan)]

    if candidate == CAR.CHANGAN_Z6:
      ret.safetyConfigs[0].safetyParam = int(ChanganSafetyFlags.CHANGAN_Z6_FLAG)
    elif candidate == CAR.CHANGAN_Z6_IDD:
      ret.safetyConfigs[0].safetyParam = int(ChanganSafetyFlags.CHANGAN_Z6_IDD_FLAG)
    elif candidate == CAR.CHANGAN_UNI_T:
      ret.safetyConfigs[0].safetyParam = int(ChanganSafetyFlags.CHANGAN_UNI_T_FLAG)

    ret.steerControlType = SteerControlType.angle

    ret.steerActuatorDelay = 0.25
    ret.steerLimitTimer = 0.4

    ret.longitudinalTuning.kiBP = [0.0]
    ret.longitudinalTuning.kiV = [0.0]

    ret.longitudinalActuatorDelay = 0.5
    ret.stopAccel = -2.0

    ret.openpilotLongitudinalControl = True
    ret.pcmCruise = False
    ret.minEnableSpeed = MIN_ACC_SPEED
    ret.minSteerSpeed = 0.0

    ret.radarUnavailable = True
    ret.networkLocation = NetworkLocation.gateway

    ret.autoResumeSng = True

    return ret
