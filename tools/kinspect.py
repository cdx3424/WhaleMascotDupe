# -*- coding: utf-8 -*-
"""调用 kanimtool.cli.inspect 检查 .bytes 文件（anim/build）。用法: python kinspect.py [-v] file"""
import sys
from kanimtool.cli import inspect

if __name__ == "__main__":
    inspect(sys.argv[1:])