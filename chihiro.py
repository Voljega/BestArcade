"""Sega Chihiro: games are converted from their MAME zip and CHD into netboot .bin images, instead of being copied"""
import contextlib
import io
import os
import shutil
import sys
import zipfile

# the third party tools are in the bin directory, the executable build has the module included
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bin'))
import chihiro_netboot

SET_KEY = 'chihiro'
# files the emulator needs in bios/chihiro, by MAME zip of the [BIOSES] section
BIOS_FILES = {'chihiro': ['chihiro_xbox_bios.bin', 'fpr21042_m29w160et.bin', 'ic10_g24lc64.bin', 'ic11_24lc024.bin',
                          'pc20_g24lc64.bin'],
              'seganetw': ['ver1305.bin']}


def findChdman(scriptDir):
    """The bundled chdman on Windows, else the one of the system, None if there is none"""
    bundled = os.path.join(scriptDir, 'bin', 'chdman.exe')
    if os.name == 'nt' and os.path.isfile(bundled):
        return bundled
    return shutil.which('chdman')


def findCHD(folders, game, dat):
    """The CHD of the disk the dat gives to the game: the folder of a game can also hold the disks of its clones,
    and the disk of a clone can be in the folder of its parent"""
    if game not in dat:
        return None
    disk = dat[game].node.find('disk')
    if disk is None:
        return None
    for folder in folders:
        for name in [game, dat[game].cloneof]:
            if folder and name:
                path = os.path.join(folder, name, disk.get('name') + '.chd')
                if os.path.isfile(path):
                    return path
    return None


def convert(scriptDir, game, zipPath, chdPath, outputDir, logger):
    """Create outputDir/game.bin, return False if it could not be done"""
    chdman = findChdman(scriptDir)
    chihiro_netboot.find_chdman = lambda: chdman
    output = io.StringIO()
    result = None
    try:
        # the tool only prints its messages, and exits on some errors
        with contextlib.redirect_stdout(output):
            result = chihiro_netboot.convert_game(game, zipPath, chdPath, outputDir)
    except (Exception, SystemExit) as error:
        logger.log('    ' + repr(error), logger.ERROR)
    for line in output.getvalue().replace('\r', '\n').split('\n'):
        if 'ERROR' in line or 'WARNING' in line:
            logger.log('    ' + line.strip(), logger.ERROR)
    # an image without the FATX header is of no use
    if result is not None:
        with open(result, 'rb') as image:
            valid = image.read(4) == b'FATX'
        if not valid:
            os.remove(result)
            return False
    return result is not None


README = """Chihiro export of Sega Chihiro games

This folder holds the games (.bin netboot images, gamelist.xml and images) and the bios folder that the emulator
needs elsewhere. Copy them like this, from the root of your emulation folder:

  bios       ->  bios/chihiro                  (the bios files of the chihiro and seganetw MAME zips)
  the rest   ->  roms/chihiro                  (everything but bios and this file)

The bios folder can then be deleted from the roms folder.
"""


def writeReadme(exportDir):
    with open(os.path.join(exportDir, 'readme.txt'), 'w', encoding='utf-8', newline='\r\n') as file:
        file.write(README)


def extractBios(romsetDir, bioses, exportDir, dryRun, logger):
    """The bios files in exportDir/bios, exportDir being the folder of the set in the export"""
    targetDir = os.path.join(exportDir, 'bios')
    for bios in bioses:
        zipPath = os.path.join(romsetDir, bios + '.zip')
        if not os.path.isfile(zipPath):
            logger.log('    BIOS ' + bios + '.zip is missing', logger.WARNING)
            continue
        with zipfile.ZipFile(zipPath) as archive:
            for name in BIOS_FILES.get(bios, []):
                if name not in archive.namelist():
                    logger.log('    BIOS file ' + name + ' is missing in ' + bios + '.zip', logger.WARNING)
                elif not dryRun:
                    os.makedirs(targetDir, exist_ok=True)
                    with open(os.path.join(targetDir, name), 'wb') as file:
                        file.write(archive.read(name))
