import collections
import os

Driver = collections.namedtuple('Driver', 'driver manufacturer hardware')


def cleanString(string):
    return string.rstrip('\n\r ').lstrip()


def loadDrivers(driversFile):
    """Driver (sourcefile of the dat, like namco/namcops2.cpp) -> manufacturer and hardware, from data/drivers.csv"""
    drivers = dict()
    with open(driversFile, 'r', encoding="utf-8") as file:
        for line in file.readlines()[1:]:
            parts = line.split(";")
            if len(parts) >= 3:
                driver = cleanString(parts[0])
                drivers[driver] = Driver(driver, cleanString(parts[1]), cleanString(parts[2]))
    return drivers


def hardwareOf(entry, drivers, default=''):
    """Hardware of the dat entry from the driver of its game. If the table does not have the driver, the default
    (the hardware of the test file), then the name of the driver file, empty if the dat gives no driver"""
    driver = entry.node.get('sourcefile') if entry is not None and entry.node is not None else None
    if driver and drivers is not None and driver in drivers:
        return drivers[driver].hardware
    if default:
        return default
    # d_parent is a placeholder of the FBNeo dat, not a driver
    if not driver or os.path.basename(driver) == 'd_parent.cpp':
        return ''
    return os.path.splitext(os.path.basename(driver))[0]
