import collections
import os.path
import shutil
import gamelist
from drivers import hardwareOf

GUIString = collections.namedtuple('GUIString', 'id label help order')

# Static data
dataDir = r"data"
confDir = r"conf"
# Configuration
confFilename = r"conf-{setKey}"
guiStringsFilename = r'gui-en-{setKey}.csv'


def getKeySetString(string, setKey):
    return string.replace('{setKey}', setKey)


def getConfFilename(setKey):
    return getKeySetString(confFilename, setKey) + '.conf'


def getConfBakFilename(setKey):
    return getKeySetString(confFilename, setKey) + '.bak'


def getGuiStringsFilename(setKey):
    return getKeySetString(guiStringsFilename, setKey)


# UI Strings
def loadUIStrings(scriptDir, guiStringsFilename):
    guiStrings = dict()
    file = open(os.path.join(scriptDir, 'GUI', guiStringsFilename), 'r', encoding="utf-8")
    order = 0
    for line in file.readlines()[1:]:
        confLine = line.split(";")
        if len(confLine) == 3:
            guiStrings[confLine[0]] = GUIString(confLine[0], confLine[1], confLine[2].rstrip('\n\r '), order)
            order = order + 1
    file.close()
    return guiStrings


# Sorting and generation
# archive formats of the romsets, the first one found is used
ROM_EXTENSIONS = ('.zip', '.7z')


def findRom(folder, name):
    """Path of the archive of the rom in the folder, None if there is none"""
    for extension in ROM_EXTENSIONS:
        path = os.path.join(folder, name + extension)
        if os.path.exists(path):
            return path
    return None


def romExtension(romPath):
    """Extension of a found rom, .zip when there is no file (dat only mode)"""
    return os.path.splitext(romPath)[1] if romPath else ROM_EXTENSIONS[0]


def setFileCopy(exportDir, romsetFile, genre, fileName, targetDir, useGenreSubFolder, dryRun):
    if not dryRun:
        if romsetFile and os.path.exists(romsetFile):
            if useGenreSubFolder:
                shutil.copy2(romsetFile, os.path.join(exportDir, targetDir, genre, fileName + romExtension(romsetFile)))
            else:
                shutil.copy2(romsetFile, os.path.join(exportDir, targetDir, fileName + romExtension(romsetFile)))


def setCHDCopy(exportDir, romsetCHD, genre, fileName, targetDir, useGenreSubFolder, dryRun):
    if not dryRun:
        if os.path.exists(romsetCHD) and os.path.isdir(romsetCHD):
            if useGenreSubFolder:
                shutil.copytree(romsetCHD, os.path.join(exportDir, targetDir, genre, fileName))
            else:
                shutil.copytree(romsetCHD, os.path.join(exportDir, targetDir, fileName))


def setImageCopy(exportDir, paths, fileName, targetDir, dryRun):
    """Copy the image from the first folder having it, return False if none has it"""
    for path in paths.split('|'):
        filePath = os.path.join(path.strip(), fileName)
        if os.path.exists(filePath):
            if not dryRun:
                shutil.copy2(filePath, os.path.join(exportDir, targetDir, 'downloaded_images', fileName))
            return True
    return False


def getGameName(game, dat, test, setKey):
    """Name from the dat, or from the test file if the dat has none"""
    if game in dat and dat[game].description:
        return dat[game].description
    if test is not None and setKey in test and test[setKey].name:
        return test[setKey].name
    return ''


CSV_COLUMNS = ['Genre', 'Name (mame description)', 'Rom name', 'Year', 'Manufacturer', 'Orientation', 'CHD', 'Samples',
               'Hardware', 'Comments', 'Notes']


def csvHeader(withStatus):
    return ';'.join((['Status'] if withStatus else []) + CSV_COLUMNS) + '\n'


def writeCSV(csvFile, game, score, genre, dat, test, setKey, properties=None, drivers=None):
    name = getGameName(game, dat, test, setKey)
    if game in dat:
        year = dat[game].year
        manufacturer = dat[game].manufacturer
    else:
        year, manufacturer = '', ''

    if test is not None and setKey in test:
        hardware = test[setKey].hardware
        comments = test[setKey].comments
        notes = test[setKey].notes
    else:
        hardware, comments, notes = '', '', ''
    # the hardware of the driver table wins over the one of the test file
    if game in dat:
        hardware = hardwareOf(dat[game], drivers, hardware)

    if properties is not None and game in properties:
        orientation, chd, samples = properties[game].orientation, properties[game].chd, properties[game].samples
    else:
        orientation, chd, samples = '', '', ''

    genreExport = genre.replace('[', '')
    genreExport = genreExport.replace(']', '')
    columns = [genreExport, name, game, year, manufacturer, orientation, chd, samples, hardware, comments, notes]
    if score is not None:
        columns.insert(0, str(score))
    csvFile.write(';'.join(columns) + '\n')


def writeGamelistHiddenEntry(gamelistFile, game, genre, useGenreSubFolder, extension='.zip'):
    gamelist.writeGamelistHiddenEntry(gamelistFile, game + extension, genre, useGenreSubFolder)


def writeGamelistEntry(gamelistFile, game, image, dat, genre, useGenreSubFolder, test, setKey, testStatus,
                       extension='.zip', drivers=None):
    frontPic = "./downloaded_images/" + image

    fullName = getGameName(game, dat, test, setKey)
    name = fullName
    if '(' in name:
        indPar = name.index('(')
        name = name[:(indPar - 1)].strip()
    if '[' in name:
        indPar = name.index('[')
        name = name[:(indPar - 1)].strip()

    if game in dat:
        year = dat[game].year if dat[game].year else ''
        developer = dat[game].manufacturer.replace('&', '&amp;') if dat[game].manufacturer else ''
        manufacturer = dat[game].manufacturer or ''
        cloneof = dat[game].cloneof
    else:
        year, developer, manufacturer, cloneof = '', '', '', ''

    if test is not None and setKey in test:
        hardware = test[setKey].hardware
        comments = test[setKey].comments
        notes = test[setKey].notes
    else:
        hardware, comments, notes = '', '', ''
    # same hardware as the CSV: the driver table wins over the test file
    if game in dat:
        hardware = hardwareOf(dat[game], drivers, hardware)

    desc = fullName + '\n'
    desc = desc + (('Rom : ' + game + ' , Clone of : ' + cloneof + '\n') if cloneof else ('Rom : ' + game + '\n'))
    desc = desc + (('Manufacturer : ' + manufacturer + '\n') if manufacturer else '')
    desc = desc + (('Hardware : ' + hardware + '\n') if hardware else '')
    desc = desc + (('Year : ' + year + '\n') if year else '')
    if testStatus is not None:
        desc = desc + ('Status : ' + testStatus + '\n')
    desc = desc + ((comments + '\n') if comments else '')
    desc = desc + ((notes + '\n') if notes else '')
    desc = desc + '        '

    gamelist.writeGamelistEntry(gamelistFile, game + extension, name, desc, year, frontPic, developer, developer, genre,
                                useGenreSubFolder)
