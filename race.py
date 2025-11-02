import logging
import os
import time
from dataclasses import dataclass
from typing import Optional

from carreralib import ControlUnit

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
log = logging.getLogger(__name__)


# Required environment variable for the Carrera Control Unit Bluetooth address
CARRERA_CONTROL_UNIT_ADDRESS = "CARRERA_CONTROL_UNIT_ADDRESS"


@dataclass
class Car:
    model: str
    controller: int
    speed: int
    brake: int


@dataclass
class Lap:
    number: int
    timestamp: float
    time_seconds: Optional[float]


# Predefined list of cars
BMW_M4_DTM = Car(model="BMW M4 DTM", controller=1, speed=15, brake=15)
MERCEDES_AMG_C63_DTM = Car(model="Mercedes AMG C63 DTM", controller=2, speed=15, brake=15)
PORSCHE_911_GT3_R = Car(model="Porsche 911 GT3 R", controller=3, speed=15, brake=15)


class Race:
    def __init__(self, *, device_address: str, num_laps: int, cars: list[Car]):
        self._cu = ControlUnit(device_address)
        log.info(f"Connected to {device_address}, version: {self._cu.version()}")

        self._cars: dict[str, Car] = {}
        self._laps: dict[str, list[Lap]] = {}
        self._lap_start: dict[str, Optional[float]] = {}

        for car in cars:
            car_address = car.controller - 1
            self._cars[car_address] = car
            self._laps[car_address] = []

            log.info(f"Setting up {car.model} speed: {car.speed}, brake: {car.brake}")
            self._cu.setspeed(car_address, car.speed)
            self._cu.setbrake(car_address, car.brake)

        self._num_laps = num_laps

    def start(self):
        # Initialize race start sequence
        self._cu.reset()
        self._cu.start()
        time.sleep(2)
        self._cu.start()

        while True:
            stat = self._cu.poll()

            if isinstance(stat, ControlUnit.Timer):
                laps = self._laps[stat.address]
                laps.append(
                    Lap(number=len(laps), timestamp=stat.timestamp, time_seconds=None)
                )

                if len(laps) > 1:
                    last_lap = laps[-1]
                    prev_lap = laps[-2]
                    last_lap.time_seconds = (
                        last_lap.timestamp - prev_lap.timestamp
                    ) / 1000.0
                    log.info(
                        f"{self._cars[stat.address].model} completed lap {last_lap.number} "
                        f"in {last_lap.time_seconds:.2f} seconds"
                    )

                if len(laps) > self._num_laps:
                    break

        # Make every car stop when the race ends
        self._cu.start()
        self._cu.close()


def main():
    # Bluetooth address of the Carrera Control Unit
    # E. g. 9FA9ED3E-5463-D389-35FD-7E007637A36C
    control_unit_address = os.getenv(CARRERA_CONTROL_UNIT_ADDRESS)
    if control_unit_address is None:
        raise ValueError(
            f"{CARRERA_CONTROL_UNIT_ADDRESS} environment variable is not set"
        )

    race = Race(
        device_address=control_unit_address,
        num_laps=20,
        cars=[BMW_M4_DTM, MERCEDES_AMG_C63_DTM, PORSCHE_911_GT3_R],
    )

    race.start()


if __name__ == "__main__":
    main()
