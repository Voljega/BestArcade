"""Namco System 246/256: games are converted from their MAME zip and CHD into a PCSX2x6 game, instead of being copied

A PCSX2x6 game is a .acgame file next to a folder named after the game id, holding the boot program (elf), the disc
image and the dongle. The elf and the .acgame are the ones of the PCSX2x6 template library, the dongle is the memory
card image of the MAME zip (data and spare area of every page) and the disc image is the CHD of MAME.
"""
import gzip
import os
import re
import shutil
import zipfile
import zlib

SET_KEY = 'namco2x6'
# bundled in the data directory: the .acgame and elf of every game of the PCSX2x6 template library
TEMPLATE_DIR = 'pcsx2x6_template_library'
GAMEIDS_FILE = 'namco2x6_gameids.csv'

# games whose dongle in the MAME zip is a bad dump (the game does not boot with it), with the CRC32 of a correct one
BAD_DONGLES = {'scptour': '76fc8fdc'}

PAGE_SIZE = 512
SPARE_SIZE = 16
CARD_PAGES = 16384
# a PS2 memory card image with ECC, as a PCSX2x6 dongle
DONGLE_SIZE = CARD_PAGES * (PAGE_SIZE + SPARE_SIZE)
CARD_MAGIC = b'Sony PS2 Memory'
# bios files of the MAME zips of the system 246 and 256, the name is the one of PCSX2x6
BIOS_ZIPS = {'sys246': 'r27v1602f.7d', 'sys256': 'r27v1602f.8g'}


def loadGameIds(idsFile):
    """MAME rom name -> PCSX2x6 game id"""
    gameIds = dict()
    with open(idsFile, 'r', encoding='utf-8') as file:
        for line in file.readlines()[1:]:
            parts = line.strip().split(';')
            if len(parts) == 2:
                gameIds[parts[0]] = parts[1]
    return gameIds


def findCHD(folders, game, dat):
    """The CHD of the game disc: a game can have a cd and a dvd disk in the dat (taiko7), the dvd one is the game.
    The folder of a game can also hold the disks of its clones, and the disk of a clone can be in the folder of its
    parent"""
    if game not in dat or dat[game].node is None:
        return None
    disks = sorted(dat[game].node.findall('disk'), key=lambda disk: disk.get('region') != 'dvd')
    for disk in disks:
        for folder in folders:
            for name in [game, dat[game].cloneof]:
                if folder and name:
                    path = os.path.join(folder, name, disk.get('name') + '.chd')
                    if os.path.isfile(path):
                        return path
    return None


def templateName(templateDir, gameId):
    """The name of the game in its .acgame of the template library, empty if it has none"""
    try:
        with open(os.path.join(templateDir, gameId + '.acgame'), 'r', encoding='utf-8') as file:
            match = re.search(r'(?m)^name=(.*)$', file.read())
    except OSError:
        return ''
    return match.group(1).strip() if match else ''


def findExtraCHD(extrasDir, game):
    """The CHD of the game in the extras folder (game.chd or game/anything.chd), None if there is none: it is for the
    games that are not in the mame set"""
    if not extrasDir:
        return None
    path = os.path.join(extrasDir, game + '.chd')
    if os.path.isfile(path):
        return path
    folder = os.path.join(extrasDir, game)
    if os.path.isdir(folder):
        for name in sorted(os.listdir(folder)):
            if name.lower().endswith('.chd') and os.path.isfile(os.path.join(folder, name)):
                return os.path.join(folder, name)
    return None


def findExtraDongle(extrasDir, game, logger):
    """The dongle image of the game in the extras folder (game.ps2, game.bin or game.bin.gz), None if there is none or
    it is not a memory card image. It wins over the one of the mame zip"""
    if not extrasDir:
        return None
    for extension in ['.ps2', '.bin', '.bin.gz']:
        path = os.path.join(extrasDir, game + extension)
        if os.path.isfile(path):
            with (gzip.open(path, 'rb') if extension.endswith('.gz') else open(path, 'rb')) as file:
                data = file.read()
            if len(data) == DONGLE_SIZE and data.startswith(CARD_MAGIC):
                return data
            logger.log('    ' + path + ' is not a dongle (a ' + str(DONGLE_SIZE) + ' bytes memory card image), ignored',
                       logger.WARNING)
    return None


def templateFiles(templateDir, gameId):
    """The .acgame file and the elf of the game in the template library, None if it has none"""
    acgame = os.path.join(templateDir, gameId + '.acgame')
    elf = os.path.join(templateDir, gameId, 'proverb.elf')
    return (acgame, elf) if os.path.isfile(acgame) and os.path.isfile(elf) else None


def buildDongle(zipPaths):
    """The dongle image from the memory card files of the first zip having them (xxx.ic002 and xxx_spr.ic002), None
    if none has them: a clone can have them in the zip of its parent"""
    for zipPath in zipPaths:
        dongle = buildZipDongle(zipPath)
        if dongle is not None:
            return dongle
    return None


