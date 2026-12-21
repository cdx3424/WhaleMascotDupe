# -*- coding: utf-8 -*-
"""调用 kanimtool.cli.make 渲染动画预览。用法同 kanimtool-make。"""
import sys
from kanimtool.cli import make

if __name__ == "__main__":
    make(sys.argv[1:])