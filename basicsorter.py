import xml.etree.ElementTree as etree
import os.path
import shutil
import conf
import gamelist
import utils
import fav
import dat
import properties
import drivers
import chihiro
import pcsx2x6
from dat import Dat

class BasicSorter:

    def __init__(self, configuration, scriptDir, postProcess, logger, setKey):
        self.configuration = configuration
        self.scriptDir = scriptDir
        self.bioses = []
        self.logger = logger
        self.setKey = setKey
        self.postProcess = postProcess

    def process(self):
        self.__prepare()
        # checked before the output directory is emptied
        if self.__isChihiro() and not self.__isDryRun() and chihiro.findChdman(self.scriptDir) is None:
            self.logger.log('chdman was not found, it is needed to convert Chihiro games', self.logger.ERROR)
            self.postProcess()
            return
        # create bestarcade romsets
        self.logger.log('\n<--------- Create Sets --------->')
        self.__createSets(self.dats)
        self.logger.log("\n<--------- Detecting errors ----------->")
        self.__checkErrors()
        self.logger.log('\n<--------- Process finished ----------->')
        self.postProcess()

    def __prepare(self):
        self.usingSystems = self.__useSystems(self.configuration)
        # create favorites containing fav games
        self.logger.log('\n<--------- Load Favorites Ini Files --------->')
        self.favorites = fav.loadFavs(self.scriptDir, self.configuration.get('iniFile') or self.setKey + '.ini', self.logger)
        # parse dat files
        self.logger.log('\n<--------- Load ' + self.setKey + ' dat --------->')
        if os.path.exists(self.configuration.get('dat', '')):
            datsDict = dict(zip([self.setKey], [self.configuration['dat']]))
        else:
            datsDict = dict(zip([self.setKey], [conf.DEFAULT_DAT]))
        self.dats = dat.parseDats(self.scriptDir, utils.dataDir, datsDict, self.usingSystems, self.logger)
        self.logger.log('\n<--------- Load Property File --------->')
        self.properties = properties.loadProperties(os.path.join(self.scriptDir, utils.dataDir, 'arcade.properties'))
        self.drivers = drivers.loadDrivers(os.path.join(self.scriptDir, utils.dataDir, 'drivers.csv'))

    def __isDatOnly(self):
        return self.configuration.get('datOnly') == '1'

    def __isDryRun(self):
        # nothing to copy without a romset
        return self.configuration['dryRun'] == '1' or self.__isDatOnly()

    def __isChihiro(self):
        return self.setKey == chihiro.SET_KEY

    def __isPcsx2x6(self):
        """The Namco 2x6 games are converted to PCSX2x6 games, unless the Play! export is asked: Play! takes the MAME
        zips and CHDs as they are, like the other systems"""
        return self.setKey == pcsx2x6.SET_KEY and self.configuration.get('play') != '1'

    def __isConverted(self):
        """Games converted from their zip and CHD instead of being copied"""
        return self.__isChihiro() or self.__isPcsx2x6()

    def __useSystems(self, configuration):
        systems = []
        # in dat only mode there is no romset to look for
        systems.append(self.setKey) if self.__isDatOnly() or os.path.exists(configuration[self.setKey]) else None
        self.logger.logList('Using systems', systems)
        return systems

    def __createSets(self, dats):

        self.logger.log('Creating or cleaning output directory ' + self.configuration['exportDir'])
        if os.path.exists(self.configuration['exportDir']):
            for file in os.listdir(os.path.join(self.configuration['exportDir'])):
                fullPath = os.path.join(self.configuration['exportDir'], file)
                shutil.rmtree(fullPath) if os.path.isdir(fullPath) else os.remove(fullPath)
        else:
            os.makedirs(self.configuration['exportDir'])

        datOnly = self.__isDatOnly()
        dryRun = self.__isDryRun()
        useGenreSubFolder = True if self.configuration['genreSubFolders'] == '1' else False
        scrapeImages = True if self.configuration['useImages'] == '1' and self.configuration['images'] else False

        CSVs, gamelists, roots = dict(), dict(), dict()
        header = utils.csvHeader(False)

        # init CSVS
        CSVs[self.setKey] = open(os.path.join(self.configuration['exportDir'], self.setKey + ".csv"), "w",
                                 encoding="utf-8")
        CSVs[self.setKey].write(header)
        # init gamelists
        roots[self.setKey] = etree.Element("datafile")
        roots[self.setKey].append(dats[self.setKey + "Header"])
        os.makedirs(os.path.join(self.configuration['exportDir'], self.setKey))
        os.makedirs(
            os.path.join(self.configuration['exportDir'], self.setKey, 'downloaded_images')) if scrapeImages else None
        gamelists[self.setKey] = gamelist.initWrite(os.path.join(self.configuration['exportDir'], self.setKey))

        # get bioses
        if '[BIOSES]' in self.favorites.keys():
            self.bioses = self.favorites['[BIOSES]']
            del self.favorites['[BIOSES]']

        # Chihiro bios files are extracted once for the emulator, not copied alongside the games
        if self.__isChihiro() and not datOnly:
            chihiro.extractBios(self.configuration[self.setKey], self.bioses,
                                os.path.join(self.configuration['exportDir'], self.setKey), dryRun, self.logger)
            chihiro.writeReadme(os.path.join(self.configuration['exportDir'], self.setKey)) if not dryRun else None
        # same for PCSX2x6, which also needs the template library and the game ids
        if self.__isPcsx2x6() and not datOnly:
            pcsx2x6.extractBios(self.configuration[self.setKey], os.path.join(self.configuration['exportDir'], self.setKey),
                                dryRun, self.logger)
            pcsx2x6.writeReadme(os.path.join(self.configuration['exportDir'], self.setKey)) if not dryRun else None
            self.gameIds = pcsx2x6.loadGameIds(os.path.join(self.scriptDir, utils.dataDir, pcsx2x6.GAMEIDS_FILE))
            self.__addExtraGames(dats[self.setKey])

        for genre in self.favorites.keys():
            self.logger.log("Handling genre " + genre)

            if useGenreSubFolder:
                os.makedirs(os.path.join(self.configuration['exportDir'], self.setKey, genre))
                if scrapeImages:
                    gamelist.writeGamelistFolder(gamelists[self.setKey], genre, genre + '.png')
                    utils.setImageCopy(self.configuration['exportDir'], os.path.join(self.scriptDir, 'data', 'images'),
                                       genre + '.png', self.setKey, dryRun)

            # copy bios in each subdirectory
            for bios in [] if self.__isConverted() else self.bioses:
                setBios = utils.findRom(self.configuration[self.setKey], bios)
                utils.setFileCopy(self.configuration['exportDir'], setBios, genre, bios, self.setKey, useGenreSubFolder,
                                  dryRun)
                if bios in dats[self.setKey] if datOnly else setBios:
                    utils.writeGamelistHiddenEntry(gamelists[self.setKey], bios, genre, useGenreSubFolder,
                                                   utils.romExtension(setBios))

            for favs in sorted(self.favorites[genre]):
                # needed to handle multi names games
                if ';' in favs:
                    games = favs.split(';')
                else:
                    games = [favs]

                multiNameRomFound = False
                for game in games:
                    if multiNameRomFound:
                        break
                    setRom = utils.findRom(self.configuration[self.setKey], game)
                    setCHD = os.path.join(self.configuration['chd'], game) if self.configuration.get('chd') \
                        else os.path.join(self.configuration[self.setKey], game)
                    excludedBecauseCHDGame = 'excludeCHDGames' in self.configuration and \
                                             self.configuration['excludeCHDGames'] == '1' and \
                                             game in self.properties and \
                                             self.properties[game].chd == 'yes'
                    # a game is in the set if it is in the dat when there is no romset
                    inSet = game in dats[self.setKey] if datOnly else setRom is not None
                    if self.__isPcsx2x6() and not datOnly and setRom is None:
                        self.logger.log('    ' + game + ' is not in the mame set', self.logger.WARNING)
                        # its dongle and CHD can be in the extras folder
                        inSet = pcsx2x6.findExtraCHD(self.configuration.get('extras'), game) is not None
                    if inSet and not excludedBecauseCHDGame and self.__isChihiro() and not datOnly:
                        inSet = self.__convertChihiro(game, genre, dats[self.setKey], useGenreSubFolder, dryRun)
                    if inSet and not excludedBecauseCHDGame and self.__isPcsx2x6() and not datOnly:
                        inSet = self.__convertPcsx2x6(game, genre, dats[self.setKey], useGenreSubFolder, dryRun)
                    if inSet and not excludedBecauseCHDGame:
                        multiNameRomFound = True
                        image = self.configuration['imgNameFormat'].replace('{rom}', game)
                        if not self.__isConverted():
                            utils.setFileCopy(self.configuration['exportDir'], setRom, genre, game,
                                              self.setKey, useGenreSubFolder, dryRun)
                            utils.setCHDCopy(self.configuration['exportDir'], setCHD, genre, game,
                                             self.setKey, useGenreSubFolder, dryRun)
                        utils.writeCSV(CSVs[self.setKey], game, None, genre, dats[self.setKey], None, self.setKey,
                                       self.properties, self.drivers)
                        utils.writeGamelistEntry(gamelists[self.setKey], game, image, dats[self.setKey], genre,
                                                 useGenreSubFolder, None, self.setKey, None,
                                                 '.bin' if self.__isChihiro() else '.acgame' if self.__isPcsx2x6()
                                                 else utils.romExtension(setRom), self.drivers)
                        roots[self.setKey].append(dats[self.setKey][game].node)                             if game in dats[self.setKey] and dats[self.setKey][game].node is not None else None
                        if scrapeImages:
                            imageFound = utils.setImageCopy(self.configuration['exportDir'], self.configuration['images'],
                                                            image, self.setKey, dryRun)
                            # images are not needed in dat only mode
                            if not imageFound and not datOnly:
                                self.logger.log('    No image found for ' + game + ' (' + image + ')', self.logger.WARNING)

                        self.logger.log(setRom or game)

        # writing and closing everything        
        treeSet = etree.ElementTree(roots[self.setKey])
        treeSet.write(os.path.join(self.configuration['exportDir'], self.setKey + ".dat"), xml_declaration=True,
                      encoding="utf-8")
        CSVs[self.setKey].close()
        gamelist.closeWrite(gamelists[self.setKey])

    def __addExtraGames(self, dat):
        """The games of the ini that are not in the dat get the name of their template, for the csv and the gamelist"""
        templateDir = os.path.join(self.scriptDir, utils.dataDir, pcsx2x6.TEMPLATE_DIR)
        for genre in self.favorites:
            for game in self.favorites[genre]:
                if game not in dat and game in self.gameIds:
                    dat[game] = Dat(game, pcsx2x6.templateName(templateDir, self.gameIds[game]), '', '', None, False,
                                    None)

    def __convertChihiro(self, game, genre, dat, useGenreSubFolder, dryRun):
        """Convert the game into the output directory, in dry run only check that it can be"""
        folders = [self.configuration.get('chd'), self.configuration[self.setKey]]
        chdPath = chihiro.findCHD(folders, game, dat)
        if chdPath is None:
            self.logger.log('    No CHD found for ' + game, self.logger.WARNING)
            return False
        if dryRun:
            return True
        outputDir = os.path.join(self.configuration['exportDir'], self.setKey, genre if useGenreSubFolder else '')
        self.logger.log('    Converting ' + game + ', this takes a while...')
        zipPath = os.path.join(self.configuration[self.setKey], game + '.zip')
        if not os.path.isfile(zipPath):
            self.logger.log('    Chihiro conversion needs ' + game + '.zip, .7z is not supported', self.logger.WARNING)
            return False
        converted = chihiro.convert(self.scriptDir, game, zipPath, chdPath, outputDir, self.logger)
        if not converted:
            self.logger.log('    Conversion of ' + game + ' failed', self.logger.ERROR)
        return converted

    def __convertPcsx2x6(self, game, genre, dat, useGenreSubFolder, dryRun):
        """Convert the game into the output directory, in dry run only check that it can be"""
        gameId = self.gameIds.get(game)
        if gameId is None:
            self.logger.log('    No PCSX2x6 game id for ' + game, self.logger.WARNING)
            return False
        templateDir = os.path.join(self.scriptDir, utils.dataDir, pcsx2x6.TEMPLATE_DIR)
        if pcsx2x6.templateFiles(templateDir, gameId) is None:
            self.logger.log('    No PCSX2x6 template for ' + game + ' (' + gameId + ')', self.logger.WARNING)
            return False
        extras = self.configuration.get('extras')
        chdPath = pcsx2x6.findCHD([self.configuration.get('chd'), self.configuration[self.setKey]], game, dat)             or pcsx2x6.findExtraCHD(extras, game)
        if chdPath is None:
            self.logger.log('    No CHD found for ' + game, self.logger.WARNING)
            return False
        # a clone can have its memory card in the zip of its parent
        zipPaths = [os.path.join(self.configuration[self.setKey], name + '.zip') for name in [game, dat[game].cloneof]
                    if name]
        zipPaths = [path for path in zipPaths if os.path.isfile(path)]
        extraDongle = pcsx2x6.findExtraDongle(extras, game, self.logger)
        if not zipPaths and extraDongle is None:
            self.logger.log('    PCSX2x6 conversion needs ' + game + '.zip, .7z is not supported, or a dongle ' + game +
                            '.ps2 in the extras folder', self.logger.WARNING)
            return False
        if dryRun:
            return True
        exportDir = self.configuration['exportDir']
        outputDir = os.path.join(exportDir, self.setKey, genre if useGenreSubFolder else '')
        self.logger.log('    Converting ' + game + ', this takes a while...')
        converted = pcsx2x6.convert(game, gameId, zipPaths, chdPath, outputDir, os.path.join(exportDir, self.setKey, 'memcards'),
                                    templateDir, dat[game].description, self.logger, pcsx2x6.hasDongle(dat, game), extraDongle)
        if not converted:
            self.logger.log('    Conversion of ' + game + ' failed', self.logger.ERROR)
        return converted

    def __checkErrors(self):
        foundErrors = False
        useGenreSubFolder = True if self.configuration['genreSubFolders'] == '1' else False
        dryRun = self.__isDryRun()
        if not dryRun:
            for genre in self.favorites:
                for favs in self.favorites[genre]:
                    # needed to handle multi names games
                    if ';' in favs:
                        games = favs.split(';')
                    else:
                        games = [favs]

                    multiNameRomFound = False
                    for name in games:
                        if multiNameRomFound:
                            break
                        outputDir = os.path.join(self.configuration['exportDir'], self.setKey,
                                                 genre if useGenreSubFolder else '')
                        if os.path.exists(os.path.join(outputDir, name + ('.bin' if self.__isChihiro() else '.acgame'))) \
                                if self.__isConverted() else utils.findRom(outputDir, name):
                            multiNameRomFound = True

                    if not multiNameRomFound:
                        if foundErrors is False:
                            self.logger.log("Possible errors", self.logger.WARNING)
                            foundErrors = True
                        self.logger.log(favs + ' is missing in output dir', self.logger.WARNING)

        if foundErrors is False:
            self.logger.log("S'all good man", self.logger.SUCCESS)
