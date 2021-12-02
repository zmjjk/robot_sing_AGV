#!/usr/bin/env python
# -*- coding: utf-8 -*-
# by guoxuan 2021/11/30
from logging.handlers import RotatingFileHandler
import logging
import os

def applog():
    if not os.path.exists('log'):
        os.makedirs('log')
    handler = RotatingFileHandler("log/app.log", maxBytes=2*1024*1024, backupCount=3)

    handler.setLevel(logging.INFO)
    formatter = logging.Formatter('%(asctime)s %(levelname)s %(module)s %(funcName)s(%(lineno)d) %(threadName)s %(message)s')
    handler.setFormatter(formatter)
    logger = logging.getLogger(__name__)
    logger =  handler.addHandler(handler)  # 狗书P916
    return logger