def buildZipDongle(zipPath):
    with zipfile.ZipFile(zipPath) as archive:
        names = archive.namelist()
        cards = [name for name in names if name.endswith('.ic002') and not name.endswith('_spr.ic002')]
        for card in cards:
            spare = card[:-len('.ic002')] + '_spr.ic002'
            if spare in names:
                data, spareData = archive.read(card), archive.read(spare)
                if len(data) == CARD_PAGES * PAGE_SIZE and len(spareData) == CARD_PAGES * SPARE_SIZE:
                    return b''.join(data[page * PAGE_SIZE:(page + 1) * PAGE_SIZE] +
                                    spareData[page * SPARE_SIZE:(page + 1) * SPARE_SIZE]
                                    for page in range(CARD_PAGES))
        # a few games (bldyr3b, yuyuhaku, fateulcb, minnadk) have the finished image, under any name
        for name in names:
            if archive.getinfo(name).file_size == DONGLE_SIZE:
                data = archive.read(name)
                if data.startswith(CARD_MAGIC):
                    return data
    return None


def acgameContent(templateFile, game, name, withDongle=True):
    """The template with the name, dongle and disc image of the game, without dongle line if it has none"""
    with open(templateFile, 'r', encoding='utf-8') as file:
        content = file.read()
    if withDongle:
        content = re.sub(r'(?m)^dongle=.*$', 'dongle=' + game + '.ps2', content)
    else:
        content = re.sub(r'(?m)^dongle=.*\n', '', content)
    content = re.sub(r'(?m)^mediasrc=.*$', 'mediasrc=' + game + '.chd', content)
    if name:
        content = re.sub(r'(?m)^name=.*$', lambda match: 'name=' + name, content)
    return content


def hasDongle(dat, game):
    """False if the dat gives no memory card to the game nor to its parent: a few games (bootlegs) have no dongle"""
    for name in [game, dat[game].cloneof]:
        if name in dat and dat[name].node is not None and any(rom.get('name', '').endswith('.ic002') or rom.get('size') == str(DONGLE_SIZE)
                               for rom in dat[name].node.findall('rom')):
            return True
    return False


def convert(game, gameId, zipPaths, chdPath, outputDir, dongleDir, templateDir, name, logger, withDongle=True,
            extraDongle=None):
    """Create outputDir/game.acgame, outputDir/gameId and the dongle in dongleDir, return False if it could not be done"""
    files = templateFiles(templateDir, gameId)
    if files is None:
        logger.log('    No template for ' + gameId + ' (' + game + ')', logger.ERROR)
        return False
    withDongle = withDongle or extraDongle is not None
    dongle = extraDongle if extraDongle is not None else buildDongle(zipPaths) if withDongle else b''
    if dongle is None:
        logger.log('    No memory card files in ' + os.path.basename(zipPaths[0]), logger.ERROR)
        return False
    if withDongle and extraDongle is None and game in BAD_DONGLES:
        logger.log('    The dongle of the MAME rom of ' + game + ' (CRC32 ' + format(zlib.crc32(dongle), '08x') +
                   ') is a bad dump, the game will not boot with it: find a correct dongle with CRC32 ' +
                   BAD_DONGLES[game] + ' and use it as memcards/' + game + '.ps2', logger.WARNING)
    gameDir = os.path.join(outputDir, gameId)
    os.makedirs(gameDir, exist_ok=True)
    shutil.copy2(files[1], os.path.join(gameDir, 'proverb.elf'))
    # PCSX2x6 looks for the dongle in its memcards folder (saves/namco2x6/memcards), not in the game folder
    os.makedirs(dongleDir, exist_ok=True)
    if withDongle:
        os.makedirs(dongleDir, exist_ok=True)
        with open(os.path.join(dongleDir, game + '.ps2'), 'wb') as file:
            file.write(dongle)
    shutil.copy2(chdPath, os.path.join(gameDir, game + '.chd'))
    with open(os.path.join(outputDir, game + '.acgame'), 'w', encoding='utf-8', newline='\n') as file:
        file.write(acgameContent(files[0], game, name, withDongle))
    return True


README = """PCSX2x6 export of Namco System 246/256 games

This folder holds the games (.acgame files, one folder per game id, gamelist.xml and images) and two folders
that PCSX2x6 needs elsewhere. Copy them like this, from the root of your emulation folder:

  bios       ->  bios/namco2x6                 (r27v1602f.7d and r27v1602f.8g)
  memcards   ->  saves/namco2x6/memcards       (the dongle of each game, <game>.ps2)
  the rest   ->  roms/namco2x6                 (everything but bios, memcards and this file)

The bios and memcards folders can then be deleted from the roms folder.
"""


def writeReadme(exportDir):
    with open(os.path.join(exportDir, 'readme.txt'), 'w', encoding='utf-8', newline='\r\n') as file:
        file.write(README)


def extractBios(romsetDir, exportDir, dryRun, logger):
    """The bios of the zips sys246 and sys256 in exportDir/bios, the files PCSX2x6 needs"""
    targetDir = os.path.join(exportDir, 'bios')
    for bios, fileName in BIOS_ZIPS.items():
        zipPath = os.path.join(romsetDir, bios + '.zip')
        if not os.path.isfile(zipPath):
            logger.log('    BIOS ' + bios + '.zip is missing', logger.WARNING)
            continue
        with zipfile.ZipFile(zipPath) as archive:
            if fileName not in archive.namelist():
                logger.log('    BIOS file ' + fileName + ' is missing in ' + bios + '.zip', logger.WARNING)
            elif not dryRun:
                os.makedirs(targetDir, exist_ok=True)
                with open(os.path.join(targetDir, fileName), 'wb') as file:
                    file.write(archive.read(fileName))
