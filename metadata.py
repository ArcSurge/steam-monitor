# -*- coding: utf-8 -*-

"""Metadata information for the Steam Monitor project."""

# 项目基本信息
PROJECT_NAME = "SteamMonitor"
DISPLAY_NAME = "Steam监测器"
DESCRIPTION = "Steam Download Completion Auto Shutdown Tool"
AUTHOR = "ArcSurge"
COPYRIGHT = "Copyright (C) 2025 ArcSurge"
LICENSE = "MIT"

# 版本信息
VERSION = "0.0.1"

# 可执行文件相关信息
EXECUTABLE_NAME = f"{PROJECT_NAME}-v{VERSION}"
INTERNAL_NAME = PROJECT_NAME
ORIGINAL_FILENAME = f"{PROJECT_NAME}.exe"
PRODUCT_NAME = "Steam Monitor"

# 版本号元组，便于比较
VERSION_TUPLE = tuple(map(int, VERSION.split('.')))

def get_project_info():
    """Return all project information as a dictionary."""
    return {
        "project_name": PROJECT_NAME,
        "display_name": DISPLAY_NAME,
        "description": DESCRIPTION,
        "author": AUTHOR,
        "copyright": COPYRIGHT,
        "license": LICENSE,
        "version": VERSION,
        "executable_name": EXECUTABLE_NAME,
        "internal_name": INTERNAL_NAME,
        "original_filename": ORIGINAL_FILENAME,
        "product_name": PRODUCT_NAME,
        "version_tuple": VERSION_TUPLE
    }

def get_version():
    """Return the version string."""
    return VERSION

def get_author():
    """Return the author string."""
    return AUTHOR