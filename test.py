import collections
import os

Test = collections.namedtuple('Test', 'status genre name rom year manufacturer hardware comments notes')


def cleanString(string):
    return string.rstrip('\n\r ').lstrip()


def loadTest(testFile, key, allTests):
    tests = dict()
    file = open(testFile, 'r', encoding="utf-8")

    countLine = 0

    lines = file.readlines()
    # columns are found by their title, so files with or without the orientation, CHD and samples ones are read
    titles = [cleanString(title) for title in lines[0].split(";")]
    column = lambda line, title: cleanString(line[titles.index(title)])

    for line in lines[1:]:
        countLine = countLine + 1
        testLine = line.split(";")
        # print(testLine)
        rom = column(testLine, 'Rom name')
        status = int(column(testLine, 'Status')) if column(testLine, 'Status') != '' else -1
        # print(rom,status)
        test = Test(status, column(testLine, 'Genre'), column(testLine, 'Name (mame description)'),
                    rom, column(testLine, 'Year'), column(testLine, 'Manufacturer'),
                    column(testLine, 'Hardware'), column(testLine, 'Comments'), column(testLine, 'Notes'))
        if rom not in allTests:
            allTests[rom] = dict()
        allTests[rom][key] = test
        tests[rom] = test

    #    print("debug loadTest %s lines %i -> dict %i" %(key,countLine,len(tests)))

    file.close()
    return tests


def loadTests(setKeys, sourceDir, usingSystems, logger):
    allTests = dict()
    for setKey in setKeys:
        if setKey in usingSystems:
            setTests = loadTest(os.path.join(sourceDir, setKey + '.csv'), setKey, allTests)
            logger.log('    Found ' + str(len(setTests)) + ' ' + setKey + ' tests')
            logger.log('      WORKING {0:.2f} %'.format(
                len(list(filter(lambda x: setTests[x].status == 3, setTests.keys()))) * 100 / len(setTests)),
                logger.SUCCESS)
            logger.log('      MOSTLY WORKING {0:.2f} %'.format(
                len(list(filter(lambda x: setTests[x].status == 2, setTests.keys()))) * 100 / len(setTests)))
            logger.log('      BADLY WORKING {0:.2f} %'.format(
                len(list(filter(lambda x: setTests[x].status == 1, setTests.keys()))) * 100 / len(setTests)),
                logger.WARNING)
            logger.log('      NON WORKING {0:.2f} %'.format(
                len(list(filter(lambda x: setTests[x].status == 0, setTests.keys()))) * 100 / len(setTests)),
                logger.ERROR)
            logger.log('      UNTESTED {0:.2f} %'.format(
                len(list(filter(lambda x: setTests[x].status == -1, setTests.keys()))) * 100 / len(setTests)),
                logger.UNKNOWN)

    logger.log('    Found ' + str(len(allTests)) + ' unique tests')
    return allTests
