# -*- coding: utf-8 -*-

import os
from sys import argv, exit

from PyQt5.QtWidgets import QApplication

from FruitRecognition import Fruit_MainWindow
os.environ["QT_FONT_DPI"] = "125"

if __name__ == '__main__':

    app = QApplication(argv)

    win = Fruit_MainWindow()
    win.showTime()
    exit(app.exec_())
