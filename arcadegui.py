import conf
import utils
import tkinter as Tk
from tkinter import ttk, messagebox, filedialog
import os.path
import shutil
import platform
from operator import attrgetter
from basicsorter import BasicSorter
import _thread
import wckToolTips
import imagefields
from functools import partial


class ArcadeGUI:

    def __init__(self, rootFrame, setKey, scriptDir, logger, mummy):
        self.tabFrame = rootFrame
        self.setKey = setKey
        self.scriptDir = scriptDir
        self.logger = logger
        self.mummy = mummy
        self.guiStrings = utils.loadUIStrings(self.scriptDir, utils.getGuiStringsFilename(self.setKey))
        self.configuration = conf.loadConf(
            os.path.join(self.scriptDir, utils.confDir, utils.getConfFilename(self.setKey)),
            self.guiStrings, self.scriptDir)
        self.logger.log('Loaded ' + utils.getConfFilename(self.setKey))
        self.guiVars = dict()
        if not self.configuration['iniFile']:
            self.configuration['iniFile'] = os.path.join(self.scriptDir, utils.dataDir, self.setKey + '.ini')

        # Init all components
        self.romsetFrame = None
        self.selectRomsetDirButton = None
        self.selectCHDDirButton = None
        self.imagesFrame = None
        self.imageFields = None
        self.parametersFrame = None
        self.buttonsFrame = None
        self.verifyButton = None
        self.saveButton = None
        self.proceedButton = None
        self.datButton = None

    def draw(self):
        self.__drawRomsetFrame()
        self.__drawImagesFrame()
        imagefields.alignLabelColumns(self.romsetFrame, self.imagesFrame)
        self.__drawParametersFrame()
        self.__drawButtonsFrame()

    def __drawRomsetFrame(self):
        # Romsets frame
        self.romsetFrame = ttk.LabelFrame(self.tabFrame, text="Your Romset", padding=(10, 5))
        self.romsetFrame.grid(column=0, row=0, sticky="EW", pady=5)
        self.romsetFrame.grid_columnconfigure(1, weight=1)
        setRow = 0

        label = ttk.Label(self.romsetFrame, text=self.guiStrings[self.setKey].label)
        wckToolTips.register(label, self.guiStrings[self.setKey].help)
        label.grid(column=0, row=setRow, padx=5, sticky="W")
        self.guiVars[self.setKey] = Tk.StringVar()
        self.guiVars[self.setKey].set(self.configuration[self.setKey])
        entry = ttk.Entry(self.romsetFrame, textvariable=self.guiVars[self.setKey])
        entry.grid(column=1, row=setRow, padx=5, sticky="WE")
        self.selectRomsetDirButton = ttk.Button(self.romsetFrame, text=self.guiStrings['selectRomsetDir'].label,
                                               command=lambda: self.__openFileExplorer(True, self.setKey, None))
        self.selectRomsetDirButton.grid(column=2, row=setRow, padx=5, sticky="WE")
        wckToolTips.register(self.selectRomsetDirButton, self.guiStrings['selectRomsetDir'].help)
        setRow = setRow + 1

        if self.setKey not in ['lcdgames', 'tvgames']:
            label = ttk.Label(self.romsetFrame, text=self.guiStrings['chd'].label)
            wckToolTips.register(label, self.guiStrings['chd'].help)
            label.grid(column=0, row=setRow, padx=5, sticky="W")
            self.guiVars['chd'] = Tk.StringVar()
            self.guiVars['chd'].set(self.configuration['chd'])
            entry = ttk.Entry(self.romsetFrame, textvariable=self.guiVars['chd'])
            entry.grid(column=1, row=setRow, padx=5, sticky="WE")
            self.selectCHDDirButton = ttk.Button(self.romsetFrame, text=self.guiStrings['selectCHDDir'].label,
                                                   command=lambda: self.__openFileExplorer(True, 'chd', None))
            self.selectCHDDirButton.grid(column=2, row=setRow, padx=5, sticky="WE")
            wckToolTips.register(self.selectCHDDirButton, self.guiStrings['selectCHDDir'].help)
            setRow = setRow + 1

        if self.setKey == 'namco2x6':
            label = ttk.Label(self.romsetFrame, text=self.guiStrings['extras'].label)
            wckToolTips.register(label, self.guiStrings['extras'].help)
            label.grid(column=0, row=setRow, padx=5, sticky="W")
            self.guiVars['extras'] = Tk.StringVar()
            self.guiVars['extras'].set(self.configuration['extras'])
            entry = ttk.Entry(self.romsetFrame, textvariable=self.guiVars['extras'])
            entry.grid(column=1, row=setRow, padx=5, sticky="WE")
            button = ttk.Button(self.romsetFrame, text=self.guiStrings['selectExtras'].label,
                                command=lambda: self.__openFileExplorer(True, 'extras', None))
            button.grid(column=2, row=setRow, padx=5, sticky="WE")
            wckToolTips.register(button, self.guiStrings['selectExtras'].help)
            setRow = setRow + 1

        label = ttk.Label(self.romsetFrame, text=self.guiStrings['dat'].label)
        wckToolTips.register(label, self.guiStrings['dat'].help)
        label.grid(column=0, row=setRow, padx=5, sticky="W")
        self.guiVars['dat'] = Tk.StringVar()
        self.guiVars['dat'].set(self.configuration['dat'])
        entry = ttk.Entry(self.romsetFrame, textvariable=self.guiVars['dat'])
        entry.grid(column=1, row=setRow, padx=5, sticky="WE")

        self.datButton = ttk.Button(self.romsetFrame, text=self.guiStrings['selectDat'].label,
                                   command=lambda: self.__openFileExplorer(False, 'dat', ['dat', 'xml']))
        self.datButton.grid(column=2, row=setRow, padx=5, sticky="WE")
        wckToolTips.register(self.datButton, self.guiStrings['selectDat'].help)
        setRow = setRow + 1

        ttk.Separator(self.romsetFrame, orient=Tk.HORIZONTAL).grid(column=0, row=setRow, columnspan=3, padx=5, pady=5,
                                                                   sticky="EW")
        setRow = setRow + 1
        iniLabel = ttk.Label(self.romsetFrame, text=self.guiStrings['iniFile'].label)
        wckToolTips.register(iniLabel, self.guiStrings['iniFile'].help)
        iniLabel.grid(column=0, row=setRow, padx=5, sticky="W")
        self.guiVars['iniFile'] = Tk.StringVar()
        self.guiVars['iniFile'].set(self.configuration['iniFile'])
        iniEntry = ttk.Entry(self.romsetFrame, textvariable=self.guiVars['iniFile'])
        iniEntry.grid(column=1, row=setRow, padx=5, sticky="WE")
        self.selectIniButton = ttk.Button(self.romsetFrame, text=self.guiStrings['selectIni'].label,
                                         command=lambda: self.__openFileExplorer(False, 'iniFile', ['ini']))
        self.selectIniButton.grid(column=2, row=setRow, padx=5, sticky="WE")
        wckToolTips.register(self.selectIniButton, self.guiStrings['selectIni'].help)
        setRow = setRow + 1
        outputDirLabel = ttk.Label(self.romsetFrame, text=self.guiStrings['exportDir'].label)
        wckToolTips.register(outputDirLabel, self.guiStrings['exportDir'].help)
        outputDirLabel.grid(column=0, row=setRow, padx=5, sticky="W")
        self.guiVars['exportDir'] = Tk.StringVar()
        self.guiVars['exportDir'].set(self.configuration['exportDir'])
        outputEntry = ttk.Entry(self.romsetFrame, textvariable=self.guiVars['exportDir'])
        outputEntry.grid(column=1, row=setRow, padx=5, sticky="WE")

        self.selectExportDirButton = ttk.Button(self.romsetFrame, text=self.guiStrings['selectExportDir'].label,
                                               command=lambda: self.__openFileExplorer(True, 'exportDir', None))
        self.selectExportDirButton.grid(column=2, row=setRow, padx=5, sticky="WE")
        wckToolTips.register(self.selectExportDirButton, self.guiStrings['selectExportDir'].help)

    def __drawImagesFrame(self):
        # Images frame
        self.imagesFrame = ttk.LabelFrame(self.tabFrame, text="Images", padding=(10, 5))
        self.imagesFrame.grid(column=0, row=1, sticky="EW", pady=5)
        self.imagesFrame.grid_columnconfigure(1, weight=1)
        self.imageFields = imagefields.ImageFields(
            self.imagesFrame, self.guiStrings, self.guiVars,
            lambda key: self.__openFileExplorer(True, key, None, key))
        self.imageFields.draw(self.configuration['images'])

        setRow = imagefields.FIRST_ROW_BELOW
        ttk.Separator(self.imagesFrame, orient=Tk.HORIZONTAL).grid(column=0, row=setRow, columnspan=4, padx=5, pady=5,
                                                                   sticky="EW")
        setRow = setRow + 1
        imgFormatLabel = ttk.Label(self.imagesFrame, text=self.guiStrings['imgNameFormat'].label)
        wckToolTips.register(imgFormatLabel, self.guiStrings['imgNameFormat'].help)
        imgFormatLabel.grid(column=0, row=setRow, padx=5, sticky=Tk.W)
        self.guiVars['imgNameFormat'] = Tk.StringVar()
        self.guiVars['imgNameFormat'].set(self.configuration['imgNameFormat'])
        # place entry in dict to retrieve later
        imgFormatEntry = ttk.Entry(self.imagesFrame, textvariable=self.guiVars['imgNameFormat'])
        imgFormatEntry.grid(column=1, row=setRow, padx=5, sticky="WE")

    def __drawParametersFrame(self):
        # Parameters frame
        self.parametersFrame = ttk.LabelFrame(self.tabFrame, text="Sorting Parameters", padding=(10, 5))
        self.parametersFrame.grid(column=0, row=2, sticky="EW", pady=5)

        checkButtonsFrame = ttk.Frame(self.parametersFrame)
        checkButtonsFrame.grid(column=0, row=0, columnspan=5, pady=5, sticky="W")
        # nothing else is in this column: it gets the room left so other columns keep their natural width
        self.parametersFrame.grid_columnconfigure(5, weight=1)

        self.guiVars['datOnly'] = Tk.IntVar()
        self.guiVars['datOnly'].set(self.configuration['datOnly'])
        datOnlyCheckButton = ttk.Checkbutton(checkButtonsFrame, text=self.guiStrings['datOnly'].label,
                                            variable=self.guiVars['datOnly'], onvalue=1, offvalue=0,
                                            command=self.__toggleDatOnly)
        wckToolTips.register(datOnlyCheckButton, self.guiStrings['datOnly'].help)
        datOnlyCheckButton.grid(column=0, row=0, padx=(10, 20), sticky="W")

        self.guiVars['dryRun'] = Tk.IntVar()
        self.guiVars['dryRun'].set(self.configuration['dryRun'])
        dryRunCheckButton = ttk.Checkbutton(checkButtonsFrame, text=self.guiStrings['dryRun'].label,
                                           variable=self.guiVars['dryRun'], onvalue=1, offvalue=0)
        wckToolTips.register(dryRunCheckButton, self.guiStrings['dryRun'].help)
        dryRunCheckButton.grid(column=1, row=0, padx=20, sticky="W")
        self.dryRunCheckButton = dryRunCheckButton
        self.dryRunBeforeDatOnly = self.configuration['dryRun']
        self.__toggleDatOnly(init=True)

        self.guiVars['genreSubFolders'] = Tk.IntVar()
        self.guiVars['genreSubFolders'].set(self.configuration['genreSubFolders'])
        useGenreSubFolderCheckButton = ttk.Checkbutton(checkButtonsFrame,
                                                      text=self.guiStrings['genreSubFolders'].label,
                                                      variable=self.guiVars['genreSubFolders'], onvalue=1, offvalue=0)
        wckToolTips.register(useGenreSubFolderCheckButton, self.guiStrings['genreSubFolders'].help)
        useGenreSubFolderCheckButton.grid(column=2, row=0, padx=20, sticky="W")

        self.guiVars['useImages'] = Tk.IntVar()
        self.guiVars['useImages'].set(self.configuration['useImages'])
        useImagesCheckButton = ttk.Checkbutton(checkButtonsFrame, text=self.guiStrings['useImages'].label,
                                              variable=self.guiVars['useImages'], onvalue=1, offvalue=0)
        wckToolTips.register(useImagesCheckButton, self.guiStrings['useImages'].help)
        useImagesCheckButton.grid(column=3, row=0, padx=20, sticky="W")

        if self.setKey not in ['lcdgames', 'tvgames', 'chihiro', 'namco2x6']:
            self.guiVars['excludeCHDGames'] = Tk.IntVar()
            self.guiVars['excludeCHDGames'].set(self.configuration['excludeCHDGames'])
            excludeCHDGamesCheckButton = ttk.Checkbutton(checkButtonsFrame, text=self.guiStrings['excludeCHDGames'].label,
                                                  variable=self.guiVars['excludeCHDGames'], onvalue=1, offvalue=0)
            wckToolTips.register(excludeCHDGamesCheckButton, self.guiStrings['excludeCHDGames'].help)
            excludeCHDGamesCheckButton.grid(column=4, row=0, padx=20, sticky="W")

        if self.setKey == 'namco2x6':
            self.guiVars['play'] = Tk.IntVar()
            self.guiVars['play'].set(self.configuration['play'])
            playCheckButton = ttk.Checkbutton(checkButtonsFrame, text=self.guiStrings['play'].label,
                                              variable=self.guiVars['play'], onvalue=1, offvalue=0)
            wckToolTips.register(playCheckButton, self.guiStrings['play'].help)
            playCheckButton.grid(column=4, row=0, padx=20, sticky="W")

    def __toggleDatOnly(self, init=False):
        """Dry run is implied by dat only: ticked and disabled, its previous value is back when dat only is not"""
        if self.guiVars['datOnly'].get() == 1:
            if not init:
                self.dryRunBeforeDatOnly = self.guiVars['dryRun'].get()
            self.guiVars['dryRun'].set(1)
            self.dryRunCheckButton.state(['disabled'])
        else:
            if not init:
                self.guiVars['dryRun'].set(self.dryRunBeforeDatOnly)
            self.dryRunCheckButton.state(['!disabled'])

    def __drawButtonsFrame(self):
        self.buttonsFrame = ttk.Frame(self.tabFrame, padding=(10, 0))
        self.buttonsFrame.grid(column=0, row=3, sticky="EW", pady=5)
        # empty column takes all the room left, buttons are on the right of the window
        self.buttonsFrame.grid_columnconfigure(0, weight=1)
        emptyFrame = ttk.Frame(self.buttonsFrame, width=700, padding=(10, 0))
        emptyFrame.grid(column=0, row=0, columnspan=3, sticky="EW", pady=5)
        self.verifyButton = ttk.Button(self.buttonsFrame, text=self.guiStrings['verify'].label,
                                      command=self.__clickVerify)
        wckToolTips.register(self.verifyButton, self.guiStrings['verify'].help)
        self.verifyButton.grid(column=3, row=0, sticky="E", padx=3)
        self.saveButton = ttk.Button(self.buttonsFrame, text=self.guiStrings['save'].label, command=self.__clickSave)
        wckToolTips.register(self.saveButton, self.guiStrings['save'].help)
        self.saveButton.grid(column=4, row=0, sticky="E", padx=3)
        self.proceedButton = ttk.Button(self.buttonsFrame, text=self.guiStrings['proceed'].label,
                                       command=self.__clickProceed)
        wckToolTips.register(self.proceedButton, self.guiStrings['proceed'].help)
        self.proceedButton.grid(column=5, row=0, sticky="E", padx=3)

    def __clickSave(self):
        self.logger.log('\n<--------- Saving ' + self.setKey + ' configuration --------->')
        self.__saveConfFile()
        self.__saveConfInMem()

    def __saveConfFile(self):
        confBackupFilePath = os.path.join(self.scriptDir, utils.confDir, utils.getConfBakFilename(self.setKey))
        if os.path.exists(confBackupFilePath):
            os.remove(confBackupFilePath)
        confFilePath = os.path.join(self.scriptDir, utils.confDir, utils.getConfFilename(self.setKey))
        os.makedirs(os.path.join(self.scriptDir, utils.confDir), exist_ok=True)
        if os.path.exists(confFilePath):
            shutil.copy2(confFilePath, confBackupFilePath)
        confFile = open(os.path.join(self.scriptDir, utils.confDir, utils.getConfFilename(self.setKey)), "w",
                        encoding="utf-8")
        listKeys = sorted(self.guiStrings.values(), key=attrgetter('order'))
        for key in listKeys:
            if key.id not in ['verify', 'save', 'proceed', 'confirm', 'selectRomsetDir', 'selectCHDDir', 'selectDat',
                              'selectExtras', 'selectExportDir', 'selectImages', 'selectIni']:
                if key.help:
                    confFile.write('# ' + key.help.replace('#n', '\n# ') + '\n')
                if key.id == 'images':
                    imagesValue = self.imageFields.value()
                    confFile.write(key.id + ' = ' + imagesValue + '\n')
                else:
                    if key.id in self.guiVars:
                        confFile.write(key.id + ' = ' + str(self.guiVars[key.id].get()) + '\n')
        confFile.close()
        self.logger.log('    Configuration saved in ' + utils.getConfFilename(self.setKey) + ' file')

    def __saveConfInMem(self):
        listKeys = sorted(self.guiStrings.values(), key=attrgetter('order'))
        for key in listKeys:
            if key.id not in ['verify', 'save', 'proceed', 'confirm', 'selectRomsetDir', 'selectDat',
                              'selectExtras', 'selectExportDir', 'selectImages', 'selectIni']:
                if key.id == 'images':
                    self.configuration['images'] = self.imageFields.value()
                else:
                    if key.id in self.guiVars:
                        self.configuration[key.id] = str(self.guiVars[key.id].get())
        self.logger.log('    Configuration saved in memory')

    def __clickVerify(self):
        self.logger.log('\n<--------- Verify ' + self.setKey + ' Parameters --------->')
        error = False
        datOnly = self.guiVars['datOnly'].get() == 1
        for key in ['exportDir', self.setKey, 'chd'] + self.imageFields.filledKeys():
            if datOnly and key != 'exportDir':  # no romset nor images needed
                continue
            if key in self.guiVars and not os.path.exists(self.guiVars[key].get()):
                error = True
                self.logger.log(key + ' folder does not exist', self.logger.ERROR)
        extras = self.guiVars['extras'].get() if 'extras' in self.guiVars else ''
        if extras and not os.path.exists(extras):
            error = True
            self.logger.log('extras folder does not exist', self.logger.ERROR)
        if not os.path.exists(self.guiVars['iniFile'].get()):
            error = True
            self.logger.log('Roms selection ' + self.guiVars['iniFile'].get() + ' does not exist', self.logger.ERROR)
        datValue = self.guiVars['dat'].get()
        if datValue and not os.path.exists(datValue):
            error = True
            self.logger.log('dat ' + datValue + ' does not exist', self.logger.ERROR)
        if datOnly:
            error = True
            self.logger.log(
                'WARNING: dat only mode is used, only the filtered dat, csv and gamelist files will be generated '
                'from your dat, games are considered present if they are in it', self.logger.WARNING)
        elif self.guiVars['dryRun'].get() == 1:
            error = True
            self.logger.log(
                'WARNING: dryRun mode is used, only csv and gamelist files will be generated, '
                'roms and images will not be copied', self.logger.WARNING)
        if not error:
            self.logger.log('All Good!')

    def __clickProceed(self):
        self.logger.log('\n<--------- Saving ' + self.setKey + ' configuration --------->')
        self.__saveConfInMem()
        message = self.guiStrings['confirm'].help.replace('{outputDir}', self.guiVars['exportDir'].get()).replace('#n',
                                                                                                                  '\n')
        result = messagebox.askokcancel(self.guiStrings['confirm'].label, message)
        if result:
            self.verifyButton['state'] = 'disabled'
            self.saveButton['state'] = 'disabled'
            self.proceedButton['state'] = 'disabled'
            self.mummy.disableOtherTabs(self.setKey)
            self.logger.log('\n<--------- Starting ' + self.setKey + ' Process --------->')
            sorter = BasicSorter(self.configuration, self.scriptDir, partial(self.postProcess), self.logger,
                                 self.setKey)
            _thread.start_new(sorter.process, ())

    def postProcess(self):
        self.verifyButton['state'] = 'normal'
        self.saveButton['state'] = 'normal'
        self.proceedButton['state'] = 'normal'
        self.mummy.disableOtherTabs(self.setKey, False)

    # File Explorer for various vars
    def __openFileExplorer(self, openDir, var, fileTypes, label=None):
        if openDir:
            label = self.guiStrings[var].label if var in self.guiStrings else label
            result = filedialog.askdirectory(initialdir=self.guiVars[var].get(),
                                             title="Select your " + label)
        else:
            basedir = os.path.dirname(self.guiVars[var].get())
            initialDir = basedir if os.path.exists(basedir) else self.scriptDir
            fileTypes = list(map(lambda ft: (ft.upper() + ' Files', '*.%s' % ft), fileTypes))
            result = filedialog.askopenfilename(initialdir=initialDir,
                                                title="Select your " + self.guiStrings[var].label,
                                                filetypes=fileTypes)
        if result != '':
            if platform.system() == 'Windows':
                result = result.replace('/', '\\')
            self.mummy.updateConsoleFromQueue()
            self.guiVars[var].set(result)
